from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models import Business, User
from app.schemas.business import (
    BusinessCreate,
    BusinessUpdate,
    BusinessResponse
)

router = APIRouter(
    prefix="/businesses",
    tags=["Businesses"]
)


@router.post(
    "/",
    response_model=BusinessResponse,
    status_code=status.HTTP_201_CREATED
)
def create_business(
    business_data: BusinessCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_business = Business(
        name=business_data.name,
        website_url=(
            str(business_data.website_url)
            if business_data.website_url else None
        ),
        owner_user_id=current_user.id
    )

    db.add(new_business)
    db.commit()
    db.refresh(new_business)

    return new_business

@router.get("/", response_model=list[BusinessResponse])
def get_businesses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    businesses = db.scalars(
        select(Business).where(
            Business.owner_user_id == current_user.id
        ).order_by(Business.created_at.desc())
    ).all()

    return businesses


@router.get("/{business_id}", response_model=BusinessResponse)
def get_business(
    business_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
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


@router.patch("/{business_id}", response_model=BusinessResponse)
def update_business(
    business_id: UUID,
    business_data: BusinessUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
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

    update_data = business_data.model_dump(exclude_unset=True)

    if "website_url" in update_data:
        website_url = update_data["website_url"]
        update_data["website_url"] = (
            str(website_url) if website_url else None
        )

    for field, value in update_data.items():
        setattr(business, field, value)

    db.commit()
    db.refresh(business)

    return business


@router.delete("/{business_id}")
def delete_business(
    business_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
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

    business.is_active = False

    db.commit()

    return {
        "message": "Business deactivated successfully"
    }