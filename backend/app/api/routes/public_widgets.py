
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Request
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.rate_limiter import enforce_rate_limit

from app.models import (
    Business,
    Widget,
    Conversation,
    ConversationMessage
)

from app.schemas.public_widget import (
    PublicWidgetChatRequest,
    PublicWidgetChatResponse
)

from app.services.chat_service import answer_business_question


router = APIRouter(
    prefix="/public/widgets",
    tags=["Public Chatbot Widget"]
)


def verify_widget_origin(
    origin: str | None,
    allowed_domains: list[str]
) -> None:
    """Allow browser requests only from configured website domains."""

    if not origin:
        raise HTTPException(
            status_code=403,
            detail="Missing website origin"
        )

    try:
        parsed = urlsplit(origin)

        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in ("", "/")
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Invalid origin")

        _ = parsed.port
        hostname = parsed.hostname.lower().rstrip(".")

    except ValueError:
        raise HTTPException(
            status_code=403,
            detail="Invalid website origin"
        )

    normalized_domains = {
        domain.lower().rstrip(".")
        for domain in allowed_domains
    }

    if hostname not in normalized_domains:
        raise HTTPException(
            status_code=403,
            detail="This website is not authorized to use the widget"
        )


@router.post(
    "/{widget_id}/chat",
    response_model=PublicWidgetChatResponse
)
def public_widget_chat(
    widget_id: UUID,
    message_data: PublicWidgetChatRequest,
    request: Request,
    origin: str | None = Header(
        default=None,
        alias="Origin"
    ),
    db: Session = Depends(get_db)
):

    # Step 1: Find the active widget.
    widget = db.scalar(
        select(Widget).where(
            Widget.id == widget_id,
            Widget.is_active.is_(True)
        )
    )

    if widget is None:
        raise HTTPException(
            status_code=404,
            detail="Widget not found or inactive"
        )

    # Step 2: Verify the website origin.
    verify_widget_origin(
        origin=origin,
        allowed_domains=widget.allowed_domains or []
    )

    # Step 3: Apply per-widget, per-client rate limiting.
    client_ip = (
        request.client.host
        if request.client is not None
        else "unknown"
    )

    rate_limit_key = f"{widget_id}:{client_ip}"

    enforce_rate_limit(
        identifier=rate_limit_key,
        limit=10,
        window_seconds=60
    )

    # Step 4: Verify the associated business.
    business = db.scalar(
        select(Business).where(
            Business.id == widget.business_id,
            Business.is_active.is_(True)
        )
    )

    if business is None:
        raise HTTPException(
            status_code=404,
            detail="Business not found or inactive"
        )

    # Step 5: Verify an existing visitor conversation.
    conversation = None

    if message_data.conversation_id:

        conversation = db.scalar(
            select(Conversation).where(
                Conversation.id == message_data.conversation_id,
                Conversation.business_id == business.id,
                Conversation.visitor_id == message_data.visitor_id,
                Conversation.user_id.is_(None),
                Conversation.is_active.is_(True)
            )
        )

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Visitor conversation not found"
            )

    try:
        # Step 6: Generate an answer using the existing RAG engine.
        result = answer_business_question(
            business_id=business.id,
            question=message_data.question
        )

        # Step 7: Create a new visitor conversation if needed.
        if conversation is None:

            conversation = Conversation(
                business_id=business.id,
                user_id=None,
                visitor_id=message_data.visitor_id,
                title=message_data.question[:255]
            )

            db.add(conversation)
            db.flush()

        # Step 8: Store both messages.
        user_message = ConversationMessage(
            conversation_id=conversation.id,
            role="user",
            content=message_data.question
        )

        assistant_message = ConversationMessage(
            conversation_id=conversation.id,
            role="assistant",
            content=result["answer"]
        )

        db.add_all([
            user_message,
            assistant_message
        ])

        db.commit()

        return {
            "conversation_id": conversation.id,
            "visitor_id": message_data.visitor_id,
            "answer": result["answer"],
            "sources": result["sources"]
        }

    except Exception as exc:
        db.rollback()

        raise HTTPException(
            status_code=502,
            detail="Unable to process the widget chat message"
        ) from exc
