import asyncio
import os
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy.engine import make_url

if os.getenv("DATABASE_URL"):
    raise RuntimeError(
        "Unset DATABASE_URL before tests. Tests use the dedicated local database."
    )
local = make_url(dotenv_values(Path(__file__).parents[1] / ".env")["DATABASE_URL"])
if local.host != "localhost" or local.database != "ai-klinik-chatbot":
    raise RuntimeError("Local tests only")
os.environ["DATABASE_URL"] = local.set(
    database="ai-klinik-chatbot-test"
).render_as_string(hide_password=False)


def pytest_asyncio_loop_factories(config):
    return {"selector": asyncio.SelectorEventLoop}
