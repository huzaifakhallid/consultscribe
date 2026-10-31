"""One shared demo password and a signed session cookie.

Without login the app must stay on localhost (docs/SPEC.md); this is the
smallest gate that keeps strangers from spending the Groq quota.
"""

import hashlib
import hmac
import time

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from app.settings import get_settings

COOKIE = "consultscribe_session"
LIFETIME_SECONDS = 12 * 60 * 60
OPEN_PATHS = {"/api/session", "/api/login", "/api/logout"}

router = APIRouter(prefix="/api")


class LoginIn(BaseModel):
    password: str


class SessionOut(BaseModel):
    logged_in: bool


def sign(expires: int) -> str:
    key = get_settings().session_secret.encode()
    return hmac.new(key, str(expires).encode(), hashlib.sha256).hexdigest()


def make_token(now: float) -> str:
    expires = int(now) + LIFETIME_SECONDS
    return f"{expires}.{sign(expires)}"


def token_valid(token: str | None, now: float) -> bool:
    if not token or "." not in token:
        return False
    expires, signature = token.split(".", 1)
    if not expires.isdigit() or int(expires) < now:
        return False
    return hmac.compare_digest(signature, sign(int(expires)))


def logged_in(request: Request) -> bool:
    return token_valid(request.cookies.get(COOKIE), time.time())


def needs_login(path: str) -> bool:
    return path.startswith("/api/") and path not in OPEN_PATHS


@router.get("/session")
def session(request: Request) -> SessionOut:
    return SessionOut(logged_in=logged_in(request))


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response) -> SessionOut:
    from app.api import ApiError

    expected = get_settings().demo_password.encode()
    if not hmac.compare_digest(body.password.encode(), expected):
        raise ApiError(401, "wrong_password", "That password is not right.")
    https = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
    response.set_cookie(
        COOKIE,
        make_token(time.time()),
        max_age=LIFETIME_SECONDS,
        httponly=True,
        secure=https,
        samesite="none" if https else "lax",
    )
    return SessionOut(logged_in=True)


@router.post("/logout")
def logout(response: Response) -> SessionOut:
    response.delete_cookie(COOKIE)
    return SessionOut(logged_in=False)
