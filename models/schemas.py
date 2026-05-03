from pydantic import BaseModel
from typing import Optional


class ResumeTextResponse(BaseModel):
    """Returned after a single resume is uploaded and parsed."""
    filename: str
    file_type: str          # "pdf" or "docx"
    page_count: Optional[int] = None   # PDF only
    word_count: int
    extracted_text: str
    extraction_success: bool
    error: Optional[str] = None


class BatchUploadResponse(BaseModel):
    """Returned after multiple resumes are uploaded at once."""
    total_files: int
    successful: int
    failed: int
    resumes: list[ResumeTextResponse]
