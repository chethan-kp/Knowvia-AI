
from fastapi import FastAPI

from app.core.config import settings
from app.core.widget_cors import WidgetCORSMiddleware

from app.api.routes import (
    home,
    health,
    auth,
    businesses,
    knowledge,
    chat,
    conversations,
    widgets,
    public_widgets,
    widget_assets,
    documents,
    analytics
)


app = FastAPI(
    title=settings.app_name,
    description="AI-Powered Multi-Business Website Assistant",
    version=settings.app_version,
    debug=settings.debug
)


# Dynamic CORS for dashboard and public chatbot widgets.
app.add_middleware(WidgetCORSMiddleware)


# Register API routes.
app.include_router(home.router)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(businesses.router)
app.include_router(knowledge.router)
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(widgets.router)
app.include_router(public_widgets.router)
app.include_router(widget_assets.router)
app.include_router(documents.router)
app.include_router(analytics.router)