from fastapi import FastAPI

from app.api.routes import home, health

app = FastAPI(
    title="Knowvia AI",
    description="AI-Powered Multi-Business Website Assistant",
    version="1.0.0"
)

# Register API routes
app.include_router(home.router)
app.include_router(health.router)