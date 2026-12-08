"""SRM student API.

Run:  .venv\\Scripts\\uvicorn app.main:app --port 8000   (from api/)
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .academia.errors import AcademiaError
from .config import settings
from .routes import auth, student

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("api")

app = FastAPI(title="SRM Student API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth.router)
app.include_router(auth.sessions_router)
app.include_router(student.router)


def _err(status: int, code: str, message: str, **extra) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message, **extra}}, status_code=status)


@app.exception_handler(AcademiaError)
async def academia_error(_: Request, e: AcademiaError):
    log.info("academia error %s: %s", e.code, e.message)
    return _err(e.status, e.code, e.message, **e.extra)


@app.exception_handler(HTTPException)
async def http_error(_: Request, e: HTTPException):
    d = e.detail if isinstance(e.detail, dict) else {"code": "error", "message": str(e.detail)}
    return _err(e.status_code, d.get("code", "error"), d.get("message", ""))


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, e: RequestValidationError):
    return _err(422, "invalid_request", "; ".join(err["msg"] for err in e.errors()))


@app.get("/api/health")
async def health():
    return {"ok": True}
