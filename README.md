# AI Recruitment Filter — Phase 1: Resume Parser

A FastAPI backend that extracts text from PDF and DOCX resumes.

## Project structure

```
resume-filter/
├── main.py                  # App entry point, CORS config
├── requirements.txt
├── .env.example
├── routers/
│   └── resumes.py           # Upload endpoints (/upload, /upload/batch)
├── models/
│   └── schemas.py           # Pydantic request/response models
└── services/
    └── extractor.py         # PDF + DOCX text extraction logic
```

## Setup

```bash
# 1. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy the env template
cp .env.example .env
# (No keys needed for Phase 1 — just extraction)

# 4. Start the server
uvicorn main:app --reload
```

The server runs at http://localhost:8000

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Health check |
| GET | `/api/health` | Detailed health check |
| POST | `/api/upload` | Upload a single resume |
| POST | `/api/upload/batch` | Upload up to 50 resumes |

## Interactive docs

Visit http://localhost:8000/docs to try the API in your browser.
FastAPI generates Swagger UI automatically — no extra setup needed.

## Testing with curl

```bash
# Single resume
curl -X POST http://localhost:8000/api/upload \
  -F "file=@/path/to/resume.pdf"

# Batch upload
curl -X POST http://localhost:8000/api/upload/batch \
  -F "files=@resume1.pdf" \
  -F "files=@resume2.docx"
```

## What's next — Phase 2

Once you confirm extraction is working, move to Phase 2:
add the Anthropic API key to `.env` and wire up the AI scoring engine.
