"""
Job Automation Tool - LLM Handler
Handles question answering using cloud LLM (with Ollama fallback for local use)
"""

import os
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class LLMHandler:
    """
    Handles LLM-based question answering for job application forms.
    Uses Emergent LLM key by default, with Ollama support for local use.
    """
    
    def __init__(self, use_ollama: bool = False):
        """
        Initialize LLM handler.
        
        Args:
            use_ollama: If True, use local Ollama instead of cloud LLM
        """
        self.use_ollama = use_ollama
        self._chat_instance = None
        
        if use_ollama:
            self._init_ollama()
        else:
            self._init_emergent_llm()
    
    def _init_emergent_llm(self):
        """Initialize Emergent LLM (cloud-based, cost-effective)."""
        self.api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not self.api_key:
            raise ValueError("EMERGENT_LLM_KEY not found in environment variables. Check your .env file.")
        print("[LLM] Using Emergent LLM (GPT-4o-mini) for question answering")
    
    def _init_ollama(self):
        """Initialize Ollama for local LLM inference."""
        self.ollama_base_url = os.environ.get('OLLAMA_BASE_URL', 'http://localhost:11434')
        self.ollama_model = os.environ.get('OLLAMA_MODEL', 'llama3.1:8b')
        print(f"[LLM] Using Ollama ({self.ollama_model}) at {self.ollama_base_url}")
    
    async def answer_question(self, question: str, resume_context: str) -> str:
        """
        Generate an answer for a job application question.
        
        Args:
            question: The form question to answer
            resume_context: Resume data as context string
            
        Returns:
            Generated answer string
        """
        if self.use_ollama:
            return await self._answer_with_ollama(question, resume_context)
        else:
            return await self._answer_with_emergent(question, resume_context)
    
    async def _answer_with_emergent(self, question: str, resume_context: str) -> str:
        """Use Emergent LLM (cloud) to answer the question."""
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        system_prompt = f"""You are a helpful assistant that answers job application form questions based on the candidate's resume.

CANDIDATE'S RESUME INFORMATION:
{resume_context}

INSTRUCTIONS:
- Answer the question concisely and accurately based ONLY on the provided resume information.
- If the information is not in the resume, make a reasonable professional assumption.
- Keep answers brief (1-3 sentences max) unless a longer answer is clearly needed.
- Be professional and confident in tone.
- For yes/no questions, answer with just "Yes" or "No" plus a brief reason if relevant.
- For numeric questions (years, salary), provide just the number or amount.
"""
        
        chat = LlmChat(
            api_key=self.api_key,
            session_id=f"job-qa-{hash(question) % 10000}",
            system_message=system_prompt
        ).with_model("openai", "gpt-4o-mini")
        
        user_message = UserMessage(text=f"Please answer this job application question:\n\n{question}")
        
        try:
            response = await chat.send_message(user_message)
            return response.strip()
        except Exception as e:
            print(f"[LLM] Error calling Emergent LLM: {e}")
            return f"[Error generating answer: {str(e)}]"
    
    async def _answer_with_ollama(self, question: str, resume_context: str) -> str:
        """Use local Ollama to answer the question."""
        import requests
        
        system_prompt = f"""You are a helpful assistant that answers job application form questions based on the candidate's resume.

CANDIDATE'S RESUME INFORMATION:
{resume_context}

INSTRUCTIONS:
- Answer the question concisely and accurately based ONLY on the provided resume information.
- If the information is not in the resume, make a reasonable professional assumption.
- Keep answers brief (1-3 sentences max) unless a longer answer is clearly needed.
- Be professional and confident in tone.
"""
        
        payload = {
            "model": self.ollama_model,
            "prompt": f"{system_prompt}\n\nQuestion: {question}\n\nAnswer:",
            "stream": False,
            "options": {
                "temperature": 0.3,
                "num_predict": 150
            }
        }
        
        try:
            response = requests.post(
                f"{self.ollama_base_url}/api/generate",
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            return result.get('response', '').strip()
        except requests.exceptions.ConnectionError:
            print(f"[LLM] Cannot connect to Ollama at {self.ollama_base_url}")
            print("[LLM] Make sure Ollama is running: 'ollama serve'")
            return "[Error: Ollama not running]"
        except Exception as e:
            print(f"[LLM] Error calling Ollama: {e}")
            return f"[Error generating answer: {str(e)}]"
    
    def answer_question_sync(self, question: str, resume_context: str) -> str:
        """Synchronous wrapper for answer_question."""
        return asyncio.run(self.answer_question(question, resume_context))


# ==================== Testing ====================
if __name__ == "__main__":
    # Test with Emergent LLM
    handler = LLMHandler(use_ollama=False)
    
    test_resume = """
**Experience Years**: 5 years of professional experience in product management.
**Current Role**: Senior Product Manager at a leading fintech company.
**Financial Expertise**: Strong understanding of capital markets and FnO trading.
**Core Methodologies**: Familiar with Marty Cagan's product discovery principles.
"""
    
    test_questions = [
        "How many years of experience do you have in product management?",
        "Why are you interested in this role?",
        "What is your expected CTC?"
    ]
    
    print("\n=== Testing LLM Question Answering ===\n")
    for q in test_questions:
        print(f"Q: {q}")
        answer = handler.answer_question_sync(q, test_resume)
        print(f"A: {answer}\n")
