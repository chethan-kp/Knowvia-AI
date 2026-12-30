from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models import Business, User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import answer_business_question


router = APIRouter(
    prefix="/businesses/{business_id}/chat",
    tags=["AI Chat"]
)


@router.post("/", response_model=ChatResponse)
def chat_with_business(
    business_id: UUID,
    chat_data: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Verify that the business belongs to the logged-in user.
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

    try:
        # Retrieve website knowledge and generate an AI answer.
        result = answer_business_question(
            business_id=business.id,
            question=chat_data.question
        )

        return ChatResponse(
            business_id=business.id,
            question=chat_data.question,
            answer=result["answer"],
            sources=result["sources"]
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to generate an AI response. Please try again."
        ) from exc