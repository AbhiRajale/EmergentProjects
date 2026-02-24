"""
Job Automation Tool - Main Execution Script
Auto-apply to jobs on Naukri.com with LLM-powered form filling
"""

import os
import sys
import time
import asyncio
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright
from playwright_stealth import stealth_sync

from utils.excel_database import ExcelDatabase
from utils.llm_handler import LLMHandler
from handlers.naukri_handler import NaukriHandler

# Configuration
CONFIG_FILE = "Config.xlsx"
HEADLESS = False  # Always visible for manual login
MAX_APPLICATIONS_PER_SESSION = 50
SCREENSHOT_DIR = "screenshots"


def setup_directories():
    """Create necessary directories."""
    Path(SCREENSHOT_DIR).mkdir(exist_ok=True)


def print_banner():
    """Print startup banner."""
    print("\n" + "="*60)
    print("  JOB AUTOMATION TOOL - Naukri.com")
    print("  Auto-apply with LLM-powered form filling")
    print("="*60 + "\n")


def main():
    """Main execution loop."""
    print_banner()
    setup_directories()
    
    # Initialize Excel database
    print("[INIT] Loading Config.xlsx...")
    db = ExcelDatabase(CONFIG_FILE)
    
    # Initialize LLM handler (using Emergent LLM key)
    # Set use_ollama=True when running locally with Ollama
    print("[INIT] Initializing LLM handler...")
    llm = LLMHandler(use_ollama=False)  # Change to True for local Ollama
    
    # Get resume context for LLM
    resume_context = db.get_resume_context_for_llm()
    print(f"[INIT] Loaded resume with {len(resume_context.split(chr(10)))} sections")
    
    # Get previously applied URLs to avoid duplicates
    applied_urls = db.get_applied_urls()
    print(f"[INIT] Found {len(applied_urls)} previously applied jobs")
    
    # Get search criteria
    search_criteria = db.get_search_criteria()
    print(f"[INIT] Loaded {len(search_criteria)} search criteria")
    
    # Launch browser with Playwright
    print("\n[BROWSER] Launching Firefox...")
    
    with sync_playwright() as p:
        # Launch visible Firefox browser
        browser = p.firefox.launch(
            headless=HEADLESS,
            slow_mo=100  # Slow down actions slightly for visibility
        )
        
        # Create context with realistic viewport
        context = browser.new_context(
            viewport={"width": 1366, "height": 768},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0"
        )
        
        page = context.new_page()
        
        # Apply stealth to avoid bot detection
        stealth_sync(page)
        
        # Initialize Naukri handler
        handler = NaukriHandler(page, context)
        
        # ===== HUMAN-IN-THE-LOOP: Manual Login =====
        print("\n" + "="*60)
        print("  MANUAL LOGIN REQUIRED")
        print("="*60)
        handler.navigate_to_login()
        
        print("\n[ACTION REQUIRED] Please log in to Naukri.com manually.")
        print("The browser window is now open. Complete these steps:")
        print("  1. Enter your email/phone")
        print("  2. Enter your password")
        print("  3. Complete any CAPTCHA if shown")
        print("  4. Make sure you're fully logged in")
        print("\nOnce logged in, press ENTER here to continue...")
        input()
        
        # Verify login
        if not handler.is_logged_in():
            print("[WARNING] Login not detected. Continuing anyway...")
        else:
            print("[SUCCESS] Login detected! Starting job search...\n")
        
        # ===== Job Search and Application Loop =====
        total_applications = 0
        
        for criteria in search_criteria:
            job_title = criteria.get("Job_Title", "")
            location = criteria.get("Location", "")
            industry = criteria.get("Industry_Filter", "")
            experience = criteria.get("Experience_Level", "")
            
            if not job_title or not location:
                print(f"[SKIP] Invalid criteria: {criteria}")
                continue
            
            print(f"\n{'='*60}")
            print(f"  Searching: {job_title} in {location}")
            print(f"  Industry: {industry} | Experience: {experience}")
            print("="*60)
            
            # Perform search
            handler.search_jobs(job_title, location, industry, experience)
            
            page_num = 1
            while True:
                print(f"\n[PAGE {page_num}] Getting job listings...")
                
                # Get job listings
                jobs = handler.get_job_listings()
                print(f"[PAGE {page_num}] Found {len(jobs)} jobs")
                
                for job in jobs:
                    if total_applications >= MAX_APPLICATIONS_PER_SESSION:
                        print(f"\n[LIMIT] Reached max applications ({MAX_APPLICATIONS_PER_SESSION})")
                        break
                    
                    job_url = job.get("url", "")
                    job_title_text = job.get("title", "Unknown")
                    company = job.get("company", "Unknown")
                    
                    # Skip if already applied
                    if job_url in applied_urls:
                        print(f"  [SKIP] Already applied: {company} - {job_title_text[:30]}")
                        continue
                    
                    print(f"\n  [JOB] {company} - {job_title_text[:40]}")
                    
                    # Navigate to job
                    if not handler.navigate_to_job(job_url):
                        db.log_application(job_title_text, company, "Naukri", job_url, 
                                         "Failed", "Could not navigate to job page")
                        continue
                    
                    # Check if external application
                    if handler.is_external_application():
                        print(f"  [EXTERNAL] Skipping - redirects to external site")
                        db.log_application(job_title_text, company, "Naukri", job_url,
                                         "External", "Job redirects to company website")
                        applied_urls.add(job_url)
                        continue
                    
                    # Get job details
                    details = handler.get_job_details()
                    
                    # Start application
                    if not handler.start_application():
                        db.log_application(job_title_text, company, "Naukri", job_url,
                                         "Failed", "Could not start application")
                        continue
                    
                    # Get and fill form fields
                    fields = handler.get_form_fields()
                    
                    if fields:
                        print(f"  [FORM] Found {len(fields)} questions to answer")
                        
                        for field in fields:
                            question = field.get("question", "")
                            field_type = field.get("field_type", "text")
                            element = field.get("element")
                            selector = field.get("selector")
                            
                            if not question:
                                continue
                            
                            print(f"    Q: {question[:50]}...")
                            
                            # First, check QA Bank
                            qa_match = db.find_answer_in_qa_bank(question)
                            
                            if qa_match:
                                answer = qa_match.get("My_Answer", "")
                                print(f"    A (QA_Bank): {answer[:50]}")
                            else:
                                # Use LLM to generate answer
                                print(f"    [LLM] Generating answer...")
                                answer = llm.answer_question_sync(question, resume_context)
                                print(f"    A (LLM): {answer[:50]}")
                                
                                # Save to QA Bank for future use
                                db.add_qa_entry(question, field_type, answer)
                            
                            # Fill the field
                            handler.fill_field(selector, answer, field_type, element)
                    
                    # Submit application
                    if handler.submit_application():
                        db.log_application(job_title_text, company, "Naukri", job_url,
                                         "Success", "Application submitted")
                        total_applications += 1
                        applied_urls.add(job_url)
                        print(f"  [SUCCESS] Application #{total_applications} submitted!")
                    else:
                        db.log_application(job_title_text, company, "Naukri", job_url,
                                         "Failed", "Could not submit application")
                    
                    # Small delay between applications
                    time.sleep(2)
                
                # Check for more pages
                if total_applications >= MAX_APPLICATIONS_PER_SESSION:
                    break
                
                if handler.has_next_page():
                    print(f"\n[PAGINATION] Moving to page {page_num + 1}...")
                    if handler.go_to_next_page():
                        page_num += 1
                    else:
                        break
                else:
                    print("[PAGINATION] No more pages")
                    break
        
        # ===== Summary =====
        print("\n" + "="*60)
        print("  SESSION COMPLETE")
        print("="*60)
        print(f"  Total applications submitted: {total_applications}")
        print(f"  Config file: {CONFIG_FILE}")
        print(f"  Check App_Tracker sheet for details")
        print("="*60 + "\n")
        
        # Keep browser open for review
        print("[INFO] Browser will remain open. Press ENTER to close...")
        input()
        
        browser.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[EXIT] Interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n[ERROR] Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
