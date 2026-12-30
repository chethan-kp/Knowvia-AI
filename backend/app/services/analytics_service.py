
from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import (
    Business,
    KnowledgeSource,
    Conversation,
    ConversationMessage
)


def get_analytics_overview(
    db: Session,
    user_id: UUID
) -> dict:
    """Return account-specific analytics from stored records."""

    # -----------------------------------------
    # 1. BUSINESS STATISTICS
    # -----------------------------------------

    business_result = db.execute(
        select(
            func.count(Business.id),
            func.sum(
                case(
                    (Business.is_active.is_(True), 1),
                    else_=0
                )
            )
        ).where(
            Business.owner_user_id == user_id
        )
    ).one()

    total_businesses = int(business_result[0] or 0)
    active_businesses = int(business_result[1] or 0)

    # -----------------------------------------
    # 2. KNOWLEDGE SOURCE STATISTICS
    # -----------------------------------------

    source_result = db.execute(
        select(
            func.count(KnowledgeSource.id),

            func.sum(
                case(
                    (KnowledgeSource.source_type == "website", 1),
                    else_=0
                )
            ),

            func.sum(
                case(
                    (KnowledgeSource.source_type == "document", 1),
                    else_=0
                )
            ),

            func.sum(
                case(
                    (KnowledgeSource.status == "completed", 1),
                    else_=0
                )
            ),

            func.sum(
                case(
                    (KnowledgeSource.status == "failed", 1),
                    else_=0
                )
            ),

            func.sum(
                case(
                    (KnowledgeSource.status == "pending", 1),
                    else_=0
                )
            ),

            func.sum(
                case(
                    (KnowledgeSource.status == "processing", 1),
                    else_=0
                )
            )

        )
        .join(
            Business,
            KnowledgeSource.business_id == Business.id
        )
        .where(
            Business.owner_user_id == user_id
        )
    ).one()

    # -----------------------------------------
    # 3. CONVERSATION STATISTICS
    # -----------------------------------------

    conversation_result = db.execute(
        select(
            func.count(Conversation.id),

            func.sum(
                case(
                    (Conversation.visitor_id.is_not(None), 1),
                    else_=0
                )
            ),

            func.sum(
                case(
                    (Conversation.user_id.is_not(None), 1),
                    else_=0
                )
            ),

            func.count(
                func.distinct(Conversation.visitor_id)
            )

        )
        .join(
            Business,
            Conversation.business_id == Business.id
        )
        .where(
            Business.owner_user_id == user_id
        )
    ).one()

    # -----------------------------------------
    # 4. MESSAGE STATISTICS
    # -----------------------------------------

    message_result = db.execute(
        select(
            func.count(ConversationMessage.id),

            func.sum(
                case(
                    (ConversationMessage.role == "user", 1),
                    else_=0
                )
            ),

            func.sum(
                case(
                    (ConversationMessage.role == "assistant", 1),
                    else_=0
                )
            )

        )
        .join(
            Conversation,
            ConversationMessage.conversation_id == Conversation.id
        )
        .join(
            Business,
            Conversation.business_id == Business.id
        )
        .where(
            Business.owner_user_id == user_id
        )
    ).one()

    # -----------------------------------------
    # 5. DAILY ACTIVITY - LAST 7 DAYS
    # -----------------------------------------

    today = date.today()
    start_date = today - timedelta(days=6)

    dates = [
        (start_date + timedelta(days=index)).isoformat()
        for index in range(7)
    ]

    daily_conversations = {
        day: 0 for day in dates
    }

    daily_messages = {
        day: 0 for day in dates
    }

    conversation_activity = db.execute(
        select(
            func.date(Conversation.created_at),
            func.count(Conversation.id)
        )
        .join(
            Business,
            Conversation.business_id == Business.id
        )
        .where(
            Business.owner_user_id == user_id,
            func.date(Conversation.created_at) >= dates[0]
        )
        .group_by(
            func.date(Conversation.created_at)
        )
    ).all()

    for activity_date, count in conversation_activity:
        if activity_date in daily_conversations:
            daily_conversations[activity_date] = int(count)

    message_activity = db.execute(
        select(
            func.date(ConversationMessage.created_at),
            func.count(ConversationMessage.id)
        )
        .join(
            Conversation,
            ConversationMessage.conversation_id == Conversation.id
        )
        .join(
            Business,
            Conversation.business_id == Business.id
        )
        .where(
            Business.owner_user_id == user_id,
            func.date(ConversationMessage.created_at) >= dates[0]
        )
        .group_by(
            func.date(ConversationMessage.created_at)
        )
    ).all()

    for activity_date, count in message_activity:
        if activity_date in daily_messages:
            daily_messages[activity_date] = int(count)

    daily_activity = [
        {
            "date": day,
            "conversations": daily_conversations[day],
            "messages": daily_messages[day]
        }
        for day in dates
    ]

    # -----------------------------------------
    # 6. POPULAR QUESTIONS
    # -----------------------------------------

    popular_questions = db.execute(
        select(
            Conversation.title,
            func.count(Conversation.id).label("question_count")
        )
        .join(
            Business,
            Conversation.business_id == Business.id
        )
        .where(
            Business.owner_user_id == user_id,
            Conversation.title.is_not(None),
            Conversation.title != ""
        )
        .group_by(
            Conversation.title
        )
        .order_by(
            func.count(Conversation.id).desc()
        )
        .limit(5)
    ).all()

    popular_question_data = [
        {
            "question": question[:255],
            "count": int(count)
        }
        for question, count in popular_questions
    ]

    # -----------------------------------------
    # 7. FINAL ANALYTICS RESPONSE
    # -----------------------------------------

    return {
        "businesses": {
            "total": total_businesses,
            "active": active_businesses,
            "inactive": total_businesses - active_businesses
        },

        "knowledge": {
            "total": int(source_result[0] or 0),
            "websites": int(source_result[1] or 0),
            "documents": int(source_result[2] or 0),
            "completed": int(source_result[3] or 0),
            "failed": int(source_result[4] or 0),
            "pending": int(source_result[5] or 0),
            "processing": int(source_result[6] or 0)
        },

        "conversations": {
            "total": int(conversation_result[0] or 0),
            "visitor": int(conversation_result[1] or 0),
            "dashboard": int(conversation_result[2] or 0),
            "unique_visitors": int(conversation_result[3] or 0)
        },

        "messages": {
            "total": int(message_result[0] or 0),
            "user": int(message_result[1] or 0),
            "assistant": int(message_result[2] or 0)
        },

        "daily_activity": daily_activity,

        "popular_questions": popular_question_data
    }
