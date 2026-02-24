# Job Automation Tool - PRD

## Original Problem Statement
Build a local Python-based job search and auto-application tool for Naukri.com with:
- Playwright automation (Firefox + stealth)
- Excel-based data storage (Config.xlsx with 4 sheets)
- Ollama/Cloud LLM integration for form answering
- Human-in-the-loop login for CAPTCHA bypass
- Modular design for future site extensions

## User Persona
- Job seeker automating applications on Naukri.com
- Windows 11 user with Python 3.10+
- Wants local execution (no web app)
- Needs cost-effective LLM for form filling

## Core Requirements
1. Config.xlsx with Search_Criteria, Resume_Data, QA_Bank, App_Tracker sheets
2. Human-in-the-loop login (manual CAPTCHA)
3. Hybrid form filling (QA Bank → LLM fallback)
4. Skip external redirect jobs (log as "External")
5. Modular handler design for new sites

## What's Been Implemented (2026-01-24)
- [x] Excel database handler (4 sheets, fuzzy matching)
- [x] LLM handler (Emergent key + Ollama support)
- [x] Base handler abstract class for extensibility
- [x] Naukri handler with search, apply, form detection
- [x] Main execution loop with human-in-the-loop
- [x] README with setup instructions

## Prioritized Backlog
### P0 (Done)
- Naukri direct-apply automation

### P1 (Next)
- LinkedIn handler implementation
- Better form field detection for chat-style applications
- Error recovery/retry logic

### P2 (Future)
- Multiple browser profile support
- Resume upload automation
- Cover letter generation
- Application analytics dashboard
