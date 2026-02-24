# Job Automation Tool

A Python-based job search and auto-application tool for Naukri.com with LLM-powered form filling.

## Features

- **Human-in-the-Loop Login**: Browser opens visibly for manual login (bypasses CAPTCHAs)
- **Smart Form Filling**: Uses QA Bank for known questions, LLM for new ones
- **Learning System**: Saves LLM answers to QA Bank for future use
- **External Job Detection**: Skips jobs that redirect to company websites
- **Application Tracking**: Logs all attempts to Excel for review

## Requirements

- Windows 11 (or any OS with Python 3.10+)
- Python 3.10 or higher
- Firefox browser installed

## Installation

1. **Clone/Download this folder** to your local machine

2. **Create a virtual environment** (recommended):
```bash
cd job_automation_tool
python -m venv venv
venv\Scripts\activate  # Windows
# OR
source venv/bin/activate  # Linux/Mac
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Install Playwright browsers**:
```bash
playwright install firefox
```

5. **Configure your .env file**:
   - For cloud LLM (default): Keep `EMERGENT_LLM_KEY` as is
   - For local Ollama: Uncomment `OLLAMA_BASE_URL` and `OLLAMA_MODEL`

## Configuration (Config.xlsx)

The tool automatically creates `Config.xlsx` with 4 sheets:

### Sheet 1: Search_Criteria
| Job_Title | Location | Industry_Filter | Experience_Level |
|-----------|----------|-----------------|------------------|
| Product Manager | Pune | Fintech | Mid-Senior |

### Sheet 2: Resume_Data
| Section_Key | Section_Content |
|-------------|-----------------|
| Experience_Years | 5 years of professional experience |
| Core_Methodologies | Familiar with Agile, Scrum... |

### Sheet 3: QA_Bank
| Form_Question | Answer_Type | My_Answer |
|---------------|-------------|-----------|
| Years of experience? | Text | 5 |

### Sheet 4: App_Tracker
| Date_Applied | Job_Title | Company | Platform | Job_URL | Status | Notes_Errors |
|--------------|-----------|---------|----------|---------|--------|--------------|
| (auto-filled) | ... | ... | Naukri | ... | Success/Failed/External | ... |

## Usage

1. **Customize Config.xlsx**:
   - Edit `Search_Criteria` with your job preferences
   - Fill `Resume_Data` with your background info
   - Pre-populate `QA_Bank` with common answers

2. **Run the tool**:
```bash
python main.py
```

3. **Manual Login**:
   - A Firefox window will open
   - Log in to Naukri.com manually
   - Complete any CAPTCHAs
   - Press ENTER in the terminal to continue

4. **Watch it work**:
   - The tool will search for jobs
   - Apply to direct-apply jobs
   - Skip external redirect jobs (logged as "External")
   - Fill forms using QA Bank or LLM

5. **Review results**:
   - Check `Config.xlsx` → `App_Tracker` sheet
   - See what was applied, skipped, or failed

## Using Local Ollama (Optional)

1. Install Ollama: https://ollama.ai
2. Pull the model: `ollama pull llama3.1:8b`
3. Start Ollama: `ollama serve`
4. Edit `.env`:
   ```
   # EMERGENT_LLM_KEY=...  # Comment this out
   OLLAMA_BASE_URL=http://localhost:11434
   OLLAMA_MODEL=llama3.1:8b
   ```
5. Edit `main.py` line 67:
   ```python
   llm = LLMHandler(use_ollama=True)  # Change to True
   ```

## Adding New Job Sites

The tool uses a modular design. To add LinkedIn or other sites:

1. Create a new handler file: `handlers/linkedin_handler.py`
2. Extend `JobBoardHandler` base class
3. Record actions with: `playwright codegen https://linkedin.com`
4. Implement all abstract methods
5. Register in `main.py`

See `handlers/base_handler.py` for the interface to implement.

## Project Structure

```
job_automation_tool/
├── main.py                 # Main execution script
├── requirements.txt        # Python dependencies
├── .env                    # API keys and config
├── Config.xlsx            # Data file (auto-created)
├── utils/
│   ├── excel_database.py  # Excel CRUD operations
│   └── llm_handler.py     # LLM integration
├── handlers/
│   ├── base_handler.py    # Abstract base class
│   └── naukri_handler.py  # Naukri.com implementation
└── screenshots/           # Debug screenshots (auto-created)
```

## Troubleshooting

**Browser doesn't open:**
- Make sure Firefox is installed
- Run `playwright install firefox`

**LLM not responding:**
- Check your .env file
- For Ollama: ensure `ollama serve` is running

**Jobs not found:**
- Naukri may have changed their HTML structure
- Check the console for error messages
- Update selectors in `naukri_handler.py`

**Applications failing:**
- Some jobs require additional steps
- Check `App_Tracker` for error notes
- May need to update form detection logic

## License

MIT License - Use at your own risk. Be respectful of job platforms' terms of service.
