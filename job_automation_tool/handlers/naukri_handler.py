"""
Job Automation Tool - Naukri.com Handler
Handles job search and application on Naukri.com
"""

import re
import time
from typing import Optional
from playwright.sync_api import Page, BrowserContext, TimeoutError as PlaywrightTimeout

from .base_handler import JobBoardHandler


class NaukriHandler(JobBoardHandler):
    """
    Handler for Naukri.com job applications.
    
    Features:
    - Job search with filters
    - Direct apply (chat-based applications)
    - Form field detection and filling
    - External job detection (skipped and logged)
    """
    
    SITE_NAME = "Naukri"
    BASE_URL = "https://www.naukri.com"
    
    def __init__(self, page: Page, context: BrowserContext):
        super().__init__(page, context)
        self.applied_count = 0
    
    def navigate_to_login(self) -> None:
        """Navigate to Naukri login page."""
        print(f"[{self.SITE_NAME}] Navigating to login page...")
        self.page.goto(f"{self.BASE_URL}/nlogin/login", wait_until="domcontentloaded")
        self.wait_for_page_load()
    
    def is_logged_in(self) -> bool:
        """Check if user is logged in by looking for profile elements."""
        try:
            # Check for logged-in indicators
            profile_selectors = [
                "a[title='View Profile']",
                ".nI-gNb-drawer__icon",
                ".user-name",
                "[class*='nI-gNb-header__right']"
            ]
            for selector in profile_selectors:
                if self.page.locator(selector).count() > 0:
                    return True
            return False
        except:
            return False
    
    def search_jobs(self, job_title: str, location: str,
                   industry: Optional[str] = None,
                   experience_level: Optional[str] = None) -> None:
        """
        Perform job search on Naukri.
        
        Args:
            job_title: Keywords to search
            location: City/location
            industry: Not directly supported by Naukri search, used for filtering
            experience_level: Experience filter
        """
        print(f"\n[{self.SITE_NAME}] Searching for: {job_title} in {location}")
        
        # Build search URL with parameters
        search_url = f"{self.BASE_URL}/jobs-in-{location.lower().replace(' ', '-')}"
        params = [f"k={job_title.replace(' ', '%20')}"]
        
        # Add experience filter if provided
        if experience_level:
            exp_map = {
                "Entry": "0-2",
                "Mid": "3-5", 
                "Mid-Senior": "5-8",
                "Senior": "8-15",
                "Executive": "15-50"
            }
            exp_range = exp_map.get(experience_level, "3-8")
            params.append(f"experience={exp_range}")
        
        if params:
            search_url += "?" + "&".join(params)
        
        self.page.goto(search_url, wait_until="domcontentloaded")
        self.wait_for_page_load(timeout=10000)
        time.sleep(2)  # Allow dynamic content to load
        
        print(f"[{self.SITE_NAME}] Search URL: {search_url}")
    
    def get_job_listings(self) -> list[dict]:
        """Extract job listings from search results."""
        jobs = []
        
        try:
            # Wait for job cards to load
            self.page.wait_for_selector("article.jobTuple, .srp-jobtuple-wrapper, .jobTupleHeader", timeout=10000)
            
            # Try multiple selectors for job cards (Naukri changes their HTML frequently)
            job_card_selectors = [
                "article.jobTuple",
                ".srp-jobtuple-wrapper",
                "[data-job-id]",
                ".list article"
            ]
            
            job_cards = []
            for selector in job_card_selectors:
                cards = self.page.locator(selector).all()
                if cards:
                    job_cards = cards
                    break
            
            print(f"[{self.SITE_NAME}] Found {len(job_cards)} job cards")
            
            for card in job_cards[:20]:  # Limit to first 20 jobs per page
                try:
                    job = self._extract_job_from_card(card)
                    if job:
                        jobs.append(job)
                except Exception as e:
                    print(f"[{self.SITE_NAME}] Error extracting job: {e}")
                    continue
                    
        except PlaywrightTimeout:
            print(f"[{self.SITE_NAME}] Timeout waiting for job listings")
        except Exception as e:
            print(f"[{self.SITE_NAME}] Error getting listings: {e}")
        
        return jobs
    
    def _extract_job_from_card(self, card) -> Optional[dict]:
        """Extract job details from a single job card."""
        try:
            # Try to find title link
            title_link = card.locator("a.title, .title a, a[class*='title'], .jobTupleHeader a").first
            
            if title_link.count() == 0:
                return None
            
            title = title_link.inner_text().strip()
            url = title_link.get_attribute("href")
            
            # Make URL absolute if relative
            if url and not url.startswith("http"):
                url = f"{self.BASE_URL}{url}"
            
            # Get company name
            company = "Unknown"
            company_selectors = [".companyInfo a", ".comp-name", "[class*='company']", ".subTitle"]
            for selector in company_selectors:
                comp_el = card.locator(selector).first
                if comp_el.count() > 0:
                    company = comp_el.inner_text().strip()
                    break
            
            # Check for easy apply indicator
            is_easy_apply = card.locator("[class*='easyApply'], .naukri-apply, .apply-button").count() > 0
            
            return {
                "title": title,
                "company": company,
                "url": url,
                "is_easy_apply": is_easy_apply,
                "is_external": False  # Will be determined when we try to apply
            }
        except:
            return None
    
    def navigate_to_job(self, job_url: str) -> bool:
        """Navigate to a job listing page."""
        try:
            print(f"[{self.SITE_NAME}] Opening job: {job_url[:60]}...")
            self.page.goto(job_url, wait_until="domcontentloaded")
            self.wait_for_page_load(timeout=10000)
            time.sleep(1)
            return True
        except Exception as e:
            print(f"[{self.SITE_NAME}] Error navigating to job: {e}")
            return False
    
    def is_external_application(self) -> bool:
        """Check if job redirects to external site."""
        try:
            # Look for external apply indicators
            external_indicators = [
                "text='Apply on company site'",
                "text='Apply on Company Website'",
                "[class*='external']",
                "a[target='_blank'][class*='apply']"
            ]
            
            for indicator in external_indicators:
                if self.page.locator(indicator).count() > 0:
                    return True
            
            # Check apply button text
            apply_btn = self.page.locator("button[class*='apply'], .apply-button, #apply-button").first
            if apply_btn.count() > 0:
                btn_text = apply_btn.inner_text().lower()
                if "company" in btn_text or "external" in btn_text:
                    return True
            
            return False
        except:
            return False
    
    def start_application(self) -> bool:
        """Click apply button to start application."""
        try:
            # Try multiple apply button selectors
            apply_selectors = [
                "button:has-text('Apply')",
                "#apply-button",
                ".apply-button",
                "button[class*='apply']",
                "[class*='applyButton']"
            ]
            
            for selector in apply_selectors:
                btn = self.page.locator(selector).first
                if btn.count() > 0 and btn.is_visible():
                    btn.click()
                    time.sleep(2)
                    print(f"[{self.SITE_NAME}] Clicked apply button")
                    return True
            
            print(f"[{self.SITE_NAME}] Apply button not found")
            return False
        except Exception as e:
            print(f"[{self.SITE_NAME}] Error starting application: {e}")
            return False
    
    def get_form_fields(self) -> list[dict]:
        """Detect form fields in the application form/chat."""
        fields = []
        
        try:
            # Wait for form/chat to load
            time.sleep(2)
            
            # Detect text inputs
            text_inputs = self.page.locator("input[type='text'], input[type='number'], input[type='email']").all()
            for inp in text_inputs:
                try:
                    label = self._find_label_for_input(inp)
                    if label:
                        fields.append({
                            "question": label,
                            "field_type": "text",
                            "selector": f"#{inp.get_attribute('id')}" if inp.get_attribute('id') else None,
                            "element": inp,
                            "options": []
                        })
                except:
                    continue
            
            # Detect textareas
            textareas = self.page.locator("textarea").all()
            for ta in textareas:
                try:
                    label = self._find_label_for_input(ta)
                    if label:
                        fields.append({
                            "question": label,
                            "field_type": "textarea",
                            "selector": f"#{ta.get_attribute('id')}" if ta.get_attribute('id') else None,
                            "element": ta,
                            "options": []
                        })
                except:
                    continue
            
            # Detect dropdowns
            selects = self.page.locator("select").all()
            for sel in selects:
                try:
                    label = self._find_label_for_input(sel)
                    options = [opt.inner_text() for opt in sel.locator("option").all()]
                    if label:
                        fields.append({
                            "question": label,
                            "field_type": "dropdown",
                            "selector": f"#{sel.get_attribute('id')}" if sel.get_attribute('id') else None,
                            "element": sel,
                            "options": options
                        })
                except:
                    continue
            
            # Detect radio buttons
            radio_groups = self.page.locator("input[type='radio']").all()
            processed_names = set()
            for radio in radio_groups:
                try:
                    name = radio.get_attribute('name')
                    if name and name not in processed_names:
                        processed_names.add(name)
                        label = self._find_label_for_input(radio)
                        options = []
                        for r in self.page.locator(f"input[name='{name}']").all():
                            opt_label = self._find_label_for_input(r)
                            if opt_label:
                                options.append(opt_label)
                        if label:
                            fields.append({
                                "question": label,
                                "field_type": "radio",
                                "selector": f"input[name='{name}']",
                                "element": None,
                                "options": options
                            })
                except:
                    continue
            
            # Detect chat-style questions (Naukri specific)
            chat_questions = self.page.locator(".chatbot-question, .chat-question, [class*='question']").all()
            for q in chat_questions:
                try:
                    question_text = q.inner_text().strip()
                    if question_text and len(question_text) > 5:
                        # Find associated input
                        parent = q.locator("..") 
                        inp = parent.locator("input, textarea, select").first
                        if inp.count() > 0:
                            fields.append({
                                "question": question_text,
                                "field_type": "text",
                                "selector": None,
                                "element": inp,
                                "options": []
                            })
                except:
                    continue
            
            print(f"[{self.SITE_NAME}] Found {len(fields)} form fields")
            
        except Exception as e:
            print(f"[{self.SITE_NAME}] Error detecting form fields: {e}")
        
        return fields
    
    def _find_label_for_input(self, element) -> str:
        """Find the label text for a form input."""
        try:
            # Try to find associated label by 'for' attribute
            element_id = element.get_attribute('id')
            if element_id:
                label = self.page.locator(f"label[for='{element_id}']")
                if label.count() > 0:
                    return label.inner_text().strip()
            
            # Try placeholder
            placeholder = element.get_attribute('placeholder')
            if placeholder:
                return placeholder.strip()
            
            # Try aria-label
            aria_label = element.get_attribute('aria-label')
            if aria_label:
                return aria_label.strip()
            
            # Try parent label
            parent = element.locator("..")
            if parent.locator("label").count() > 0:
                return parent.locator("label").first.inner_text().strip()
            
            # Try preceding sibling text
            # This is a common pattern where label is just before input
            
            return ""
        except:
            return ""
    
    def fill_field(self, selector: str, value: str, field_type: str, element=None) -> bool:
        """Fill a form field with the given value."""
        try:
            if element:
                target = element
            elif selector:
                target = self.page.locator(selector).first
            else:
                return False
            
            if field_type == "text" or field_type == "textarea":
                target.fill(value)
            elif field_type == "dropdown":
                target.select_option(label=value)
            elif field_type == "radio":
                # Find the radio with matching value/label
                self.page.locator(f"{selector}").first.check()
            else:
                target.fill(value)
            
            time.sleep(0.5)
            return True
        except Exception as e:
            print(f"[{self.SITE_NAME}] Error filling field: {e}")
            return False
    
    def submit_application(self) -> bool:
        """Submit the application."""
        try:
            submit_selectors = [
                "button:has-text('Submit')",
                "button[type='submit']",
                ".submit-button",
                "button:has-text('Apply')",
                "[class*='submit']"
            ]
            
            for selector in submit_selectors:
                btn = self.page.locator(selector).first
                if btn.count() > 0 and btn.is_visible():
                    btn.click()
                    time.sleep(2)
                    
                    # Check for success indicators
                    success_indicators = [
                        "text='Application submitted'",
                        "text='Successfully applied'",
                        "text='Thank you'",
                        "[class*='success']"
                    ]
                    
                    for indicator in success_indicators:
                        if self.page.locator(indicator).count() > 0:
                            print(f"[{self.SITE_NAME}] Application submitted successfully!")
                            self.applied_count += 1
                            return True
                    
                    # Assume success if no error shown
                    return True
            
            return False
        except Exception as e:
            print(f"[{self.SITE_NAME}] Error submitting application: {e}")
            return False
    
    def has_next_page(self) -> bool:
        """Check if there's a next page of results."""
        try:
            next_btn = self.page.locator("a:has-text('Next'), .pagination .next, [class*='next-page']").first
            return next_btn.count() > 0 and next_btn.is_visible()
        except:
            return False
    
    def go_to_next_page(self) -> bool:
        """Navigate to next page of results."""
        try:
            next_btn = self.page.locator("a:has-text('Next'), .pagination .next, [class*='next-page']").first
            if next_btn.count() > 0:
                next_btn.click()
                time.sleep(3)
                return True
            return False
        except:
            return False
    
    def get_job_details(self) -> dict:
        """Extract details from current job page."""
        details = {
            "title": "Unknown",
            "company": "Unknown",
            "location": "Unknown",
            "description": ""
        }
        
        try:
            # Title
            title_el = self.page.locator("h1, .jd-header-title, [class*='job-title']").first
            if title_el.count() > 0:
                details["title"] = title_el.inner_text().strip()
            
            # Company
            company_el = self.page.locator(".jd-header-comp-name a, [class*='company-name']").first
            if company_el.count() > 0:
                details["company"] = company_el.inner_text().strip()
            
            # Location
            loc_el = self.page.locator(".location, [class*='location']").first
            if loc_el.count() > 0:
                details["location"] = loc_el.inner_text().strip()
            
        except:
            pass
        
        return details
