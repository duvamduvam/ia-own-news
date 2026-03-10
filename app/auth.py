import secrets
from datetime import datetime, timedelta
from fastapi import Request, HTTPException
from fastapi.responses import RedirectResponse
from starlette.middleware.base import BaseHTTPMiddleware
from app.config import settings

# Tokens en mémoire (reset au redémarrage du container)
valid_tokens: dict[str, datetime] = {}
TOKEN_EXPIRY_HOURS = 24 * 7


def create_token() -> str:
    token = secrets.token_urlsafe(32)
    valid_tokens[token] = datetime.utcnow() + timedelta(hours=TOKEN_EXPIRY_HOURS)
    return token


def verify_token(token: str) -> bool:
    if token not in valid_tokens:
        return False
    if datetime.utcnow() > valid_tokens[token]:
        del valid_tokens[token]
        return False
    return True


def verify_password(password: str) -> bool:
    return password == settings.app_password


def get_current_token(request: Request) -> str:
    token = request.cookies.get("auth_token")
    if not token or not verify_token(token):
        raise HTTPException(status_code=401, detail="Non authentifié")
    return token


class AuthMiddleware(BaseHTTPMiddleware):
    PUBLIC_PATHS = {"/login", "/health", "/static"}

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        if any(path.startswith(p) for p in self.PUBLIC_PATHS):
            return await call_next(request)

        token = request.cookies.get("auth_token")
        if not token or not verify_token(token):
            if path.startswith("/api/"):
                raise HTTPException(status_code=401, detail="Non authentifié")
            return RedirectResponse(url=f"/login?next={path}", status_code=302)

        return await call_next(request)
