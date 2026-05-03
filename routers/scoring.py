from fastapi import APIRouter, HTTPException
from models.scoring import (
    SingleScoreRequest, BatchScoreRequest,
    ResumeScore, BatchScoreResponse
)
from services.scorer import score_resume

router = APIRouter()


@router.post("/score", response_model=ResumeScore)
def score_single(body: SingleScoreRequest):
    return score_resume(
        resume_text=body.resume_text,
        job_description=body.job_description,
        candidate_name=body.candidate_name,
    )


@router.post("/score/batch", response_model=BatchScoreResponse)
def score_batch(body: BatchScoreRequest):
    if len(body.resumes) > 20:
        raise HTTPException(
            status_code=400,
            detail="Maximum 20 resumes per batch.",
        )

    results = []
    for item in body.resumes:
        scored = score_resume(
            resume_text=item.resume_text,
            job_description=body.job_description,   # shared JD from top level
            candidate_name=item.candidate_name,
        )
        results.append(scored)

    results.sort(key=lambda r: r.overall_score, reverse=True)
    successful = sum(1 for r in results if r.scoring_success)

    return BatchScoreResponse(
        total=len(results),
        successful=successful,
        failed=len(results) - successful,
        job_description_preview=body.job_description[:120] + "...",
        results=results,
    )