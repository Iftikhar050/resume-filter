import io
import pdfplumber
import docx
from models.schemas import ResumeTextResponse


def extract_text_from_pdf(file_bytes: bytes, filename: str) -> ResumeTextResponse:
    """
    Extract all text from a PDF resume using pdfplumber.

    pdfplumber preserves layout better than PyPDF2 and handles
    multi-column resumes more gracefully.
    """
    try:
        text_parts = []
        page_count = 0

        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            page_count = len(pdf.pages)

            for page in pdf.pages:
                # extract_text() returns None if a page has no text layer
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text.strip())

        full_text = "\n\n".join(text_parts)
        full_text = _clean_text(full_text)

        if not full_text:
            return ResumeTextResponse(
                filename=filename,
                file_type="pdf",
                page_count=page_count,
                word_count=0,
                extracted_text="",
                extraction_success=False,
                error="No readable text found — the PDF may be image-based (scanned). Try a text-based PDF.",
            )

        return ResumeTextResponse(
            filename=filename,
            file_type="pdf",
            page_count=page_count,
            word_count=len(full_text.split()),
            extracted_text=full_text,
            extraction_success=True,
        )

    except Exception as e:
        return ResumeTextResponse(
            filename=filename,
            file_type="pdf",
            page_count=None,
            word_count=0,
            extracted_text="",
            extraction_success=False,
            error=f"PDF extraction failed: {str(e)}",
        )


def extract_text_from_docx(file_bytes: bytes, filename: str) -> ResumeTextResponse:
    """
    Extract all text from a DOCX resume using python-docx.

    Reads every paragraph and table cell so structured resumes
    (with tables for skills/experience) are fully captured.
    """
    try:
        doc = docx.Document(io.BytesIO(file_bytes))
        text_parts = []

        # Extract paragraph text (headings, body text, bullet points)
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text.strip())

        # Extract text from tables (many resumes use tables for layout)
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(
                    cell.text.strip() for cell in row.cells if cell.text.strip()
                )
                if row_text:
                    text_parts.append(row_text)

        full_text = "\n".join(text_parts)
        full_text = _clean_text(full_text)

        if not full_text:
            return ResumeTextResponse(
                filename=filename,
                file_type="docx",
                word_count=0,
                extracted_text="",
                extraction_success=False,
                error="No readable text found in the DOCX file.",
            )

        return ResumeTextResponse(
            filename=filename,
            file_type="docx",
            word_count=len(full_text.split()),
            extracted_text=full_text,
            extraction_success=True,
        )

    except Exception as e:
        return ResumeTextResponse(
            filename=filename,
            file_type="docx",
            word_count=0,
            extracted_text="",
            extraction_success=False,
            error=f"DOCX extraction failed: {str(e)}",
        )


def _clean_text(text: str) -> str:
    """
    Remove excessive whitespace and blank lines from extracted text.
    Keeps single blank lines between sections for readability.
    """
    import re

    # Collapse 3+ consecutive newlines into 2
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Collapse multiple spaces into one
    text = re.sub(r" {2,}", " ", text)

    # Strip leading/trailing whitespace from each line
    lines = [line.strip() for line in text.splitlines()]
    text = "\n".join(lines)

    return text.strip()
