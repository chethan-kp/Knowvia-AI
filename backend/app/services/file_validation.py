
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from pypdf import PdfReader


MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PDF_PAGES = 300
MAX_DOCX_EXPANDED_SIZE = 50 * 1024 * 1024


def validate_document_upload(
    file_bytes: bytes,
    filename: str
) -> None:
    """Validate uploaded document structure and content."""

    extension = Path(filename).suffix.lower()

    if extension not in {".pdf", ".docx", ".txt"}:
        raise ValueError("Only PDF, DOCX and TXT files are supported")

    if not file_bytes:
        raise ValueError("Uploaded file is empty")

    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError("Maximum file size is 10 MB")

    # PDF validation.
    if extension == ".pdf":

        if not file_bytes.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF file signature")

        try:
            reader = PdfReader(
                BytesIO(file_bytes),
                strict=False
            )

            if reader.is_encrypted:
                raise ValueError(
                    "Password-protected PDFs are not supported"
                )

            if len(reader.pages) == 0:
                raise ValueError("PDF contains no pages")

            if len(reader.pages) > MAX_PDF_PAGES:
                raise ValueError(
                    f"PDF exceeds the {MAX_PDF_PAGES}-page limit"
                )

        except ValueError:
            raise

        except Exception as exc:
            raise ValueError(
                "PDF file is invalid or corrupted"
            ) from exc

    # DOCX validation.
    elif extension == ".docx":

        try:
            with ZipFile(BytesIO(file_bytes)) as archive:

                names = set(archive.namelist())

                required_files = {
                    "[Content_Types].xml",
                    "word/document.xml"
                }

                if not required_files.issubset(names):
                    raise ValueError("Invalid DOCX document")

                expanded_size = sum(
                    item.file_size
                    for item in archive.infolist()
                )

                if expanded_size > MAX_DOCX_EXPANDED_SIZE:
                    raise ValueError(
                        "DOCX expanded content exceeds the allowed limit"
                    )

                if archive.testzip() is not None:
                    raise ValueError(
                        "DOCX archive is corrupted"
                    )

        except BadZipFile as exc:
            raise ValueError(
                "Invalid or corrupted DOCX file"
            ) from exc

    # TXT validation.
    elif extension == ".txt":

        if b"\x00" in file_bytes:
            raise ValueError(
                "TXT file contains invalid binary content"
            )

        try:
            text = file_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = file_bytes.decode(
                "cp1252",
                errors="replace"
            )

        if not text.strip():
            raise ValueError("TXT file contains no readable text")

        invalid_characters = sum(
            1
            for char in text
            if ord(char) < 32 and char not in "\n\r\t\f"
        )

        if invalid_characters / max(len(text), 1) > 0.05:
            raise ValueError(
                "TXT file contains too many invalid control characters"
            )
