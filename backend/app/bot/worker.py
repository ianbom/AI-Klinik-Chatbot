import asyncio
import logging
import os
import sys
from contextlib import asynccontextmanager

import httpx
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from sqlalchemy import select, text, update

from ..core.config import config
from ..core.database import engine, sessions
from ..models import Conversation, Delivery, Inbox, Settings
from .fonnte import heartbeat, send_one
from .graph import graph

log = logging.getLogger("clinic.worker")


@asynccontextmanager
async def workflow():
    async with engine.begin() as db:
        await db.execute(text("CREATE SCHEMA IF NOT EXISTS langgraph"))
    url = (
        engine.url.set(drivername="postgresql")
        .update_query_dict({"options": "-csearch_path=langgraph"})
        .render_as_string(hide_password=False)
    )
    async with AsyncPostgresSaver.from_conn_string(url) as saver:
        await saver.setup()
        yield graph(saver)


async def consume(bot):
    async with sessions() as db:
        if not await db.scalar(select(Settings.chatbot_enabled)):
            return False
        event = await db.scalar(
            select(Inbox)
            .where(Inbox.state == "pending")
            .order_by(Inbox.created_at, Inbox.id)
            .limit(1)
        )
        if not event:
            return False
        contact = await db.get(Conversation, event.conversation_id)
        allowed = config.permitted(contact.phone)
    if not allowed:
        async with sessions.begin() as db:
            await db.execute(
                update(Inbox).where(Inbox.id == event.id).values(state="held")
            )
        return True
    cid = str(event.conversation_id)
    try:
        await bot.ainvoke(
            {"event_id": str(event.id), "conversation_id": cid},
            {"configurable": {"thread_id": cid}},
        )
    except Exception as exc:  # noqa: BLE001 - isolate failures per durable event
        log.warning("Event %s: %s", event.id, type(exc).__name__)
        async with sessions.begin() as db:
            row = await db.get(Inbox, event.id, with_for_update=True)
            if row.state == "pending":
                row.attempts += 1
                if row.attempts >= 3:
                    row.state = "failed"
        await asyncio.sleep(1)
    return True


async def run():
    if (
        not config.fonnte_token.get_secret_value()
        or not config.deepseek_api_key.get_secret_value()
    ):
        raise RuntimeError("Kredensial belum lengkap")
    async with (
        engine.connect() as lock,
        workflow() as bot,
        httpx.AsyncClient(timeout=12) as client,
    ):
        if not await lock.scalar(text("SELECT pg_try_advisory_lock(73003301)")):
            raise RuntimeError("Worker sudah berjalan")
        await lock.commit()
        async with sessions.begin() as db:
            await db.execute(
                update(Delivery)
                .where(Delivery.state == "processing")
                .values(state="unknown", failure="interrupted")
            )

        async def outbound():
            while True:
                if not await send_one(client):
                    await asyncio.sleep(0.6)

        async def inbound():
            while True:
                if not await consume(bot):
                    await asyncio.sleep(0.5)

        async def monitor():
            while True:
                await lock.execute(text("select 1"))
                await lock.commit()
                await heartbeat(client)
                await asyncio.sleep(45)

        await asyncio.gather(inbound(), outbound(), monitor())


if __name__ == "__main__":
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(run())
