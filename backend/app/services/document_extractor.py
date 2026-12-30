
from io import BytesIO
from pathlib import Path
import re
import zipfile

from docx import Document
from pypdf import PdfReader


MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PDF_PAGES = 300
MAX_DOCX_EXPANDED_SIZE = 50 * 1024 * 1024


def extract_document_content(
    file_bytes: bytes,
    filename: str
) -> dict:
    """
    Extract readable text from PDF, DOCX, and TXT files.
    """

    if not filename:
        raise ValueError("Filename is required")

    if not file_bytes:
        raise ValueError("Uploaded file is empty")

    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError("Maximum file size is 10 MB")

    extension = Path(filename).suffix.lower()

    if extension == ".pdf":
        content = extract_pdf(file_bytes)

    elif extension == ".docx":
        content = extract_docx(file_bytes)

    elif extension == ".txt":
        content = extract_txt(file_bytes)

    else:
        raise ValueError(
            "Unsupported file format. Upload PDF, DOCX, or TXT."
        )

    # Remove null characters and excessive blank lines.
    content = content.replace("\x00", "")

    content = re.sub(
        r"\n{3,}",
        "\n\n",
        content
    ).strip()

    if not content:
        raise ValueError(
            "No readable text found in the uploaded document. "
            "Scanned PDFs without selectable text are not supported yet."
        )

    return {
        "title": Path(filename).name[:500],
        "content": content
    }


def extract_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF pages."""

    if not file_bytes.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF file")

    reader = PdfReader(
        BytesIO(file_bytes),
        strict=False
    )

    if reader.is_encrypted:
        raise ValueError(
            "Password-protected PDFs are not supported"
        )

    if len(reader.pages) > MAX_PDF_PAGES:
        raise ValueError(
            f"PDF exceeds the {MAX_PDF_PAGES}-page limit"
        )

    page_text = []

    for index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        if text.strip():
            page_text.append(
                f"Page {index}\n{text}"
            )

    return "\n\n".join(page_text)


def extract_docx(file_bytes: bytes) -> str:
    """Extract paragraphs and tables from Word documents."""

    try:
        with zipfile.ZipFile(BytesIO(file_bytes)) as archive:
            expanded_size = sum(
                item.file_size
                for item in archive.infolist()
            )

            if expanded_size > MAX_DOCX_EXPANDED_SIZE:
                raise ValueError(
                    "DOCX expanded content exceeds the allowed limit"
                )

            if "word/document.xml" not in archive.namelist():
                raise ValueError("Invalid DOCX document")

            if archive.testzip() is not None:
                raise ValueError("DOCX archive is corrupted")

        document = Document(BytesIO(file_bytes))

        extracted_parts = []

        # Extract paragraphs.
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()

            if text:
                extracted_parts.append(text)

        # Extract table contents.
        for table in document.tables:
            for row in table.rows:
                row_text = [
                    cell.text.strip()
                    for cell in row.cells
                    if cell.text.strip()
                ]

                if row_text:
                    extracted_parts.append(
                        " | ".join(row_text)
                    )

        return "\n\n".join(extracted_parts)

    except zipfile.BadZipFile as exc:
        raise ValueError("Invalid or corrupted DOCX file") from exc


def extract_txt(file_bytes: bytes) -> str:
    """Extract text from a UTF-8 or Windows-1252 text file."""

    try:
        return file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return file_bytes.decode(
            "cp1252",
            errors="replace"
        )
