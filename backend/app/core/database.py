from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from .config import config

engine = create_async_engine(
    config.database_url.get_secret_value(),
    hide_parameters=True,
    pool_pre_ping=True,
    connect_args={"server_settings": {"timezone": "Asia/Jakarta"}},
)
sessions = async_sessionmaker(engine, expire_on_commit=False)


async def connection() -> AsyncIterator[AsyncSession]:
    async with sessions.begin() as db:
        yield db


DB = Annotated[AsyncSession, Depends(connection, scope="function")]
