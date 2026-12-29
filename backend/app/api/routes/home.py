from fastapi import APIRouter

router = APIRouter()


@router.get("/", tags=["Home"])
def home():
    return {
        "message": "Welcome to Knowvia AI!",
        "status": "Backend is running successfully"
    }
