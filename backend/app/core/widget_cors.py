
import re
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import Request
from sqlalchemy import select
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from app.db.session import SessionLocal
from app.models import Widget


DASHBOARD_ORIGINS = {
    "http://localhost:5173",
    "http://127.0.0.1:5173"
}

WIDGET_PATH_PATTERN = re.compile(
    r"/public/widgets/([0-9a-fA-F-]{36})/chat"
)


def is_allowed_widget_origin(
    origin: str | None,
    allowed_domains: list[str]
) -> bool:

    if not origin:
        return False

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
            return False

        _ = parsed.port
        hostname = parsed.hostname.lower().rstrip(".")

    except ValueError:
        return False

    domains = {
        domain.lower().rstrip(".")
        for domain in allowed_domains
    }

    return hostname in domains


class WidgetCORSMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        origin = request.headers.get("origin")

        # Identify public widget chat requests.
        match = WIDGET_PATH_PATTERN.fullmatch(
            request.url.path
        )

        # -------------------------------------------------
        # PUBLIC WIDGET CORS
        # -------------------------------------------------

        if match:

            try:
                widget_id = UUID(match.group(1))
            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={"detail": "Invalid widget ID"}
                )

            with SessionLocal() as db:

                widget = db.scalar(
                    select(Widget).where(
                        Widget.id == widget_id,
                        Widget.is_active.is_(True)
                    )
                )

                if widget is None:

                    if request.method == "OPTIONS":
                        return JSONResponse(
                            status_code=404,
                            content={"detail": "Widget not found"}
                        )

                    return await call_next(request)

                allowed = is_allowed_widget_origin(
                    origin,
                    widget.allowed_domains or []
                )

            if not allowed:
                return JSONResponse(
                    status_code=403,
                    content={
                        "detail": "Website origin is not authorized"
                    }
                )

            # Handle browser preflight.
            if request.method == "OPTIONS":
                return Response(
                    status_code=204,
                    headers={
                        "Access-Control-Allow-Origin": origin,
                        "Access-Control-Allow-Methods": "POST, OPTIONS",
                        "Access-Control-Allow-Headers": "Content-Type",
                        "Access-Control-Max-Age": "600",
                        "Vary": "Origin"
                    }
                )

            response = await call_next(request)

            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Methods"] = (
                "POST, OPTIONS"
            )
            response.headers["Access-Control-Allow-Headers"] = (
                "Content-Type"
            )
            response.headers["Vary"] = "Origin"

            return response

        # -------------------------------------------------
        # LOCAL REACT DASHBOARD CORS
        # -------------------------------------------------

        dashboard_allowed = origin in DASHBOARD_ORIGINS

        if (
            request.method == "OPTIONS"
            and request.headers.get("access-control-request-method")
        ):

            if not dashboard_allowed:
                return JSONResponse(
                    status_code=403,
                    content={"detail": "CORS origin not allowed"}
                )

            return Response(
                status_code=204,
                headers={
                    "Access-Control-Allow-Origin": origin,
                    "Access-Control-Allow-Credentials": "true",
                    "Access-Control-Allow-Methods": (
                        "DELETE, GET, HEAD, OPTIONS, PATCH, POST, PUT"
                    ),
                    "Access-Control-Allow-Headers": (
                        "Authorization, Content-Type"
                    ),
                    "Access-Control-Max-Age": "600",
                    "Vary": "Origin"
                }
            )

        response = await call_next(request)

        if dashboard_allowed:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Access-Control-Allow-Methods"] = (
                "DELETE, GET, HEAD, OPTIONS, PATCH, POST, PUT"
            )
            response.headers["Access-Control-Allow-Headers"] = (
                "Authorization, Content-Type"
            )
            response.headers["Vary"] = "Origin"

        return response
