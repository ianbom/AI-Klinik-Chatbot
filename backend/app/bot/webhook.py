import json
import re
import secrets
import time
from datetime import UTC, datetime, timedelta

from fastapi import FastAPI, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from ..core.config import config
from ..core.database import DB
from ..core.security import cipher, keyed
from ..models import Delivery, Inbox, Message, Settings
from ..services.clinic import conversation

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


async def read(request, secret):
    expected = config.fonnte_webhook_secret.get_secret_value()
    if len(expected) < 32 or not secrets.compare_digest(
        secret.encode(), expected.encode()
    ):
        raise HTTPException(404)
    raw = bytearray()
    async for chunk in request.stream():
        raw.extend(chunk)
        if len(raw) > 65536:
            raise HTTPException(413)
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        raise HTTPException(400) from None
    if not isinstance(data, dict):
        raise HTTPException(400)
    if str(data.get("device")) != config.fonnte_device:
        raise HTTPException(403)
    return data


@app.post("/webhooks/fonnte/{secret}")
async def incoming(secret: str, request: Request, db: DB):
    data = await read(request, secret)
    sender = str(data.get("sender", "")).lstrip("+")
    if (
        not re.fullmatch("[1-9][0-9]{7,14}", sender)
        or not config.permitted(sender)
        or data.get("member")
        or any(
            str(data.get(k)).lower() in ("1", "true")
            for k in ("isGroup", "fromMe", "is_from_me", "is_group", "broadcast")
        )
    ):
        return {"ok": True}
    if not await db.scalar(select(Settings.chatbot_enabled)):
        return {"ok": True}
    text = data.get("caption") or data.get("message") or data.get("text") or ""
    if not isinstance(text, str) or "\x00" in text:
        raise HTTPException(422)
    media_type = None
    kind = str(data.get("type", "")).lower()
    if (
        data.get("url")
        or data.get("filename")
        or kind in {"image", "photo", "document", "video", "audio", "sticker"}
    ):
        filename = (
            str(data.get("filename") or data.get("url") or "").split("?")[0].lower()
        )
        if kind in {"image", "photo"} or filename.endswith(
            (".jpg", ".jpeg", ".png", ".webp", ".heic")
        ):
            media_type = "Foto"
        elif (
            kind == "document"
            or data.get("filename")
            or filename.endswith((".pdf", ".doc", ".docx", ".xlsx"))
        ):
            media_type = "Dokumen"
        else:
            media_type = "Lampiran"
        text = f"[{media_type}]" + ("\n" + text if text else "")
    elif not text.strip():
        return {"ok": True}
    try:
        payload = cipher.encrypt(text.encode())
    except UnicodeEncodeError:
        raise HTTPException(422) from None
    marker = data.get("inboxid")
    if not marker or str(marker) == "0":
        marker = [data.get("timestamp") or int(time.time() // 15), text]
    key = keyed(json.dumps([config.fonnte_device, sender, marker])).hex()
    cid = await conversation(db, sender)
    if await db.scalar(select(Inbox.id).where(Inbox.event_key == key)):
        return {"ok": True}
    count = await db.scalar(
        select(func.count(Inbox.id)).where(
            Inbox.conversation_id == cid,
            Inbox.created_at > datetime.now(UTC) - timedelta(minutes=1),
        )
    )
    if count >= 40:
        raise HTTPException(429)
    created = await db.scalar(
        insert(Inbox)
        .values(
            conversation_id=cid,
            event_key=key,
            payload_cipher=payload,
            media_type=media_type,
        )
        .on_conflict_do_nothing(index_elements=[Inbox.event_key])
        .returning(Inbox.created_at)
    )
    if created:
        db.add(
            Message(
                conversation_id=cid,
                event_key=key,
                created_at=created,
                direction="in",
                text=text,
            )
        )
    return {"ok": True}


@app.post("/webhooks/fonnte/status/{secret}")
async def status(secret: str, request: Request, db: DB):
    data = await read(request, secret)
    ref = str(data.get("id", ""))
    if not ref:
        raise HTTPException(422)
    row = await db.scalar(
        select(Delivery).where(Delivery.provider_ref == ref).with_for_update()
    )
    if row:
        states = {
            "pending": "accepted",
            "processing": "accepted",
            "sent": "sent",
            "delivered": "delivered",
            "read": "read",
            "failed": "failed",
            "invalid": "failed",
            "received": "delivered",
            "delivery_ack": "delivered",
            "server_ack": "sent",
        }
        rank = ["accepted", "failed", "sent", "delivered", "read"]
        for field in ("status", "state"):
            value = states.get(str(data.get(field)).lower())
            if value and (
                row.state not in rank or rank.index(value) > rank.index(row.state)
            ):
                row.state = value
    return {"ok": True}
