from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException

from .api import admin, bookings, schedule
from .core import security
from .core.database import engine


@asynccontextmanager
async def lifespan(app):
    yield
    await engine.dispose()


app = FastAPI(title="API Klinik", lifespan=lifespan)
for module in (security, admin, schedule, bookings):
    app.include_router(module.router)


@app.middleware("http")
async def private(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(HTTPException)
@app.exception_handler(RequestValidationError)
@app.exception_handler(SQLAlchemyError)
@app.exception_handler(OSError)
async def error(request, exc):
    if isinstance(exc, HTTPException):
        status, message = exc.status_code, exc.detail
    elif isinstance(exc, RequestValidationError):
        status, message = 422, "Periksa format dan kelengkapan data."
    elif isinstance(exc, IntegrityError):
        status, message = 409, "NIK atau slot sudah digunakan."
    else:
        status, message = 503, "Database tidak tersedia."
    return JSONResponse(
        {"code": status, "message": message, "request_id": str(uuid4())},
        status_code=status,
    )
