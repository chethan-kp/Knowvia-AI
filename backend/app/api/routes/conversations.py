from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models import (
    Business,
    User,
    Conversation,
    ConversationMessage
)
from app.schemas.conversation import (
    ConversationCreate,
    ConversationMessageRequest,
    ConversationResponse,
    ConversationDetailResponse
)
from app.services.chat_service import answer_business_question


router = APIRouter(
    prefix="/businesses/{business_id}/conversations",
    tags=["Conversations"]
)


def verify_business_access(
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


def get_owned_conversation(
    conversation_id: UUID,
    business_id: UUID,
    db: Session,
    current_user: User
):
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.business_id == business_id,
            Conversation.user_id == current_user.id,
            Conversation.is_active.is_(True)
        )
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return conversation


@router.post(
    "/",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED
)
def create_conversation(
    business_id: UUID,
    conversation_data: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    business = verify_business_access(
        business_id, db, current_user
    )

    conversation = Conversation(
        business_id=business.id,
        user_id=current_user.id,
        title=conversation_data.title
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation


@router.get(
    "/",
    response_model=list[ConversationResponse]
)
def list_conversations(
    business_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_business_access(
        business_id, db, current_user
    )

    conversations = db.scalars(
        select(Conversation)
        .where(
            Conversation.business_id == business_id,
            Conversation.user_id == current_user.id,
            Conversation.is_active.is_(True)
        )
        .order_by(Conversation.updated_at.desc())
    ).all()

    return conversations


@router.get(
    "/{conversation_id}",
    response_model=ConversationDetailResponse
)
def get_conversation(
    business_id: UUID,
    conversation_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_business_access(
        business_id, db, current_user
    )

    conversation = get_owned_conversation(
        conversation_id, business_id, db, current_user
    )

    messages = db.scalars(
        select(ConversationMessage)
        .where(
            ConversationMessage.conversation_id == conversation.id
        )
        .order_by(ConversationMessage.created_at.asc())
    ).all()

    return {
        "id": conversation.id,
        "business_id": conversation.business_id,
        "user_id": conversation.user_id,
        "visitor_id": conversation.visitor_id,
        "title": conversation.title,
        "is_active": conversation.is_active,
        "created_at": conversation.created_at,
        "updated_at": conversation.updated_at,
        "messages": messages
    }


@router.post(
    "/{conversation_id}/messages",
    response_model=ConversationDetailResponse
)
def send_message(
    business_id: UUID,
    conversation_id: UUID,
    message_data: ConversationMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_business_access(
        business_id, db, current_user
    )

    conversation = get_owned_conversation(
        conversation_id, business_id, db, current_user
    )

    try:
        # Generate an answer using the existing RAG engine.
        result = answer_business_question(
            business_id=business_id,
            question=message_data.question
        )

        # Save the user's message.
        user_message = ConversationMessage(
            conversation_id=conversation.id,
            role="user",
            content=message_data.question
        )

        # Save the AI response.
        assistant_message = ConversationMessage(
            conversation_id=conversation.id,
            role="assistant",
            content=result["answer"]
        )

        db.add_all([
            user_message,
            assistant_message
        ])

        # Set the conversation title from its first question.
        if not conversation.title:
            conversation.title = message_data.question[:255]

        db.commit()

    except Exception as exc:
        db.rollback()

        raise HTTPException(
            status_code=502,
            detail="Unable to process conversation message"
        ) from exc

    db.refresh(conversation)

    messages = db.scalars(
        select(ConversationMessage)
        .where(
            ConversationMessage.conversation_id == conversation.id
        )
        .order_by(ConversationMessage.created_at.asc())
    ).all()

    return {
        "id": conversation.id,
        "business_id": conversation.business_id,
        "user_id": conversation.user_id,
        "visitor_id": conversation.visitor_id,
        "title": conversation.title,
        "is_active": conversation.is_active,
        "created_at": conversation.created_at,
        "updated_at": conversation.updated_at,
        "messages": messages
    }