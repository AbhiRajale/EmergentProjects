"""
Job Automation Tool - Excel Database Handler
Handles all CRUD operations with Config.xlsx
"""

import os
import pandas as pd
from datetime import datetime
from openpyxl import Workbook, load_workbook
from difflib import SequenceMatcher


class ExcelDatabase:
    """
    Manages the Config.xlsx workbook with 4 sheets:
    - Search_Criteria: Job search parameters
    - Resume_Data: Resume sections for LLM context
    - QA_Bank: Question-Answer pairs for form filling
    - App_Tracker: Application tracking log
    """
    
    SHEET_SEARCH_CRITERIA = "Search_Criteria"
    SHEET_RESUME_DATA = "Resume_Data"
    SHEET_QA_BANK = "QA_Bank"
    SHEET_APP_TRACKER = "App_Tracker"
    
    def __init__(self, excel_path: str = "Config.xlsx"):
        self.excel_path = excel_path
        self._ensure_workbook_exists()
    
    def _ensure_workbook_exists(self):
        """Create workbook with all required sheets if it doesn't exist."""
        if not os.path.exists(self.excel_path):
            print(f"Creating new Config.xlsx at: {self.excel_path}")
            wb = Workbook()
            
            # Sheet 1: Search_Criteria
            ws_search = wb.active
            ws_search.title = self.SHEET_SEARCH_CRITERIA
            ws_search.append(["Job_Title", "Location", "Industry_Filter", "Experience_Level"])
            ws_search.append(["Product Manager", "Pune", "Fintech", "Mid-Senior"])
            ws_search.append(["Product Owner", "Remote", "Investment Banking", "Mid-Senior"])
            
            # Sheet 2: Resume_Data
            ws_resume = wb.create_sheet(self.SHEET_RESUME_DATA)
            ws_resume.append(["Section_Key", "Section_Content"])
            ws_resume.append(["Core_Methodologies", "Deeply familiar with the product operating model and applying principles from Marty Cagan's 'Transformed' for product discovery."])
            ws_resume.append(["Financial_Expertise", "Strong understanding of capital markets, short-term capital gains taxation, and Futures and Options (FnO) trading mechanics."])
            ws_resume.append(["Experience_Years", "5 years of professional experience in product management."])
            ws_resume.append(["Current_Role", "Senior Product Manager at a leading fintech company."])
            
            # Sheet 3: QA_Bank
            ws_qa = wb.create_sheet(self.SHEET_QA_BANK)
            ws_qa.append(["Form_Question", "Answer_Type", "My_Answer"])
            ws_qa.append(["How many years of experience do you have?", "Text", "5"])
            ws_qa.append(["What is your current CTC?", "Text", "25 LPA"])
            ws_qa.append(["What is your expected CTC?", "Text", "30 LPA"])
            ws_qa.append(["What is your notice period?", "Text", "30 days"])
            ws_qa.append(["Are you willing to relocate?", "Radio", "Yes"])
            
            # Sheet 4: App_Tracker
            ws_tracker = wb.create_sheet(self.SHEET_APP_TRACKER)
            ws_tracker.append(["Date_Applied", "Job_Title", "Company", "Platform", "Job_URL", "Status", "Notes_Errors"])
            
            wb.save(self.excel_path)
            print(f"Config.xlsx created with sample data.")
        else:
            print(f"Using existing Config.xlsx at: {self.excel_path}")
    
    # ==================== Search Criteria Operations ====================
    
    def get_search_criteria(self) -> list[dict]:
        """Get all search criteria rows."""
        df = pd.read_excel(self.excel_path, sheet_name=self.SHEET_SEARCH_CRITERIA)
        return df.to_dict('records')
    
    def add_search_criteria(self, job_title: str, location: str, industry: str, experience: str):
        """Add a new search criteria row."""
        df = pd.read_excel(self.excel_path, sheet_name=self.SHEET_SEARCH_CRITERIA)
        new_row = pd.DataFrame([{
            "Job_Title": job_title,
            "Location": location,
            "Industry_Filter": industry,
            "Experience_Level": experience
        }])
        df = pd.concat([df, new_row], ignore_index=True)
        self._save_sheet(df, self.SHEET_SEARCH_CRITERIA)
    
    # ==================== Resume Data Operations ====================
    
    def get_resume_data(self) -> dict:
        """Get all resume sections as a dictionary."""
        df = pd.read_excel(self.excel_path, sheet_name=self.SHEET_RESUME_DATA)
        return dict(zip(df['Section_Key'], df['Section_Content']))
    
    def get_resume_context_for_llm(self) -> str:
        """Format resume data as context string for LLM prompts."""
        resume_data = self.get_resume_data()
        context_parts = []
        for key, content in resume_data.items():
            formatted_key = key.replace("_", " ")
            context_parts.append(f"**{formatted_key}**: {content}")
        return "\n".join(context_parts)
    
    def add_resume_section(self, section_key: str, section_content: str):
        """Add or update a resume section."""
        df = pd.read_excel(self.excel_path, sheet_name=self.SHEET_RESUME_DATA)
        
        # Check if section exists, update if so
        if section_key in df['Section_Key'].values:
            df.loc[df['Section_Key'] == section_key, 'Section_Content'] = section_content
        else:
            new_row = pd.DataFrame([{"Section_Key": section_key, "Section_Content": section_content}])
            df = pd.concat([df, new_row], ignore_index=True)
        
        self._save_sheet(df, self.SHEET_RESUME_DATA)
    
    # ==================== QA Bank Operations ====================
    
    def get_qa_bank(self) -> list[dict]:
        """Get all QA entries."""
        df = pd.read_excel(self.excel_path, sheet_name=self.SHEET_QA_BANK)
        return df.to_dict('records')
    
    def find_answer_in_qa_bank(self, question: str, similarity_threshold: float = 0.7) -> dict | None:
        """
        Find an answer in QA_Bank using fuzzy string matching.
        Returns the best match if similarity > threshold.
        """
        qa_entries = self.get_qa_bank()
        best_match = None
        best_score = 0
        
        question_lower = question.lower().strip()
        
        for entry in qa_entries:
            stored_question = str(entry.get('Form_Question', '')).lower().strip()
            
            # Calculate similarity score
            score = SequenceMatcher(None, question_lower, stored_question).ratio()
            
            if score > best_score and score >= similarity_threshold:
                best_score = score
                best_match = entry
        
        if best_match:
            print(f"  [QA_Bank] Found match (score: {best_score:.2f}): '{best_match['Form_Question']}'")
        
        return best_match
    
    def add_qa_entry(self, question: str, answer_type: str, answer: str):
        """Add a new QA entry (used after LLM generates an answer)."""
        df = pd.read_excel(self.excel_path, sheet_name=self.SHEET_QA_BANK)
        
        # Check if question already exists
        existing = df[df['Form_Question'].str.lower() == question.lower()]
        if not existing.empty:
            print(f"  [QA_Bank] Question already exists, skipping: {question[:50]}...")
            return
        
        new_row = pd.DataFrame([{
            "Form_Question": question,
            "Answer_Type": answer_type,
            "My_Answer": answer
        }])
        df = pd.concat([df, new_row], ignore_index=True)
        self._save_sheet(df, self.SHEET_QA_BANK)
        print(f"  [QA_Bank] Added new entry: '{question[:50]}...' -> '{answer[:30]}...'")
    
    # ==================== Application Tracker Operations ====================
    
    def log_application(self, job_title: str, company: str, platform: str, 
                       job_url: str, status: str, notes: str = ""):
        """Log an application attempt to the tracker."""
        df = pd.read_excel(self.excel_path, sheet_name=self.SHEET_APP_TRACKER)
        new_row = pd.DataFrame([{
            "Date_Applied": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "Job_Title": job_title,
            "Company": company,
            "Platform": platform,
            "Job_URL": job_url,
            "Status": status,
            "Notes_Errors": notes
        }])
        df = pd.concat([df, new_row], ignore_index=True)
        self._save_sheet(df, self.SHEET_APP_TRACKER)
        print(f"  [Tracker] Logged: {company} - {job_title} [{status}]")
    
    def get_application_history(self) -> list[dict]:
        """Get all logged applications."""
        df = pd.read_excel(self.excel_path, sheet_name=self.SHEET_APP_TRACKER)
        return df.to_dict('records')
    
    def get_applied_urls(self) -> set:
        """Get set of all previously applied job URLs (to avoid duplicates)."""
        history = self.get_application_history()
        return {entry.get('Job_URL', '') for entry in history if entry.get('Job_URL')}
    
    # ==================== Helper Methods ====================
    
    def _save_sheet(self, df: pd.DataFrame, sheet_name: str):
        """Save a DataFrame to a specific sheet, preserving other sheets."""
        with pd.ExcelWriter(self.excel_path, engine='openpyxl', mode='a', 
                          if_sheet_exists='replace') as writer:
            df.to_excel(writer, sheet_name=sheet_name, index=False)


# ==================== Testing ====================
if __name__ == "__main__":
    db = ExcelDatabase("test_config.xlsx")
    
    # Test search criteria
    print("\n=== Search Criteria ===")
    for criteria in db.get_search_criteria():
        print(criteria)
    
    # Test resume context
    print("\n=== Resume Context for LLM ===")
    print(db.get_resume_context_for_llm())
    
    # Test QA lookup
    print("\n=== QA Bank Lookup ===")
    test_questions = [
        "How many years experience do you have?",  # Should match
        "What is your current salary?",  # Should match CTC
        "Random unrelated question",  # Should NOT match
    ]
    for q in test_questions:
        result = db.find_answer_in_qa_bank(q)
        if result:
            print(f"  Found: {result['My_Answer']}")
        else:
            print(f"  No match for: {q}")
    
    # Clean up test file
    import os
    os.remove("test_config.xlsx")
    print("\nTest completed!")
