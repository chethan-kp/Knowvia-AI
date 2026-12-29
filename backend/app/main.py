from fastapi import FastAPI

from app.core.config import settings
from app.api.routes import home, health

app = FastAPI(
    title=settings.app_name,
    description="AI-Powered Multi-Business Website Assistant",
    version=settings.app_version,
    debug=settings.debug
)

# Register API routes
app.include_router(home.router)
app.include_router(health.router)