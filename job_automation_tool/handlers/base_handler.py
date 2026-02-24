"""
Job Automation Tool - Base Site Handler
Abstract base class for job board handlers. Extend this to add new sites.
"""

from abc import ABC, abstractmethod
from playwright.sync_api import Page, BrowserContext
from typing import Optional


class JobBoardHandler(ABC):
    """
    Abstract base class for job board site handlers.
    
    To add support for a new job site:
    1. Create a new file in handlers/ (e.g., linkedin_handler.py)
    2. Create a class that extends JobBoardHandler
    3. Implement all abstract methods with site-specific Playwright actions
    4. Register the handler in main.py
    
    Use 'playwright codegen' to record actions for new sites:
        playwright codegen https://www.naukri.com
    """
    
    # Site identifier (override in subclass)
    SITE_NAME: str = "base"
    BASE_URL: str = ""
    
    def __init__(self, page: Page, context: BrowserContext):
        """
        Initialize handler with Playwright page and context.
        
        Args:
            page: Playwright Page object
            context: Playwright BrowserContext for cookie/session management
        """
        self.page = page
        self.context = context
    
    @abstractmethod
    def navigate_to_login(self) -> None:
        """Navigate to the login page. Called before manual login pause."""
        pass
    
    @abstractmethod
    def is_logged_in(self) -> bool:
        """Check if user is currently logged in."""
        pass
    
    @abstractmethod
    def search_jobs(self, job_title: str, location: str, 
                   industry: Optional[str] = None, 
                   experience_level: Optional[str] = None) -> None:
        """
        Perform a job search with given criteria.
        
        Args:
            job_title: Job title/keywords to search
            location: Location filter
            industry: Industry/sector filter (optional)
            experience_level: Experience level filter (optional)
        """
        pass
    
    @abstractmethod
    def get_job_listings(self) -> list[dict]:
        """
        Extract job listings from current search results page.
        
        Returns:
            List of dicts with keys: title, company, url, is_easy_apply, is_external
        """
        pass
    
    @abstractmethod
    def navigate_to_job(self, job_url: str) -> bool:
        """
        Navigate to a specific job listing.
        
        Args:
            job_url: URL of the job listing
            
        Returns:
            True if navigation successful, False otherwise
        """
        pass
    
    @abstractmethod
    def is_external_application(self) -> bool:
        """
        Check if the job application redirects to external site.
        
        Returns:
            True if external, False if direct application
        """
        pass
    
    @abstractmethod
    def start_application(self) -> bool:
        """
        Click the apply button to start the application process.
        
        Returns:
            True if application form opened, False otherwise
        """
        pass
    
    @abstractmethod
    def get_form_fields(self) -> list[dict]:
        """
        Detect and extract all form fields on the current page.
        
        Returns:
            List of dicts with keys: 
            - question: The form field label/question
            - field_type: 'text', 'dropdown', 'radio', 'checkbox', 'textarea'
            - selector: Playwright selector for the field
            - options: List of options (for dropdown/radio)
        """
        pass
    
    @abstractmethod
    def fill_field(self, selector: str, value: str, field_type: str) -> bool:
        """
        Fill a specific form field.
        
        Args:
            selector: Playwright selector for the field
            value: Value to fill
            field_type: Type of field
            
        Returns:
            True if filled successfully, False otherwise
        """
        pass
    
    @abstractmethod
    def submit_application(self) -> bool:
        """
        Submit the application form.
        
        Returns:
            True if submission successful, False otherwise
        """
        pass
    
    @abstractmethod
    def has_next_page(self) -> bool:
        """Check if there's a next page of search results."""
        pass
    
    @abstractmethod
    def go_to_next_page(self) -> bool:
        """Navigate to the next page of search results."""
        pass
    
    def get_job_details(self) -> dict:
        """
        Extract job details from the current job page.
        Override in subclass for site-specific extraction.
        
        Returns:
            Dict with keys: title, company, location, description
        """
        return {
            "title": "Unknown",
            "company": "Unknown",
            "location": "Unknown",
            "description": ""
        }
    
    def wait_for_page_load(self, timeout: int = 5000):
        """Wait for page to finish loading."""
        try:
            self.page.wait_for_load_state("networkidle", timeout=timeout)
        except:
            pass  # Timeout is acceptable, page may still be usable
    
    def take_screenshot(self, name: str):
        """Take a debug screenshot."""
        self.page.screenshot(path=f"screenshots/{name}.png")
