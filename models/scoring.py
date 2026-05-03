from pydantic import BaseModel, Field
from typing import Optional


class ScoreRequest(BaseModel):
    """Single resume item — used inside batch requests."""
    resume_text: str
    candidate_name: Optional[str] = None
    # job_description is NOT here — it lives on BatchScoreRequest


class BatchScoreRequest(BaseModel):
    """Score many resumes against one shared job description."""
    job_description: str
    resumes: list[ScoreRequest]


class SingleScoreRequest(BaseModel):
    """Body for POST /api/score — single resume only."""
    resume_text: str
    job_description: str
    candidate_name: Optional[str] = None


class ResumeScore(BaseModel):
    candidate_name: Optional[str] = None
    skills_match: int = Field(..., ge=0, le=100)
    experience_years: int = Field(..., ge=0)
    education_fit: int = Field(..., ge=0, le=100)
    overall_score: int = Field(..., ge=0, le=100)
    red_flags: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    summary: str
    scoring_success: bool = True
    error: Optional[str] = None


class BatchScoreResponse(BaseModel):
    total: int
    successful: int
    failed: int
    job_description_preview: str
    results: list[ResumeScore]