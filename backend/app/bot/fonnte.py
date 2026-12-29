import asyncio
from datetime import UTC, datetime, timedelta
from urllib.parse import urlparse

import httpx
from sqlalchemy import select, update

from ..core.config import config
from ..core.database import sessions
from ..core.security import cipher
from ..models import Conversation, Delivery, Settings


async def api(client, endpoint, **fields):
    token = config.fonnte_token.get_secret_value()
    if not token:
        raise RuntimeError("Token Fonnte belum diisi")
    r = await client.post(
        "https://api.fonnte.com/" + endpoint,
        headers={"Authorization": token},
        data=fields,
    )
    r.raise_for_status()
    result = r.json()
    if not isinstance(result, dict):
        raise TypeError("Respons Fonnte tidak valid")
    return result


async def profile(client):
    device = await api(client, "device")
    if not device.get("status") or str(device.get("device")) != config.fonnte_device:
        raise RuntimeError("Perangkat tidak sesuai")
    return device


async def register():
    async with httpx.AsyncClient(timeout=12, trust_env=False) as client:
        tunnels = (await client.get("http://127.0.0.1:4040/api/tunnels")).json()[
            "tunnels"
        ]
        urls = [
            t["public_url"]
            for t in tunnels
            if t["public_url"].startswith("https://")
            and t["config"]["addr"].rstrip("/")
            in ("http://localhost:8003", "http://127.0.0.1:8003", "http://[::1]:8003")
            and not t["config"].get("inspect", True)
        ]
        if len(urls) != 1:
            raise RuntimeError("Jalankan satu tunnel ngrok http 8003 --inspect=false")
        domain = urls[0].rstrip("/")
        if not (urlparse(domain).hostname or "").endswith(
            (
                ".ngrok-free.app",
                ".ngrok-free.dev",
                ".ngrok.app",
                ".ngrok.dev",
                ".ngrok.io",
            )
        ):
            raise RuntimeError("Domain ngrok tidak dikenali")
        device = await profile(client)
        secret = config.fonnte_webhook_secret.get_secret_value()
        if len(secret) < 32 or device.get("device_status") != "connect":
            raise RuntimeError("Periksa secret dan koneksi perangkat")
        path = domain + "/webhooks/fonnte/"
        # Probe stateless status route before changing device configuration.
        try:
            probe = await client.post(
                path + "status/" + secret,
                json={"device": config.fonnte_device, "id": "health-probe"},
            )
            if probe.status_code != 200 or not probe.json().get("ok"):
                raise ValueError
        except (ValueError, TypeError, httpx.HTTPError):
            raise RuntimeError("Webhook tidak dapat dijangkau") from None
        result = await api(
            client,
            "update-device",
            device=config.fonnte_device,
            name=device["name"],
            webhook=path + secret,
            webhookstatus=path + "status/" + secret,
            autoread="true",
            personal="true",
            group="false",
            quick="false",
        )
        if not result.get("status"):
            raise RuntimeError("Fonnte menolak konfigurasi")
        print("Webhook pesan dan status terdaftar:", domain)


async def send_one(client):
    async with sessions.begin() as db:
        if not await db.scalar(select(Settings.chatbot_enabled)):
            return False
        row = await db.scalar(
            select(Delivery)
            .where(Delivery.state == "pending", Delivery.ready_at <= datetime.now(UTC))
            .order_by(Delivery.ready_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if not row:
            return False
        contact = await db.get(Conversation, row.conversation_id)
        number = contact.phone
        if not config.permitted(number):
            row.state = "held"
            row.failure = "not_allowed"
            return True
        row.state = "processing"
        row.attempts += 1
        body = cipher.decrypt(row.payload_cipher).decode()
    try:
        result = await api(
            client,
            "send",
            target=number,
            message=body,
            countryCode="62",
            preview="false",
            sequence="true",
        )
        ids = result.get("id")
        ref = ids[0] if isinstance(ids, list) and ids else ids
        if result.get("status") is True:
            row.provider_ref = str(ref) if ref else None
            row.state = "accepted"
            row.failure = None
        else:
            row.state = "failed"
            row.failure = "provider_rejected"
    except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout):
        row.state = "pending" if row.attempts < 4 else "failed"
        row.ready_at = datetime.now(UTC) + timedelta(seconds=2**row.attempts)
        row.failure = "connection"
    except (ValueError, TypeError, httpx.HTTPError):
        row.state = "unknown"
        row.failure = "unconfirmed"
    async with sessions.begin() as db:
        db.add(row)
    return True


async def heartbeat(client):
    try:
        online = (await profile(client)).get("device_status") == "connect"
    except (ValueError, TypeError, httpx.HTTPError, RuntimeError):
        online = False
    async with sessions.begin() as db:
        await db.execute(
            update(Settings).values(
                device_connected=online, worker_seen_at=datetime.now(UTC)
            )
        )
    return online


if __name__ == "__main__":
    try:
        asyncio.run(register())
    except httpx.HTTPError as exc:
        raise SystemExit(
            "Periksa API ngrok lokal dan jaringan Fonnte: " + type(exc).__name__
        ) from None
