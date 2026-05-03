from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from typing import List
from models.schemas import ResumeTextResponse, BatchUploadResponse
from services.extractor import extract_text_from_pdf, extract_text_from_docx

router = APIRouter()

# Maximum file size: 10 MB per resume
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024

# Allowed MIME types
ALLOWED_TYPES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    # Some browsers send these for .docx
    "application/octet-stream": "unknown",
    "application/msword": "doc",
}


def _validate_file(file: UploadFile) -> None:
    """Raise HTTPException if the file type or size is not allowed."""
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type: '{file.content_type}'. Upload PDF or DOCX files only.",
        )


def _detect_type(filename: str, content_type: str) -> str:
    """Detect file type from extension (more reliable than content_type alone)."""
    name = filename.lower()
    if name.endswith(".pdf"):
        return "pdf"
    if name.endswith(".docx"):
        return "docx"
    # Fall back to content_type
    return ALLOWED_TYPES.get(content_type, "unknown")


@router.post(
    "/upload",
    response_model=ResumeTextResponse,
    summary="Upload a single resume",
    description="Upload one PDF or DOCX resume and receive the extracted text.",
)
async def upload_resume(file: UploadFile = File(...)):
    """
    Upload a single resume file (PDF or DOCX).

    Returns:
    - filename, file_type, page_count (PDF only)
    - word_count, extracted_text
    - extraction_success flag and any error message
    """
    _validate_file(file)

    file_bytes = await file.read()

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum allowed size is 10 MB.",
        )

    file_type = _detect_type(file.filename, file.content_type)

    if file_type == "pdf":
        result = extract_text_from_pdf(file_bytes, file.filename)
    elif file_type == "docx":
        result = extract_text_from_docx(file_bytes, file.filename)
    else:
        raise HTTPException(
            status_code=415,
            detail="Could not determine file type. Please upload a .pdf or .docx file.",
        )

    return result


@router.post(
    "/upload/batch",
    response_model=BatchUploadResponse,
    summary="Upload multiple resumes at once",
    description="Upload up to 50 PDF or DOCX resumes and receive extracted text for all of them.",
)
async def upload_resumes_batch(files: List[UploadFile] = File(...)):
    """
    Upload multiple resume files in one request.

    Returns a summary (total/successful/failed) plus the full
    extraction result for every file.
    """
    if len(files) > 50:
        raise HTTPException(
            status_code=400,
            detail="Maximum 50 resumes per batch. Please split into smaller batches.",
        )

    results: List[ResumeTextResponse] = []

    for file in files:
        # Skip invalid types gracefully instead of aborting the whole batch
        file_type = _detect_type(file.filename, file.content_type)

        if file_type not in ("pdf", "docx"):
            results.append(
                ResumeTextResponse(
                    filename=file.filename,
                    file_type=file_type,
                    word_count=0,
                    extracted_text="",
                    extraction_success=False,
                    error=f"Skipped — unsupported file type. Upload PDF or DOCX only.",
                )
            )
            continue

        file_bytes = await file.read()

        if len(file_bytes) > MAX_FILE_SIZE_BYTES:
            results.append(
                ResumeTextResponse(
                    filename=file.filename,
                    file_type=file_type,
                    word_count=0,
                    extracted_text="",
                    extraction_success=False,
                    error="Skipped — file exceeds 10 MB limit.",
                )
            )
            continue

        if file_type == "pdf":
            result = extract_text_from_pdf(file_bytes, file.filename)
        else:
            result = extract_text_from_docx(file_bytes, file.filename)

        results.append(result)

    successful = sum(1 for r in results if r.extraction_success)

    return BatchUploadResponse(
        total_files=len(results),
        successful=successful,
        failed=len(results) - successful,
        resumes=results,
    )


@router.get(
    "/health",
    summary="Health check",
    description="Returns 200 OK when the API is running.",
)
def health_check():
    return {"status": "healthy"}
