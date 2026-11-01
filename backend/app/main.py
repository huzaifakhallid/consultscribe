"""FastAPI app. Startup fails fast on missing config."""

import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from app import auth, db, jobs
from app.api import ApiError, router
from app.settings import get_settings

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    get_settings()
    db.init_db()
    jobs.fail_interrupted()
    yield


app = FastAPI(title="ConsultScribe", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(router)


@app.middleware("http")
async def require_login(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    if auth.needs_login(request.url.path) and not auth.logged_in(request):
        return error(401, "login_required", "Log in with the demo password to continue.")
    return await call_next(request)


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


@app.exception_handler(ApiError)
async def api_error(_: Request, exc: ApiError) -> JSONResponse:
    return error(exc.status, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    first = exc.errors()[0]
    where = ".".join(str(p) for p in first["loc"][1:])
    return error(422, "invalid_request", f"{where}: {first['msg']}")


@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
    return error(exc.status_code, "http_error", str(exc.detail))


# In the deployed image the built frontend is served from the same origin.
if dist := get_settings().frontend_dist:
    app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
