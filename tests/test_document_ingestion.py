import hashlib

import pytest
from pypdf import PdfWriter

from src.document_ingestion import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DocumentPage,
    create_chunks,
    load_document,
    normalize_text,
)


def test_txt_document_ingestion(tmp_path):
    document = tmp_path / "sample_rfp.txt"
    document.write_text(
        "REQUEST FOR PROPOSAL\n\n"
        "Project: Enterprise AI Assistant\n\n"
        "Requirement: Support English and French.\n",
        encoding="utf-8",
    )

    result = load_document(document)

    assert result.filename == "sample_rfp.txt"
    assert result.file_type == "txt"
    assert result.page_count == 1
    assert result.character_count > 0
    assert len(result.chunks) == 1
    assert "Enterprise AI Assistant" in result.pages[0].text
    assert result.chunks[0].page_number == 1


def test_document_hash_is_deterministic(tmp_path):
    document = tmp_path / "hash_test.txt"
    content = "Stable RFP content."
    document.write_text(content, encoding="utf-8")

    result = load_document(document)

    assert result.document_id == hashlib.sha256(
        document.read_bytes()
    ).hexdigest()

    assert len(result.document_id) == 64


def test_different_documents_have_different_hashes(tmp_path):
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"

    first.write_text("First document", encoding="utf-8")
    second.write_text("Second document", encoding="utf-8")

    assert load_document(first).document_id != load_document(second).document_id


def test_unsupported_file_type(tmp_path):
    document = tmp_path / "sample.docx"
    document.write_text("Test content", encoding="utf-8")

    with pytest.raises(ValueError, match="Only PDF and TXT"):
        load_document(document)


def test_empty_document_is_rejected(tmp_path):
    document = tmp_path / "empty.txt"
    document.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="empty"):
        load_document(document)


def test_missing_document_is_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_document(tmp_path / "missing.txt")


def test_directory_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="not a file"):
        load_document(tmp_path)


def test_invalid_utf8_is_rejected(tmp_path):
    document = tmp_path / "invalid.txt"
    document.write_bytes(b"\xff\xfe\xfa")

    with pytest.raises(ValueError, match="UTF-8"):
        load_document(document)


def test_large_document_is_chunked(tmp_path):
    document = tmp_path / "large_rfp.txt"
    document.write_text(
        "Enterprise AI requirement. " * 500,
        encoding="utf-8",
    )

    result = load_document(document)

    assert len(result.chunks) > 1
    assert all(chunk.page_number == 1 for chunk in result.chunks)
    assert all(chunk.text.strip() for chunk in result.chunks)
    assert all(len(chunk.text) <= CHUNK_SIZE for chunk in result.chunks)


def test_chunk_overlap_preserves_context():
    text = " ".join(f"requirement{i}" for i in range(100))
    chunks = create_chunks(
        [DocumentPage(page_number=3, text=text)],
        chunk_size=100,
        overlap=20,
    )

    assert len(chunks) > 1
    assert all(chunk.page_number == 3 for chunk in chunks)

    first_words = set(chunks[0].text.split())
    second_words = set(chunks[1].text.split())

    assert first_words.intersection(second_words)


def test_chunk_parameters_are_validated():
    page = [DocumentPage(page_number=1, text="Some text.")]

    with pytest.raises(ValueError, match="greater than zero"):
        create_chunks(page, chunk_size=0)

    with pytest.raises(ValueError, match="smaller"):
        create_chunks(page, chunk_size=10, overlap=10)


def test_empty_pages_do_not_create_chunks():
    pages = [
        DocumentPage(page_number=1, text=""),
        DocumentPage(page_number=2, text="Valid content."),
    ]

    chunks = create_chunks(pages)

    assert len(chunks) == 1
    assert chunks[0].page_number == 2


def test_text_normalization():
    result = normalize_text("  First  line.  \r\n\r\n\r\nSecond\tline.  ")

    assert result == "First line.\n\nSecond line."


def test_pdf_document_ingestion(tmp_path):
    pdf_path = tmp_path / "sample.pdf"

    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)

    # Blank PDFs contain no extractable text; this test verifies rejection.
    with pdf_path.open("wb") as output:
        writer.write(output)

    with pytest.raises(ValueError, match="No extractable text"):
        load_document(pdf_path)


def test_malformed_pdf_is_rejected(tmp_path):
    pdf_path = tmp_path / "damaged.pdf"
    pdf_path.write_bytes(b"This is not a valid PDF.")

    with pytest.raises(ValueError, match="PDF"):
        load_document(pdf_path)


def test_file_size_limit_is_enforced(tmp_path, monkeypatch):
    import src.document_ingestion as ingestion

    document = tmp_path / "large.txt"
    document.write_text("Valid content.", encoding="utf-8")

    monkeypatch.setattr(ingestion, "MAX_FILE_SIZE", 5)

    with pytest.raises(ValueError, match="20 MB size limit"):
        load_document(document)

# SLOT2_BASH3_REGRESSION_TESTS


def _create_text_pdf(path, page_texts):
    """Create a small standards-compliant PDF containing extractable text."""
    objects = []

    def add_object(content):
        objects.append(content.encode("latin-1"))
        return len(objects)

    catalog_id = add_object("<< /Type /Catalog /Pages 2 0 R >>")
    pages_id = add_object("")

    page_ids = []
    content_ids = []

    for text in page_texts:
        page_id = len(objects) + 1
        content_id = page_id + 1
        page_ids.append(page_id)
        content_ids.append(content_id)

        escaped = (
            text.replace("\\", "\\\\")
                .replace("(", "\\(")
                .replace(")", "\\)")
        )
        stream = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET"
        stream_bytes = stream.encode("latin-1")

        add_object(
            f"<< /Type /Page /Parent {pages_id} 0 R "
            f"/MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {len(objects) + 2} 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        )
        add_object(
            f"<< /Length {len(stream_bytes)} >>\n"
            f"stream\n{stream}\nendstream"
        )

    font_id = add_object(
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    )

    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    objects[pages_id - 1] = (
        f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>"
    ).encode("latin-1")

    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]

    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")

    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))

    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} "
            f"/Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )

    path.write_bytes(pdf)
    return path


def test_real_pdf_text_extraction_preserves_page_numbers(tmp_path):
    pdf_path = _create_text_pdf(
        tmp_path / "real_text.pdf",
        ["First page requirement.", "Second page security requirement."],
    )

    result = load_document(pdf_path)

    assert result.file_type == "pdf"
    assert result.page_count == 2
    assert "First page requirement." in result.pages[0].text
    assert "Second page security requirement." in result.pages[1].text
    assert all(chunk.page_number in (1, 2) for chunk in result.chunks)
    assert any(chunk.page_number == 1 for chunk in result.chunks)
    assert any(chunk.page_number == 2 for chunk in result.chunks)


def test_encrypted_pdf_requiring_password_is_rejected(tmp_path):
    pdf_path = tmp_path / "encrypted.pdf"

    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)
    writer.encrypt("test-password")

    with pdf_path.open("wb") as output:
        writer.write(output)

    with pytest.raises(ValueError, match="Encrypted PDFs"):
        load_document(pdf_path)


def test_pdf_with_one_empty_page_and_one_text_page_preserves_page_index(tmp_path):
    pdf_path = _create_text_pdf(
        tmp_path / "mixed_pages.pdf",
        ["", "Readable page two."],
    )

    result = load_document(pdf_path)

    assert result.page_count == 2
    assert result.pages[0].page_number == 1
    assert result.pages[1].page_number == 2
    assert result.pages[0].text == ""
    assert "Readable page two." in result.pages[1].text
    assert all(chunk.page_number == 2 for chunk in result.chunks)


def test_txt_utf8_bom_is_supported(tmp_path):
    document = tmp_path / "bom.txt"
    document.write_bytes(
        b"\xef\xbb\xbfREQUEST FOR PROPOSAL\nUTF-8 content."
    )

    result = load_document(document)

    assert "REQUEST FOR PROPOSAL" in result.pages[0].text
    assert not result.pages[0].text.startswith("\ufeff")


def test_chunking_long_unbroken_text_always_progresses():
    text = "X" * 500
    chunks = create_chunks(
        [DocumentPage(page_number=1, text=text)],
        chunk_size=100,
        overlap=20,
    )

    assert len(chunks) > 1
    assert all(len(chunk.text) <= 100 for chunk in chunks)
    assert all(chunk.text for chunk in chunks)
    assert all(chunk.page_number == 1 for chunk in chunks)


def test_chunks_never_merge_content_from_different_pages():
    pages = [
        DocumentPage(page_number=1, text="FIRSTPAGE " * 100),
        DocumentPage(page_number=2, text="SECONDPAGE " * 100),
    ]

    chunks = create_chunks(pages, chunk_size=100, overlap=20)

    assert chunks
    assert all(
        ("FIRSTPAGE" in chunk.text and "SECONDPAGE" not in chunk.text)
        or ("SECONDPAGE" in chunk.text and "FIRSTPAGE" not in chunk.text)
        for chunk in chunks
    )
    assert any(chunk.page_number == 1 for chunk in chunks)
    assert any(chunk.page_number == 2 for chunk in chunks)


def test_file_exactly_at_configured_size_limit_is_accepted(tmp_path, monkeypatch):
    import src.document_ingestion as ingestion

    document = tmp_path / "at_limit.txt"
    content = "1234567890"
    document.write_text(content, encoding="utf-8")
    monkeypatch.setattr(ingestion, "MAX_FILE_SIZE", len(content))

    result = load_document(document)

    assert result.character_count == len(content)


def test_create_chunks_rejects_negative_overlap():
    with pytest.raises(ValueError, match="overlap cannot be negative"):
        create_chunks(
            [DocumentPage(page_number=1, text="Some text.")],
            chunk_size=10,
            overlap=-1,
        )
