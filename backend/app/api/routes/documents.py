
from pathlib import Path
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models import Business, User, KnowledgeSource
from app.schemas.knowledge import KnowledgeSourceResponse
from app.services.document_processor import process_uploaded_document
from app.services.file_validation import validate_document_upload


router = APIRouter(
    prefix="/businesses/{business_id}/documents",
    tags=["Document Ingestion"]
)

MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt"
}


def verify_business_ownership(
    business_id: UUID,
    db: Session,
    current_user: User
):
    business = db.scalar(
        select(Business).where(
            Business.id == business_id,
            Business.owner_user_id == current_user.id,
            Business.is_active.is_(True)
        )
    )

    if business is None:
        raise HTTPException(
            status_code=404,
            detail="Business not found"
        )

    return business


@router.post(
    "/upload",
    response_model=KnowledgeSourceResponse,
    status_code=status.HTTP_201_CREATED
)
async def upload_document(
    business_id: UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Step 1: Verify business ownership.
    business = verify_business_ownership(
        business_id,
        db,
        current_user
    )

    # Step 2: Validate filename and extension.
    filename = Path(file.filename or "").name

    if not filename or len(filename) > 255:
        raise HTTPException(
            status_code=422,
            detail="Invalid filename"
        )

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Only PDF, DOCX and TXT files are supported"
        )

    # Step 3: Read file with a size limit.
    try:
        file_bytes = await file.read(MAX_FILE_SIZE + 1)
    finally:
        await file.close()

    if not file_bytes:
        raise HTTPException(
            status_code=422,
            detail="Uploaded file is empty"
        )

    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Maximum upload size is 10 MB"
        )

    # Step 4: Validate actual file contents.
    try:
        validate_document_upload(
            file_bytes=file_bytes,
            filename=filename
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc

    # Step 5: Register the validated knowledge source.
    source = KnowledgeSource(
        business_id=business.id,
        source_type="document",
        source_url=None,
        original_filename=filename,
        status="processing"
    )

    db.add(source)
    db.commit()
    db.refresh(source)

    # Step 6: Extract, chunk, embed and store.
    try:
        process_uploaded_document(
            db=db,
            source=source,
            file_bytes=file_bytes
        )

        db.refresh(source)
        return source

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)[:500]
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Document processing failed. Check application logs."
        ) from exc
