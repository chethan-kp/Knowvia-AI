from io import BytesIO
from zipfile import ZipFile

import pytest
from docx import Document
from pypdf import PdfWriter

from app.services import file_validation


def create_pdf(page_count=1, encrypted=False):

    writer = PdfWriter()

    for _ in range(page_count):
        writer.add_blank_page(width=72, height=72)

    if encrypted:
        writer.encrypt("test-password")

    buffer = BytesIO()
    writer.write(buffer)

    return buffer.getvalue()


def create_docx():

    document = Document()
    document.add_paragraph("Knowvia AI validation test.")

    buffer = BytesIO()
    document.save(buffer)

    return buffer.getvalue()


def test_valid_txt():

    file_validation.validate_document_upload(
        b"Knowvia AI validation content.",
        "knowledge.txt"
    )


def test_valid_docx():

    file_validation.validate_document_upload(
        create_docx(),
        "knowledge.docx"
    )


def test_valid_pdf():

    file_validation.validate_document_upload(
        create_pdf(),
        "knowledge.pdf"
    )


def test_reject_unsupported_extension():

    with pytest.raises(ValueError, match="Only PDF, DOCX and TXT"):
        file_validation.validate_document_upload(
            b"content",
            "file.exe"
        )


def test_reject_empty_file():

    with pytest.raises(ValueError, match="empty"):
        file_validation.validate_document_upload(
            b"",
            "empty.txt"
        )


def test_reject_file_over_10mb():

    content = b"A" * (
        file_validation.MAX_FILE_SIZE + 1
    )

    with pytest.raises(ValueError, match="10 MB"):
        file_validation.validate_document_upload(
            content,
            "large.txt"
        )


def test_reject_invalid_pdf_signature():

    with pytest.raises(ValueError, match="signature"):
        file_validation.validate_document_upload(
            b"Not a PDF",
            "invalid.pdf"
        )


def test_reject_corrupted_pdf():

    with pytest.raises(ValueError, match="invalid or corrupted"):
        file_validation.validate_document_upload(
            b"%PDF-not-a-valid-document",
            "corrupted.pdf"
        )


def test_reject_encrypted_pdf():

    with pytest.raises(ValueError, match="Password-protected"):
        file_validation.validate_document_upload(
            create_pdf(encrypted=True),
            "encrypted.pdf"
        )


def test_reject_pdf_over_page_limit(monkeypatch):

    monkeypatch.setattr(
        file_validation,
        "MAX_PDF_PAGES",
        1
    )

    with pytest.raises(ValueError, match="page limit"):
        file_validation.validate_document_upload(
            create_pdf(page_count=2),
            "large.pdf"
        )


def test_reject_invalid_docx_archive():

    with pytest.raises(ValueError, match="Invalid or corrupted"):
        file_validation.validate_document_upload(
            b"Not a ZIP file",
            "invalid.docx"
        )


def test_reject_docx_missing_required_files():

    buffer = BytesIO()

    with ZipFile(buffer, "w") as archive:
        archive.writestr("other.xml", "invalid")

    with pytest.raises(ValueError, match="Invalid DOCX"):
        file_validation.validate_document_upload(
            buffer.getvalue(),
            "invalid.docx"
        )


def test_reject_docx_over_expanded_size(monkeypatch):

    monkeypatch.setattr(
        file_validation,
        "MAX_DOCX_EXPANDED_SIZE",
        1
    )

    with pytest.raises(ValueError, match="expanded content"):
        file_validation.validate_document_upload(
            create_docx(),
            "large.docx"
        )


def test_reject_txt_with_null_bytes():

    with pytest.raises(ValueError, match="binary"):
        file_validation.validate_document_upload(
            b"Invalid\x00content",
            "binary.txt"
        )


def test_reject_empty_txt_content():

    with pytest.raises(ValueError, match="no readable text"):
        file_validation.validate_document_upload(
            b"   ",
            "blank.txt"
        )


def test_accept_windows_1252_txt():

    file_validation.validate_document_upload(
        b"Price is \x80100",
        "price.txt"
    )


def test_reject_too_many_control_characters():

    content = b"A" * 10 + b"\x01\x02"

    with pytest.raises(ValueError, match="control characters"):
        file_validation.validate_document_upload(
            content,
            "invalid.txt"
        )


def test_accept_utf8_bom_txt():

    file_validation.validate_document_upload(
        b"\xef\xbb\xbfKnowvia AI",
        "utf8.txt"
    )