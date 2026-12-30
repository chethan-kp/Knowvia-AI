
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse


router = APIRouter(
    tags=["Widget Assets"]
)

PROJECT_ROOT = Path(__file__).resolve().parents[4]

WIDGET_FILE = (
    PROJECT_ROOT
    / "frontend"
    / "dist-widget"
    / "knowvia-widget.js"
)


@router.get(
    "/widget.js",
    include_in_schema=False
)
def serve_widget_script():

    if not WIDGET_FILE.is_file():
        raise HTTPException(
            status_code=404,
            detail=(
                "Widget script not found. "
                "Run npm.cmd run build:widget first."
            )
        )

    return FileResponse(
        path=WIDGET_FILE,
        media_type="application/javascript",
        headers={
            "Cache-Control": "no-cache"
        }
    )
