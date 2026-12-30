
import re
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models import Business, User, Widget
from app.schemas.widget import (
    WidgetCreate,
    WidgetUpdate,
    WidgetResponse
)


router = APIRouter(
    prefix="/businesses/{business_id}/widget",
    tags=["Chatbot Widget"]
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


def validate_domains(domains: list[str]) -> list[str]:
    """Normalize and validate allowed website hostnames."""

    normalized = []

    for domain in domains:
        domain = domain.strip().lower()

        if domain in {"localhost", "127.0.0.1"}:
            if domain not in normalized:
                normalized.append(domain)
            continue

        if (
            not domain
            or len(domain) > 253
            or "://" in domain
            or "/" in domain
            or ":" in domain
            or " " in domain
        ):
            raise HTTPException(
                status_code=422,
                detail=f"Invalid domain: {domain}"
            )

        if not re.fullmatch(
            r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}",
            domain
        ):
            raise HTTPException(
                status_code=422,
                detail=f"Invalid domain: {domain}"
            )

        if domain not in normalized:
            normalized.append(domain)

    return normalized


@router.post(
    "/",
    response_model=WidgetResponse,
    status_code=status.HTTP_201_CREATED
)
def create_widget(
    business_id: UUID,
    widget_data: WidgetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    business = verify_business_ownership(
        business_id, db, current_user
    )

    existing_widget = db.scalar(
        select(Widget).where(
            Widget.business_id == business.id
        )
    )

    if existing_widget:
        raise HTTPException(
            status_code=409,
            detail="A widget already exists for this business"
        )

    widget = Widget(
        business_id=business.id,
        allowed_domains=validate_domains(
            widget_data.allowed_domains
        )
    )

    db.add(widget)
    db.commit()
    db.refresh(widget)

    return widget


@router.get(
    "/",
    response_model=WidgetResponse
)
def get_widget(
    business_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    business = verify_business_ownership(
        business_id, db, current_user
    )

    widget = db.scalar(
        select(Widget).where(
            Widget.business_id == business.id
        )
    )

    if widget is None:
        raise HTTPException(
            status_code=404,
            detail="Widget not found"
        )

    return widget


@router.patch(
    "/",
    response_model=WidgetResponse
)
def update_widget(
    business_id: UUID,
    widget_data: WidgetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    business = verify_business_ownership(
        business_id, db, current_user
    )

    widget = db.scalar(
        select(Widget).where(
            Widget.business_id == business.id
        )
    )

    if widget is None:
        raise HTTPException(
            status_code=404,
            detail="Widget not found"
        )

    update_data = widget_data.model_dump(
        exclude_unset=True
    )

    if "allowed_domains" in update_data:
        update_data["allowed_domains"] = validate_domains(
            update_data["allowed_domains"] or []
        )

    for field, value in update_data.items():
        setattr(widget, field, value)

    db.commit()
    db.refresh(widget)

    return widget
