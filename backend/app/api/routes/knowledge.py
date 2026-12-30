
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models import (
    Business,
    User,
    KnowledgeSource,
    KnowledgeDocument,
    KnowledgeChunk
)
from app.schemas.knowledge import (
    KnowledgeSourceCreate,
    KnowledgeSourceResponse,
    KnowledgeDocumentResponse,
    KnowledgeChunkResponse
)
from app.services.knowledge_processor import process_website_source


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/businesses/{business_id}/knowledge-sources",
    tags=["Knowledge Sources"]
)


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
    "/",
    response_model=KnowledgeSourceResponse,
    status_code=status.HTTP_201_CREATED
)
def add_knowledge_source(
    business_id: UUID,
    source_data: KnowledgeSourceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    business = verify_business_ownership(
        business_id,
        db,
        current_user
    )

    new_source = KnowledgeSource(
        business_id=business.id,
        source_type="website",
        source_url=str(source_data.source_url),
        status="pending"
    )

    db.add(new_source)
    db.commit()
    db.refresh(new_source)

    return new_source


@router.get(
    "/",
    response_model=list[KnowledgeSourceResponse]
)
def list_knowledge_sources(
    business_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    business = verify_business_ownership(
        business_id,
        db,
        current_user
    )

    return db.scalars(
        select(KnowledgeSource).where(
            KnowledgeSource.business_id == business.id
        )
    ).all()


@router.post(
    "/{source_id}/process",
    response_model=KnowledgeSourceResponse
)
def process_knowledge_source(
    business_id: UUID,
    source_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    business = verify_business_ownership(
        business_id,
        db,
        current_user
    )

    source = db.scalar(
        select(KnowledgeSource).where(
            KnowledgeSource.id == source_id,
            KnowledgeSource.business_id == business.id
        )
    )

    if source is None:
        raise HTTPException(
            status_code=404,
            detail="Knowledge source not found"
        )

    if source.status in ("completed", "processing"):
        raise HTTPException(
            status_code=409,
            detail=(
                f"Source cannot be processed while "
                f"status is '{source.status}'"
            )
        )

    try:
        process_website_source(db, source)

    except Exception:
        logger.exception(
            "Website processing failed for source %s",
            source.id
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Website processing failed. "
                "Check application logs."
            )
        )

    db.refresh(source)

    return source


@router.get(
    "/{source_id}/documents",
    response_model=list[KnowledgeDocumentResponse]
)
def get_knowledge_documents(
    business_id: UUID,
    source_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    business = verify_business_ownership(
        business_id,
        db,
        current_user
    )

    source = db.scalar(
        select(KnowledgeSource).where(
            KnowledgeSource.id == source_id,
            KnowledgeSource.business_id == business.id
        )
    )

    if source is None:
        raise HTTPException(
            status_code=404,
            detail="Knowledge source not found"
        )

    return db.scalars(
        select(KnowledgeDocument).where(
            KnowledgeDocument.source_id == source.id
        )
    ).all()


@router.get(
    "/{source_id}/chunks",
    response_model=list[KnowledgeChunkResponse]
)
def get_knowledge_chunks(
    business_id: UUID,
    source_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    business = verify_business_ownership(
        business_id,
        db,
        current_user
    )

    source = db.scalar(
        select(KnowledgeSource).where(
            KnowledgeSource.id == source_id,
            KnowledgeSource.business_id == business.id
        )
    )

    if source is None:
        raise HTTPException(
            status_code=404,
            detail="Knowledge source not found"
        )

    chunks = db.scalars(
        select(KnowledgeChunk)
        .join(
            KnowledgeDocument,
            KnowledgeChunk.document_id == KnowledgeDocument.id
        )
        .where(
            KnowledgeDocument.source_id == source.id
        )
        .order_by(
            KnowledgeChunk.chunk_index
        )
    ).all()

    return chunks
