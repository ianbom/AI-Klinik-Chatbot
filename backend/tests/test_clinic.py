import asyncio
import os
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

import httpx
from dotenv import dotenv_values
from sqlalchemy import text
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


async def test_clinic():
    from app.core.config import WIB, config
    from app.core.database import engine
    from app.main import app
    from app.seed import seed

    async with engine.begin() as conn:
        if (
            await conn.scalar(text("select current_database()"))
            != "ai-klinik-chatbot-test"
        ):
            raise RuntimeError("Wrong database")
        await conn.execute(
            text("truncate doctor, patient, conversation, admin, settings cascade")
        )
    await seed()
    await seed()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url=config.app_origin,
        headers={"origin": config.app_origin},
    ) as client:

        async def req(method, path, status=200, **kw):
            r = await client.request(method, "/api/" + path, **kw)
            assert r.status_code == status, (path, r.status_code, r.text[:180])
            if status != 204:
                return r.json()

        await req("GET", "overview", 401)
        await req(
            "POST",
            "session",
            401,
            json={"login": config.admin_login, "password": "invalid"},
        )
        auth = await req(
            "POST",
            "session",
            json={
                "login": config.admin_login,
                "password": config.admin_password.get_secret_value(),
            },
        )
        await req("POST", "doctors", 403, json={})
        client.headers["x-csrf-token"] = auth["csrf"]
        assert (await req("GET", "overview"))["total"] == 0
        assert (await req("GET", "doctors"))["total"] == 5
        doc = (await req("GET", "doctors"))["items"][0]
        sample = {"name": "dr. Uji", "profile": "Dokter contoh", "specialty": "Umum"}
        extra = await req("POST", "doctors", 201, json=sample)
        await req(
            "PATCH",
            "doctors/" + extra["id"],
            json={**sample, "active": False, "version": 1},
        )
        assert (await req("GET", "doctors?q=Uji"))["items"][0]["active"] is False
        path = "doctors/" + doc["id"]
        day = datetime.now(WIB).date() + timedelta(days=1)
        if day.isoweekday() == 7:
            day += timedelta(days=1)
        slots = await req("GET", path + "/availability?day=" + str(day))
        assert not await req(
            "GET", path + "/availability?day=" + str(day + timedelta(days=15))
        )
        p = {
            "nik": "0000000000000001",
            "name": "Pasien Uji",
            "gender": "Perempuan",
            "birth_date": "2001-01-01",
            "address": "Alamat contoh",
        }
        await req("POST", "patients", 422, json={**p, "nik": "bad"})
        patient = await req("POST", "patients", 201, json=p)
        await req("POST", "patients", 409, json=p)
        pp = "patients/" + patient["id"]
        await req("PATCH", pp, json={**p, "version": 1})
        await req("PATCH", pp, 409, json={**p, "version": 1})
        assert (await req("GET", "patients"))["items"][0]["nik"] == "0001"
        choice = {"doctor": doc["id"], "day": str(day), "hour": slots[0]}
        data = {**choice, "patient": patient["id"], "phone": "080000000000"}
        results = await asyncio.gather(
            *(
                client.post("/api/bookings", json={**data, "request_id": str(uuid4())})
                for _ in range(2)
            )
        )
        assert sorted(r.status_code for r in results) == [201, 409]
        booking = next(r.json() for r in results if r.status_code == 201)
        replay = next(r.request.content for r in results if r.status_code == 201)
        assert (
            await req(
                "POST",
                "bookings",
                201,
                content=replay,
                headers={"content-type": "application/json"},
            )
            == booking
        )
        await req("PATCH", path, 409, json={**sample, "active": False, "version": 1})
        url = "bookings/" + booking["id"]
        assert (await req("GET", url))["hour"] == slots[0]
        assert (await req("GET", "overview"))["total"] == 1
        assert (await req("GET", pp))["history"][0]["code"] == booking["code"]
        await req("PATCH", url, 409, json={**choice, "hour": "23:00"})
        assert (await req("GET", url))["hour"] == slots[0]
        change = {"day": str(day), "slots": [], "version": 1}
        await req(
            "PUT", path + "/schedule", 422, json={**change, "slots": ["08:00", "08:30"]}
        )
        preview = await req("PUT", path + "/schedule", json=change)
        assert len(preview["affected"]) == 1
        assert not (await req("GET", url))["affected"]
        await req("PUT", path + "/schedule", 409, json={**change, "preview": False})
        await req(
            "PUT",
            path + "/schedule",
            json={**change, "preview": False, "affected": [booking["id"]]},
        )
        assert (await req("GET", url))["affected"]
        assert not await req("GET", path + "/availability?day=" + str(day))
        await req("PATCH", url, json={**choice, "day": str(day + timedelta(days=7))})
        await req("PATCH", url, json={"status": "cancelled"})
        await req("PATCH", url, 409, json={"status": "completed"})
        chats = await req("GET", "conversations")
        messages = await req(
            "GET", "conversations/" + chats["items"][0]["id"] + "/messages"
        )
        assert len(messages["items"]) == 4 and all(
            m["delivery"] == "Belum dikirim" for m in messages["items"]
        )
        assert booking["code"] in (await client.get("/api/bookings/export")).text
        await req("DELETE", "session", 204)
        await req("GET", "session", 401)
        await req(
            "POST",
            "session",
            json={
                "login": config.admin_login,
                "password": config.admin_password.get_secret_value(),
            },
        )
        async with engine.begin() as conn:
            await conn.execute(
                text("update session set expires_at=now() - interval '1 minute'")
            )
        await req("GET", "session", 401)
    await engine.dispose()


if __name__ == "__main__":
    import uvicorn

    from app.core.database import engine
    from app.main import app

    @app.get("/test-database")
    async def test_database_name():
        async with engine.connect() as conn:
            return await conn.scalar(text("select current_database()"))

    uvicorn.run(app, host="127.0.0.1", port=8012, access_log=False)
