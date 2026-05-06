# AI Resume Screening System

A simple Python-based resume screening system that parses uploaded resumes, extracts key information, and scores candidates against job requirements.

## Features

- Resume upload endpoint
- Basic text extraction and keyword scoring
- Job match scoring with skill, experience, and education checks

## Structure

- `app/` - application source files
- `tests/` - unit tests
- `data/sample_resumes/` - placeholder for sample resumes

## Getting Started

1. Create a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Run the app:

```powershell
uvicorn app.main:app --reload
```

4. Open `http://127.0.0.1:8000/docs` to view the API docs.
