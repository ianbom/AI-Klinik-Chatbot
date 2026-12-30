"""Satu proses backend per operasi, dengan database dan checkpoint terisolasi."""

import asyncio
import json
import os
import re
import secrets
import subprocess
import sys
from datetime import datetime, time, timedelta
from functools import partial
from time import perf_counter
from unittest.mock import patch
from uuid import UUID

import httpx
import psycopg
from catalog import DAY
from cryptography.fernet import Fernet
from dotenv import dotenv_values
from psycopg import sql
from sqlalchemy import select, text, update
from sqlalchemy.engine import make_url
from store import BACKEND, LOCAL, BudgetLimit, database, encode, reserve, settle

TEST_DAY = DAY + timedelta(days=2)
STATE = {
    "step",
    "intent",
    "doctor_id",
    "selected_date",
    "selected_hour",
    "revision",
    "missing_fields",
    "awaiting_confirmation",
}


def local_url():
    configured = os.environ.get("EVAL_DATABASE_URL")
    url = make_url(configured or dotenv_values(BACKEND / ".env")["DATABASE_URL"])
    expected = "ai-klinik-chatbot-eval" if configured else "ai-klinik-chatbot"
    if (
        (url.drivername, url.database) != ("postgresql+asyncpg", expected)
        or url.query
        or url.host not in {"127.0.0.1", "localhost", "::1"}
    ):
        raise ValueError(
            "Target evaluasi harus PostgreSQL loopback tanpa opsi koneksi."
        )
    return url


def configure(url, name, options, number):
    os.environ.update(
        DATABASE_URL=url.set(database=name).render_as_string(hide_password=False),
        ADMIN_LOGIN="eval@example.invalid",
        ADMIN_PASSWORD=options["lookup"],
        LOOKUP_KEY=options["lookup"],
        DATA_ENCRYPTION_KEY=options["key"],
        FONNTE_TOKEN="",
        FONNTE_DEVICE="eval-device",
        FONNTE_WEBHOOK_SECRET=options["webhook"],
        CHATBOT_TEST_MODE="true",
        CHATBOT_ALLOWED_NUMBERS=number,
        LANGSMITH_TRACING="false",
        LANGCHAIN_TRACING_V2="false",
    )


def ensure_owned(db, name, owner, template=None):
    row = db.execute(
        "SELECT shobj_description(oid, 'pg_database') FROM pg_database WHERE datname=%s",
        (name,),
    ).fetchone()
    if row:
        if row[0] != owner:
            raise ValueError("Database yang sudah ada bukan milik run ini.")
        return
    identifier = sql.Identifier(name)
    suffix = (
        sql.SQL(" TEMPLATE {}").format(sql.Identifier(template))
        if template
        else sql.SQL("")
    )
    db.execute(sql.SQL("CREATE DATABASE {}").format(identifier) + suffix)
    db.execute(
        sql.SQL("COMMENT ON DATABASE {} IS {}").format(identifier, sql.Literal(owner))
    )


async def seed_database():
    from app.core.database import engine, sessions
    from app.models import Settings
    from app.seed import seed

    try:
        await verify_database(engine)
        await seed()
        async with sessions.begin() as db:
            await db.execute(update(Settings).values(chatbot_enabled=True))
    finally:
        await engine.dispose()


async def verify_database(engine):
    expected = engine.url.database
    if not re.fullmatch(r"codex_eval_[0-9a-f]{8}(?:_[0-9a-f]{12})?", expected or ""):
        raise ValueError("Nama database tidak termasuk namespace evaluasi.")
    async with engine.connect() as connection:
        if await connection.scalar(text("SELECT current_database()")) != expected:
            raise ValueError("Koneksi tidak memakai database sesi evaluasi.")


def create_session(db, url, owner, base, name, options):
    db.execute("SELECT pg_advisory_lock(hashtext(%s))", (base,))
    try:
        ensure_owned(db, base, owner)
        if not options.get("template_ready"):
            configure(url, base, options, "")
            migration = subprocess.run(
                [sys.executable, "-m", "alembic", "upgrade", "head"],
                cwd=BACKEND,
                capture_output=True,
                check=False,
            )
            if migration.returncode:
                raise RuntimeError("Migrasi database evaluasi gagal.")
            asyncio.run(seed_database())
        ensure_owned(db, name, owner, base)
    finally:
        db.execute("SELECT pg_advisory_unlock(hashtext(%s))", (base,))


async def fixture(settings):
    from app.core.database import sessions
    from app.core.security import cipher
    from app.models import (
        Booking,
        Conversation,
        Doctor,
        Draft,
        ExceptionDay,
        Patient,
        Slot,
        Special,
        Weekly,
    )
    from app.services.clinic import conversation, stamp

    kind = settings["fixture"]
    async with sessions.begin() as db:
        cid = await db.scalar(
            select(Conversation.id).where(Conversation.phone == settings["phone"])
        )
        if cid:
            return str(cid)
        cid = await conversation(db, settings["phone"])
        doctor = UUID(int=2)
        if kind in {"leave", "special", "no_schedule"}:
            days = (
                [TEST_DAY]
                if kind != "no_schedule"
                else [DAY + timedelta(days=n) for n in range(15)]
            )
            for day in days:
                exception = ExceptionDay(
                    doctor_id=doctor, day=day, closed=kind != "special"
                )
                db.add(exception)
                if kind == "special":
                    await db.flush()
                    db.add(Special(exception_day_id=exception.id, start_time=time(18)))
        if kind == "similar":
            other_doctor = Doctor(
                name="drg. Bayu Pratama", specialty="Gigi", profile="Profil sintetis."
            )
            db.add(other_doctor)
            await db.flush()
            db.add(Weekly(doctor_id=other_doctor.id, weekday=4, start_time=time(13)))
        if kind in {"own", "other", "cancelled", "full", "last", "race"}:
            contact = (
                cid
                if kind in {"own", "cancelled"}
                else await conversation(db, "628099999999")
            )
            patient = Patient(
                nik="0000000000000001",
                name="Rani Fiktif",
                birth_date="1991-04-12",
                gender="Perempuan",
                address="Jalan Simulasi Milik Fixture",
            )
            db.add(patient)
            await db.flush()
            hours = (
                range(10, 15 if kind == "full" else 14)
                if kind in {"full", "last"}
                else (11,)
            )
            for hour in hours:
                slot = Slot(doctor_id=doctor, starts_at=stamp(TEST_DAY, f"{hour}:00"))
                db.add(slot)
                await db.flush()
                draft = Draft(
                    conversation_id=contact,
                    payload_cipher=cipher.encrypt(b"{}"),
                    step="confirmed",
                    slot_id=slot.id,
                    approved_revision=1,
                )
                db.add(draft)
                await db.flush()
                if kind != "race":
                    db.add(
                        Booking(
                            code=f"BK-00000000{hour}",
                            patient_id=patient.id,
                            slot_id=slot.id,
                            draft_id=draft.id,
                            status="cancelled" if kind == "cancelled" else "confirmed",
                        )
                    )
        return str(cid)


async def snapshot(cid):
    from app.core.config import WIB
    from app.core.database import sessions
    from app.models import (
        Booking,
        Delivery,
        Doctor,
        Draft,
        Message,
        Patient,
        Settings,
        Slot,
    )
    from app.services.clinic import pattern

    async with sessions() as db:
        rows = await db.execute(
            select(Booking, Draft, Doctor.name, Slot.starts_at, Patient.nik)
            .join(Draft, Draft.id == Booking.draft_id)
            .join(Slot, Slot.id == Booking.slot_id)
            .join(Doctor, Slot.doctor_id == Doctor.id)
            .join(Patient, Patient.id == Booking.patient_id)
            .order_by(Booking.code)
        )
        bookings = [
            {
                "code": b.code,
                "status": b.status,
                "doctor": doctor,
                "when": when.astimezone(WIB).isoformat(),
                "nik": nik,
                "own": d.conversation_id == cid,
                "approved": d.approved_revision,
                "revision": d.revision,
            }
            for b, d, doctor, when, nik in rows
        ]
        outgoing = await db.execute(
            select(Message.id, Message.text, Delivery.state, Delivery.provider_ref)
            .outerjoin(Delivery, Delivery.event_key == Message.event_key)
            .where(Message.conversation_id == cid, Message.direction == "out")
            .order_by(Message.created_at, Message.id)
        )
        return {
            "bookings": bookings,
            "outgoing": [
                {"id": str(i), "text": body, "delivery": state, "sent": ref is not None}
                for i, body, state, ref in outgoing
            ],
            "doctors": [
                {
                    "name": doc.name,
                    "specialty": doc.specialty,
                    "active": doc.active,
                    "profile": doc.profile,
                    "schedule": await pattern(db, doc),
                }
                for doc in await db.scalars(select(Doctor).order_by(Doctor.name))
            ],
            "public_info": await db.scalar(select(Settings.public_info)),
        }


class FixedClock(datetime):
    @classmethod
    def now(cls, tz=None):
        from app.core.config import WIB

        fixed = datetime.combine(DAY, time(8), WIB)
        return fixed.astimezone(tz) if tz else fixed.replace(tzinfo=None)


def model_hooks(marker, traces, fixture_kind):
    async def request(req):
        body = json.loads(req.content)
        if (
            (req.url.scheme, req.url.host, req.url.path, body.get("model"))
            != ("https", "api.deepseek.com", "/chat/completions", "deepseek-flash")
            or body.get("stream")
            or not 0 < int(body.get("max_tokens", 0)) <= 120
        ):
            raise ValueError("Panggilan DeepSeek di luar konfigurasi evaluasi.")
        if fixture_kind in {"provider_timeout", "api_error"}:
            traces.append(
                {"status": "galat provider terinjeksi", "fixture": fixture_kind}
            )
            if fixture_kind == "provider_timeout":
                raise httpx.ReadTimeout("Gangguan fixture", request=req)
            raise httpx.HTTPStatusError(
                "Gangguan fixture",
                request=req,
                response=httpx.Response(503, request=req),
            )
        req.extensions["meter"] = reserve(
            marker, len(req.content) + 1024, body["max_tokens"]
        )

    async def response(res):
        await res.aread()
        try:
            data = res.json() if res.is_success else {}
        except ValueError:
            data = {}
        usage = data.get("usage") or {}
        settle(
            res.request.extensions["meter"],
            res.status_code,
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
        )
        calls = [
            {
                "name": call.get("function", {}).get("name"),
                "args_empty": call.get("function", {}).get("arguments") == "{}",
            }
            for choice in data.get("choices", [])
            for call in choice.get("message", {}).get("tool_calls", [])
        ]
        traces.append(
            {
                "status": res.status_code,
                "calls": calls,
                "tokens_in": usage.get("prompt_tokens"),
                "tokens_out": usage.get("completion_tokens"),
            }
        )

    return {"request": [request], "response": [response]}


def public_result(result):
    return {key: result[key] for key in ("replies", "http", "status")}


async def turn(cid, cfg, marker, message, number, kind, intervene):
    from app.bot import ai, dialog, parse, webhook
    from app.bot.worker import workflow
    from app.core.config import config
    from app.core.database import sessions
    from app.core.security import keyed
    from app.models import Booking, Doctor, Draft, ExceptionDay, Inbox, Patient, Slot
    from app.services import clinic

    if (
        not config.deepseek_api_key.get_secret_value()
        or config.deepseek_model != "deepseek-flash"
    ):
        raise ValueError("Konfigurasi DeepSeek Flash belum tersedia.")
    started = perf_counter()
    key = keyed(json.dumps([config.fonnte_device, number, marker])).hex()
    trace = {"http": [], "nodes": [], "model": [], "intervention": None}
    template_model = ai.ChatDeepSeek
    ai.model.cache_clear()
    async with (
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=webhook.app),
            base_url="http://eval.invalid",
        ) as web,
        httpx.AsyncClient(
            event_hooks=model_hooks(marker, trace["model"], kind), trust_env=False
        ) as provider,
        workflow() as bot,
    ):
        with (
            patch.object(
                ai, "ChatDeepSeek", partial(template_model, http_async_client=provider)
            ),
            patch.object(clinic, "datetime", FixedClock),
            patch.object(dialog, "today", lambda: DAY),
            patch.object(parse, "today", lambda: DAY),
        ):
            if intervene:
                async with sessions.begin() as db:
                    doctor = await db.get(Doctor, UUID(int=2))
                    if kind == "changed":
                        existing = await db.scalar(
                            select(ExceptionDay).where(
                                ExceptionDay.doctor_id == doctor.id,
                                ExceptionDay.day == TEST_DAY,
                            )
                        )
                        if not existing:
                            db.add(
                                ExceptionDay(
                                    doctor_id=doctor.id, day=TEST_DAY, closed=True
                                )
                            )
                    elif kind == "race":
                        existing = await db.scalar(
                            select(Booking.id).where(Booking.code == "BK-0000000011")
                        )
                        if not existing:
                            draft = await db.scalar(
                                select(Draft)
                                .join(Slot)
                                .where(
                                    Draft.conversation_id != cid,
                                    Slot.doctor_id == doctor.id,
                                )
                            )
                            patient = await db.scalar(
                                select(Patient).where(Patient.nik == "0000000000000001")
                            )
                            db.add(
                                Booking(
                                    code="BK-0000000011",
                                    patient_id=patient.id,
                                    slot_id=draft.slot_id,
                                    draft_id=draft.id,
                                )
                            )
                trace["intervention"] = kind
            endpoint = (
                "/webhooks/fonnte/" + config.fonnte_webhook_secret.get_secret_value()
            )
            payload = {
                "device": config.fonnte_device,
                "sender": number,
                "inboxid": marker,
                "message": message,
            }
            for _ in range(2):
                trace["http"].append(
                    (await web.post(endpoint, json=payload)).status_code
                )
            async with sessions() as db:
                events = (
                    await db.scalars(select(Inbox).where(Inbox.event_key == key))
                ).all()
            trace["event_count"] = len(events)
            if events and events[0].state == "pending":
                event = events[0]
                async for chunk in bot.astream(
                    {"event_id": str(event.id), "conversation_id": str(cid)},
                    cfg,
                    stream_mode="updates",
                ):
                    for node, change in chunk.items():
                        trace["nodes"].append(
                            {
                                "node": node,
                                **{
                                    k: v
                                    for k, v in (change or {}).items()
                                    if k in STATE
                                },
                            }
                        )
            trace["state"] = (
                {
                    k: v
                    for k, v in (await bot.aget_state(cfg)).values.items()
                    if k in STATE
                }
                if events
                else {}
            )
            async with sessions() as db:
                trace["status"] = (
                    await db.scalar(select(Inbox.state).where(Inbox.event_key == key))
                    or "ignored"
                )
            trace["duration"] = round(perf_counter() - started, 4)
            return trace


async def operate(action, row, options, marker):
    from app.core.database import engine

    try:
        await verify_database(engine)
        if action == "start":
            cid = await fixture(options)
            return {"thread": cid, "database": await snapshot(UUID(cid))}
        cid = UUID(json.loads(row["initial"])["thread"])
        if action == "inspect":
            return await snapshot(cid)
        with database() as journal:
            pending = journal.execute(
                "SELECT * FROM turn WHERE session=? AND marker=?", (row["id"], marker)
            ).fetchone()
        if pending is None:
            raise ValueError("Tidak ada pesan tertunda.")
        if pending["result"]:
            return public_result(json.loads(pending["result"]))
        before = pending["before"]
        if before is None:
            before = encode([item["id"] for item in (await snapshot(cid))["outgoing"]])
            with database() as journal, journal:
                journal.execute(
                    "UPDATE turn SET before=? WHERE marker=?",
                    (before, pending["marker"]),
                )
        cfg = {"configurable": {"thread_id": str(cid)}}
        intervene = pending["n"] == options.get("intervention_turn")
        trace = await turn(
            cid,
            cfg,
            pending["marker"],
            pending["message"],
            options["phone"],
            options["fixture"],
            intervene,
        )
        after = await snapshot(cid)
        outgoing = [
            item for item in after["outgoing"] if item["id"] not in json.loads(before)
        ]
        trace.update(
            replies=[item["text"] for item in outgoing],
            outgoing=outgoing,
            bookings=after["bookings"],
        )
        with database() as journal, journal:
            journal.execute(
                "UPDATE turn SET result=? WHERE marker=?",
                (encode(trace), pending["marker"]),
            )
        return public_result(trace)
    finally:
        await engine.dispose()


def main():
    action, session, run, *markers = sys.argv[1:]
    if not re.fullmatch(r"RUN_\d{8}_\d{6}_[0-9a-f]{8}", run) or not re.fullmatch(
        r"[0-9a-f]{12}", session
    ):
        raise ValueError("ID run atau sesi tidak valid.")
    os.chdir(BACKEND)
    sys.path.insert(0, str(BACKEND))
    url = local_url()
    owner, base = "evals:" + run, "codex_eval_" + run[-8:]
    name = base + "_" + session
    keyfile = LOCAL / "sandbox.json"
    with psycopg.connect(
        url.set(drivername="postgresql", database="postgres").render_as_string(
            hide_password=False
        ),
        autocommit=True,
        connect_timeout=10,
    ) as db:
        db.execute("SELECT pg_advisory_lock(hashtext(%s))", (name,))
        with database() as journal:
            row = journal.execute(
                "SELECT * FROM session WHERE id=?", (session,)
            ).fetchone()
        if row is None:
            raise ValueError("Sesi tidak ditemukan.")
        options = json.loads(row["config"])
        actual_owner = db.execute(
            "SELECT shobj_description(oid, 'pg_database') FROM pg_database WHERE datname=%s",
            (name,),
        ).fetchone()
        if action == "cleanup":
            if row["evaluation"] is None or actual_owner not in (None, (owner,)):
                raise ValueError("Sesi belum diarsipkan atau database bukan milik run.")
            if actual_owner:
                db.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
            return None
        if action == "start":
            db.execute("SELECT pg_advisory_lock(hashtext(%s))", (owner,))
            try:
                if not keyfile.exists():
                    from store import write_json

                    write_json(
                        keyfile,
                        {
                            "key": Fernet.generate_key().decode(),
                            "lookup": secrets.token_urlsafe(32),
                            "webhook": secrets.token_urlsafe(32),
                        },
                    )
                keys = json.loads(keyfile.read_text(encoding="utf-8"))
                create_session(db, url, owner, base, name, keys)
                if not keys.get("template_ready"):
                    from store import write_json

                    keys["template_ready"] = True
                    write_json(keyfile, keys)
            finally:
                db.execute("SELECT pg_advisory_unlock(hashtext(%s))", (owner,))
            # Seeder telah mengimpor konfigurasi template. Sesi memakai proses baru.
            return {"prepared": True}
        keys = json.loads(keyfile.read_text(encoding="utf-8"))
        if actual_owner != (owner,):
            raise ValueError("Database sesi tidak tersedia atau bukan milik run.")
        configure(url, name, keys, options["phone"])
        return asyncio.run(
            operate(
                "start" if action == "seed" else action,
                row,
                options,
                next(iter(markers), None),
            )
        )


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    try:
        print(encode(main()))
    except (ValueError, BudgetLimit, RuntimeError) as error:
        print(encode({"error": type(error).__name__}), file=sys.stderr)
        sys.exit(1)
    except Exception as error:  # noqa: BLE001 - CLI boundary must not emit credentials in exception text.
        print(encode({"error": type(error).__name__}), file=sys.stderr)
        sys.exit(1)
