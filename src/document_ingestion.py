from __future__ import annotations

import hashlib
import io
import re
from pathlib import Path

from pydantic import BaseModel, Field
from pypdf import PdfReader
from pypdf.errors import PdfReadError


MAX_FILE_SIZE = 20 * 1024 * 1024
CHUNK_SIZE = 2500
CHUNK_OVERLAP = 300
SUPPORTED_EXTENSIONS = {".pdf", ".txt"}


class DocumentPage(BaseModel):
    page_number: int = Field(ge=1)
    text: str


class DocumentChunk(BaseModel):
    chunk_id: str
    page_number: int = Field(ge=1)
    text: str = Field(min_length=1)


class IngestedDocument(BaseModel):
    document_id: str
    filename: str
    file_type: str
    page_count: int
    character_count: int
    pages: list[DocumentPage] = Field(default_factory=list)
    chunks: list[DocumentChunk] = Field(default_factory=list)


def normalize_text(text: str) -> str:
    """Normalize whitespace while preserving paragraph boundaries."""
    if not isinstance(text, str):
        raise TypeError("Document text must be a string.")

    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def extract_txt(source: Path | bytes) -> list[DocumentPage]:
    """Extract UTF-8 text from a path or an immutable byte snapshot."""
    try:
        raw_bytes = (
            source if isinstance(source, bytes)
            else source.read_bytes()
        )
        raw_text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(
            "TXT document must use UTF-8 encoding."
        ) from exc
    except OSError as exc:
        raise ValueError(
            f"Could not read TXT document: {exc}"
        ) from exc

    text = normalize_text(raw_text)

    if not text:
        raise ValueError("The text document contains no readable text.")

    return [DocumentPage(page_number=1, text=text)]


def extract_pdf(source: Path | bytes) -> list[DocumentPage]:
    """Extract PDF text from a path or an immutable byte snapshot."""
    try:
        pdf_source = (
            io.BytesIO(source) if isinstance(source, bytes)
            else str(source)
        )
        reader = PdfReader(pdf_source, strict=False)

        if reader.is_encrypted:
            try:
                decrypted = reader.decrypt("")
            except Exception as exc:
                raise ValueError(
                    "Encrypted PDFs are not supported."
                ) from exc

            if not decrypted:
                raise ValueError(
                    "Encrypted PDFs requiring a password are not supported."
                )

        if len(reader.pages) == 0:
            raise ValueError("The PDF contains no pages.")

        pages = []

        for page_number, pdf_page in enumerate(reader.pages, start=1):
            try:
                extracted = pdf_page.extract_text() or ""
            except Exception as exc:
                raise ValueError(
                    f"Could not extract PDF page {page_number}: {exc}"
                ) from exc

            pages.append(
                DocumentPage(
                    page_number=page_number,
                    text=normalize_text(extracted),
                )
            )

    except ValueError:
        raise
    except (PdfReadError, OSError, EOFError) as exc:
        raise ValueError(
            f"The PDF is invalid, damaged, or unreadable: {exc}"
        ) from exc
    except Exception as exc:
        raise ValueError(
            f"PDF extraction failed: {exc}"
        ) from exc

    if not any(page.text for page in pages):
        raise ValueError(
            "No extractable text found. The PDF may be scanned or "
            "image-based. OCR is not implemented in this version."
        )

    return pages

def create_chunks(
    pages: list[DocumentPage],
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[DocumentChunk]:
    """Split each page independently into overlapping text chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0:
        raise ValueError("overlap cannot be negative.")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size.")

    chunks = []
    chunk_number = 1
    step = chunk_size - overlap

    for page in pages:
        text = normalize_text(page.text)

        if not text:
            continue

        start = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))

            if end < len(text):
                # Prefer a natural word boundary near the end.
                boundary = text.rfind(" ", start, end)

                if boundary > start:
                    end = boundary

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"chunk_{chunk_number:04d}",
                        page_number=page.page_number,
                        text=chunk_text
                    )
                )
                chunk_number += 1

            if end >= len(text):
                break

            # Use a fixed maximum overlap while guaranteeing progress.
            start = max(end - overlap, start + 1)

    return chunks


def load_document(file_path: str | Path) -> IngestedDocument:
    """Validate, extract, identify and chunk one stable document snapshot."""
    path = Path(file_path).expanduser()

    if not path.exists():
        raise FileNotFoundError(f"Document not found: {path}")

    if not path.is_file():
        raise ValueError("The supplied document path is not a file.")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Only PDF and TXT documents are supported.")

    try:
        file_size = path.stat().st_size
    except OSError as exc:
        raise ValueError(f"Could not inspect document: {exc}") from exc

    if file_size == 0:
        raise ValueError("The uploaded document is empty.")

    if file_size > MAX_FILE_SIZE:
        raise ValueError("Document exceeds the 20 MB size limit.")

    try:
        # Read once: extraction and hashing must refer to identical bytes.
        content = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"Could not read document: {exc}") from exc

    if not content:
        raise ValueError("The uploaded document is empty.")

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("Document exceeds the 20 MB size limit.")

    if extension == ".pdf":
        pages = extract_pdf(content)
        file_type = "pdf"
    else:
        pages = extract_txt(content)
        file_type = "txt"

    full_text = normalize_text(
        "\n\n".join(page.text for page in pages)
    )

    if not full_text:
        raise ValueError("No readable text was extracted.")

    file_hash = hashlib.sha256(content).hexdigest()
    chunks = create_chunks(pages)

    if not chunks:
        raise ValueError("Document extraction produced no usable chunks.")

    return IngestedDocument(
        document_id=file_hash,
        filename=path.name,
        file_type=file_type,
        page_count=len(pages),
        character_count=len(full_text),
        pages=pages,
        chunks=chunks,
    )


# SLOT2_BASH4_STABLE_SNAPSHOT
