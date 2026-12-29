import hashlib
import hmac
import secrets
from collections import deque
from datetime import UTC, datetime, timedelta
from time import monotonic
from typing import Annotated

from cryptography.fernet import Fernet
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pwdlib import PasswordHash
from sqlalchemy import delete, select
from starlette.concurrency import run_in_threadpool

from ..models import Admin, Audit, Session
from ..schemas import Login
from .config import config
from .database import DB

cipher = Fernet(config.data_encryption_key.get_secret_value())


def keyed(value: str):
    return hmac.digest(
        config.lookup_key.get_secret_value().encode(), value.encode(), "sha256"
    )


def csrf(token: str):
    return keyed("csrf:" + token).hex()


def hashed(token: str):
    return hashlib.sha256(token.encode()).digest()


def origin(request: Request):
    if request.headers.get("origin") != config.app_origin:
        raise HTTPException(403, "Asal permintaan tidak sah.")


def audit(db, admin, action, target=""):
    db.add(Audit(admin_id=admin.id, action=action, target=str(target)))


async def authorized(request: Request, db: DB):
    token = request.cookies.get("clinic_session", "")
    admin = await db.scalar(
        select(Admin)
        .join(Session)
        .where(
            Session.token_hash == hashed(token), Session.expires_at > datetime.now(UTC)
        )
    )
    if not admin:
        raise HTTPException(401, "Silakan masuk kembali.")
    if request.method not in ("GET", "HEAD"):
        origin(request)
        if not secrets.compare_digest(
            request.headers.get("x-csrf-token", "").encode(), csrf(token).encode()
        ):
            raise HTTPException(403, "Token sesi tidak valid.")
    return admin


User = Annotated[Admin, Depends(authorized)]
router = APIRouter(prefix="/api/session")
passwords = PasswordHash.recommended()
# ponytail: satu proses lokal. Terapkan pembatasan bersama di reverse proxy sebelum menambah worker.
attempts = deque()


@router.post("")
async def login(data: Login, request: Request, response: Response, db: DB):
    origin(request)
    ip = request.client.host if request.client else ""
    now = monotonic()
    while attempts and attempts[0][0] < now - 60:
        attempts.popleft()
    if sum(addr == ip or name == data.login for _, addr, name in attempts) >= 10:
        raise HTTPException(
            429, "Terlalu banyak percobaan. Coba lagi dalam satu menit."
        )
    attempt = (now, ip, data.login)
    attempts.append(attempt)
    admin = await db.scalar(select(Admin))
    if (
        not admin
        or not await run_in_threadpool(
            passwords.verify, data.password, admin.password_hash
        )
        or data.login != admin.login
    ):
        raise HTTPException(401, "Email atau kata sandi salah.")
    if attempt in attempts:
        attempts.remove(attempt)
    token = secrets.token_urlsafe(32)
    current = datetime.now(UTC)
    await db.execute(
        delete(Session).where(
            (Session.expires_at <= current)
            | (Session.token_hash == hashed(request.cookies.get("clinic_session", "")))
        )
    )
    db.add(
        Session(
            admin_id=admin.id,
            token_hash=hashed(token),
            expires_at=current + timedelta(hours=12),
        )
    )
    response.set_cookie(
        "clinic_session",
        token,
        max_age=43200,
        httponly=True,
        samesite="strict",
        secure=config.app_origin.startswith("https:"),
    )
    return {"email": admin.login, "csrf": csrf(token)}


@router.get("")
async def me(request: Request, admin: User):
    return {"email": admin.login, "csrf": csrf(request.cookies["clinic_session"])}


@router.delete("", status_code=204)
async def logout(request: Request, response: Response, db: DB, admin: User):
    await db.execute(
        delete(Session).where(
            Session.token_hash == hashed(request.cookies["clinic_session"])
        )
    )
    response.delete_cookie("clinic_session")
