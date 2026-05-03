from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from routers import resumes
from routers import scoring

load_dotenv()  # reads ANTHROPIC_API_KEY from .env automatically

app = FastAPI(
    title="AI Recruitment Filter",
    description="Upload resumes, extract text, and score candidates with AI",
    version="2.0.0",
)

# Allow requests from your React frontend (update origin in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(resumes.router, prefix="/api", tags=["resumes"])
app.include_router(scoring.router, prefix="/api", tags=["scoring"])


@app.get("/")
def root():
    return {"status": "ok", "message": "AI Recruitment Filter v2 is running"}



@app.get("/")
def root():
    return {"status": "ok", "message": "AI Recruitment Filter is running"}