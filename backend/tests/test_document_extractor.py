from io import BytesIO

import pytest
from docx import Document
from pypdf import PdfWriter

from app.services import document_extractor


def create_docx():

    document = Document()

    document.add_paragraph("Knowvia AI extracts document text.")

    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Product"
    table.cell(0, 1).text = "Price"

    buffer = BytesIO()
    document.save(buffer)

    return buffer.getvalue()


def create_pdf(page_count=1, encrypted=False):

    writer = PdfWriter()

    for _ in range(page_count):
        writer.add_blank_page(width=72, height=72)

    if encrypted:
        writer.encrypt("test-password")

    buffer = BytesIO()
    writer.write(buffer)

    return buffer.getvalue()


def test_extract_valid_txt():

    result = document_extractor.extract_document_content(
        b"Knowvia AI document content.",
        "knowledge.txt"
    )

    assert result["title"] == "knowledge.txt"
    assert result["content"] == "Knowvia AI document content."


def test_extract_valid_docx():

    result = document_extractor.extract_document_content(
        create_docx(),
        "knowledge.docx"
    )

    assert "Knowvia AI extracts document text." in result["content"]
    assert "Product | Price" in result["content"]


def test_extract_pdf_text(monkeypatch):

    class FakePage:

        def __init__(self, text):
            self.text = text

        def extract_text(self):
            return self.text

    class FakeReader:

        def __init__(self, stream, strict=False):
            self.is_encrypted = False
            self.pages = [
                FakePage("First page content"),
                FakePage("   "),
                FakePage("Third page content")
            ]

    monkeypatch.setattr(
        document_extractor,
        "PdfReader",
        FakeReader
    )

    result = document_extractor.extract_document_content(
        b"%PDF-test",
        "knowledge.pdf"
    )

    assert "Page 1" in result["content"]
    assert "First page content" in result["content"]
    assert "Page 3" in result["content"]
    assert "Third page content" in result["content"]
    assert "Page 2" not in result["content"]


def test_extract_txt_with_utf8_bom():

    result = document_extractor.extract_txt(
        b"\xef\xbb\xbfKnowvia AI"
    )

    assert result == "Knowvia AI"


def test_extract_txt_with_windows_1252():

    result = document_extractor.extract_txt(
        b"Price is \x80100"
    )

    assert result == "Price is \u20ac100"


def test_reject_missing_filename():

    with pytest.raises(ValueError, match="Filename is required"):
        document_extractor.extract_document_content(
            b"content",
            ""
        )


def test_reject_empty_file():

    with pytest.raises(ValueError, match="empty"):
        document_extractor.extract_document_content(
            b"",
            "empty.txt"
        )


def test_reject_file_over_10mb():

    content = b"A" * (
        document_extractor.MAX_FILE_SIZE + 1
    )

    with pytest.raises(ValueError, match="10 MB"):
        document_extractor.extract_document_content(
            content,
            "large.txt"
        )


def test_reject_unsupported_extension():

    with pytest.raises(ValueError, match="Unsupported file format"):
        document_extractor.extract_document_content(
            b"content",
            "file.exe"
        )


def test_remove_null_characters_and_extra_blank_lines():

    result = document_extractor.extract_document_content(
        b"First\x00\n\n\n\nSecond",
        "cleanup.txt"
    )

    assert result["content"] == "First\n\nSecond"


def test_reject_txt_without_readable_content():

    with pytest.raises(ValueError, match="No readable text"):
        document_extractor.extract_document_content(
            b"   ",
            "blank.txt"
        )


def test_reject_invalid_pdf_signature():

    with pytest.raises(ValueError, match="Invalid PDF file"):
        document_extractor.extract_pdf(
            b"Not a PDF"
        )


def test_reject_encrypted_pdf():

    with pytest.raises(
        ValueError,
        match="Password-protected PDFs"
    ):
        document_extractor.extract_pdf(
            create_pdf(encrypted=True)
        )


def test_reject_pdf_over_page_limit(monkeypatch):

    monkeypatch.setattr(
        document_extractor,
        "MAX_PDF_PAGES",
        1
    )

    with pytest.raises(ValueError, match="page limit"):
        document_extractor.extract_pdf(
            create_pdf(page_count=2)
        )


def test_reject_docx_without_document_xml():

    import zipfile

    buffer = BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("other.xml", "invalid")

    with pytest.raises(ValueError, match="Invalid DOCX"):
        document_extractor.extract_docx(
            buffer.getvalue()
        )


def test_reject_docx_over_expanded_size(monkeypatch):

    monkeypatch.setattr(
        document_extractor,
        "MAX_DOCX_EXPANDED_SIZE",
        1
    )

    with pytest.raises(ValueError, match="expanded content"):
        document_extractor.extract_docx(
            create_docx()
        )


def test_reject_corrupted_docx():

    with pytest.raises(ValueError, match="corrupted DOCX"):
        document_extractor.extract_docx(
            b"Not a valid ZIP archive"
        )