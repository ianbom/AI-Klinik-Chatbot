from datetime import datetime, timedelta
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import func, select, text, update


@pytest.mark.asyncio
async def test_whatsapp(monkeypatch):
    from app.bot import ai
    from app.bot.fonnte import send_one
    from app.bot.webhook import app
    from app.bot.worker import workflow
    from app.core.config import WIB, config
    from app.core.database import engine, sessions
    from app.core.security import cipher
    from app.models import Booking, Delivery, Inbox, Message, Patient, Settings
    from app.seed import seed

    async with engine.begin() as conn:
        if (
            await conn.scalar(text("select current_database()"))
            != "ai-klinik-chatbot-test"
        ):
            raise RuntimeError("test database required")
        await conn.execute(
            text("truncate doctor, patient, conversation, admin, settings cascade")
        )
    await seed()
    monkeypatch.setattr(
        config, "chatbot_allowed_numbers", "6280000000001,6280000000002"
    )
    monkeypatch.setattr(config, "chatbot_test_mode", True)
    monkeypatch.setattr(ai, "classify", AsyncMock(return_value=""))
    monkeypatch.setattr(ai, "social", AsyncMock(return_value=""))
    first, other = config.chatbot_allowed_numbers.split(",")
    secret = config.fonnte_webhook_secret.get_secret_value()
    async with sessions.begin() as db:
        await db.execute(update(Settings).values(chatbot_enabled=True))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:

        async def post(body, sender=first, **kw):
            payload = {
                "device": config.fonnte_device,
                "sender": sender,
                "message": body,
                "inboxid": str(uuid4()),
                **kw,
            }
            r = await client.post("/webhooks/fonnte/" + secret, json=payload)
            assert r.status_code == 200

        async def turn(body, sender=first, **kw):
            key = str(uuid4())
            await post(body, sender, inboxid=key, **kw)
            await post(body, sender, inboxid=key, **kw)
            async with sessions() as db:
                pending = (
                    await db.scalars(select(Inbox).where(Inbox.state == "pending"))
                ).one()
                cid = str(pending.conversation_id)
            await bot.ainvoke(
                {"event_id": str(pending.id), "conversation_id": cid},
                {"configurable": {"thread_id": cid}},
            )
            async with sessions() as db:
                d = await db.scalar(select(Delivery).order_by(Delivery.ready_at.desc()))
                assert d.conversation_id == pending.conversation_id
                return cipher.decrypt(d.payload_cipher).decode()

        await post("abaikan", "6280000000000")
        await post("abaikan", member=other)
        assert (await client.post("/webhooks/fonnte/bad", json={})).status_code == 404
        day = datetime.now(WIB).date() + timedelta(days=2)
        while day.weekday() > 4:
            day += timedelta(days=1)
        nik = "0000000000000199"
        form = f"NIK: {nik}\nNama: Pasien Rahasia\nTanggal lahir: 12 Mei 1998\nJenis kelamin: P\nAlamat: Gang Uji"
        async with workflow() as bot:
            assert "Klinik" in await turn("Halo")
            assert "Kak" in await turn("Halo halo")
            assert "Kak" in await turn("Halo boss")
            assert "Sama-sama" in await turn("Makasih boss")
            assert "Bayu" in await turn("daftar dokter")
            assert "10:00" in await turn(f"jadwal dokter gigi {day}")
            assert "Bayu" in await turn("dokternya siapa?")
            assert "NIK" in await turn("saya ambil jam 10")
            assert "NIK" in await turn("123")
            assert "Nama lengkap" in await turn(nik)
        async with workflow() as bot:
            caption = "Berkas saya 📄\n  Baris kedua  "
            assert "tidak dapat membuka" in await turn(caption, filename="uji.pdf")
            assert "tidak dapat membuka" in await turn(
                "", type="image", url="https://example.invalid/a.jpg"
            )
            assert "Nama lengkap" in await turn("Halo min")
            assert "Nama lengkap" in await turn("jam buka klinik?")
            assert "Nama lengkap" in await turn("jadwal dokter gigi?")
            await turn("Pasien Rahasia")
            await turn("12 Mei 1998")
            await turn("p")
            summary = await turn("Gang Uji")
            assert "Konfirmasi booking" in summary and nik in summary
            assert "Gang Uji" in summary and "Pasien Rahasia" in summary
            assert "BK-" not in await turn("ya?")
            result = await turn("ya")
            assert "BK-" in result, result
            async with sessions() as db:
                b = await db.scalar(select(Booking))
                code = b.code
            assert "Terkonfirmasi" in await turn(code)
            assert "tidak ditemukan" in await turn(code, other)
            assert "dokter" in await turn("obat batuk apa?")
            assert "NIK" in await turn(f"booking dokter gigi {day} jam 11")
            assert "verifikasi" in await turn(
                form.replace("Rahasia", "Koreksi").replace("Gang Uji", "Jalan Baru")
            )
            assert "Kak" in await turn("Woe minn")
            assert "Kak" in await turn("Makasih bestie")
            assert "tidak cocok" in await turn("BK-INVALID")
            assert "Data lama" in await turn(code)
            assert "Konfirmasi booking" in await turn("2")
            assert "BK-" in await turn("konfirmasi")
            assert "NIK" in await turn(f"booking dokter gigi {day} jam 12")
            complete = await turn(
                "NIK : 0000000000000188\nNama : Pasien Uji\nTanggal Lahir : 1 Nov 2000\nJenis Kelamin : Lelaki\nAlamat : Jalan Uji"
            )
            assert (
                "Konfirmasi booking" in complete
                and "1 November 2000" in complete
                and "Laki-laki" in complete
            )
            assert "NIK" in await turn(f"booking dokter gigi {day} jam 12", other)
            assert "Konfirmasi booking" in await turn(
                form.replace(nik, "0000000000000177"), other
            )
            assert "BK-" in await turn("ya, benar")
            assert "Pilih nomor" in await turn("ya", other)
            assert "Booking yang telah dikonfirmasi tidak berubah" in await turn(
                "batal", other
            )
            assert "14 hari" in await turn(
                f"jadwal dokter gigi {datetime.now(WIB).date() + timedelta(days=15)}"
            )
            assert "NIK" in await turn(f"booking dokter gigi {day} jam 13")
            assert "dibatalkan" in await turn("batal")
            async with sessions() as db:
                p = await db.scalar(select(Patient).where(Patient.nik == nik))
                assert p.name == "Pasien Koreksi" and p.address == "Gang Uji"
                assert await db.scalar(select(func.count(Booking.id))) == 3
                content = " ".join((await db.scalars(select(Message.text))).all())
                assert (
                    content.count("[Dokumen]\n" + caption) == 1 and "[Foto]" in content
                )
                assert summary in content
                assert all(
                    s in content
                    and s
                    not in str(ai.classify.call_args_list)
                    + str(ai.social.call_args_list)
                    for s in [nik, "Rahasia", "Koreksi", "Gang Uji"]
                )
                assert not await db.scalar(
                    text(
                        "SELECT count(*) FROM langgraph.checkpoints WHERE checkpoint::text like '%Rahasia%'"
                    )
                )

            # Reproduce the fifteen incoming turns with synthetic identity data.
            assert "Kak" in await turn("Halo", other)
            assert "Daftar Dokter" in await turn(
                "Ada dokter apa saja dan spesialisasinya apa?", other
            )
            assert "Jadwal" in await turn("3", other)
            assert "WIB" in await turn("yang kedua", other)
            assert "Data Pasien" in await turn("pilih nomor 1", other)
            sample = "NIK : 0000000000000166\nNama : Pasien Contoh\nTanggal Lahir : 1 Nov 2000\nJenis Kelamin : Lelaki\nAlamat : Jalan Uji"
            assert "Konfirmasi booking" in await turn(sample, other)
            assert "Konfirmasi booking" in await turn(
                sample.replace("Nov", "November"), other
            )
            for reply in ("Lelaki", "lelaki", "JK: L"):
                assert "BK-" not in await turn(reply, other)
            result = await turn("1", other)
            new_code = next(word.strip("*") for word in result.split() if "BK-" in word)
            assert "kode booking" in await turn("saya mau cek booking", other)
            assert "Terkonfirmasi" in await turn(new_code, other)
            assert "Sama-sama" in await turn("Makasih", other)
            assert "Halo, Kak" in await turn("Halo boss", other)
            async with sessions() as db:
                assert await db.scalar(select(func.count(Booking.id))) == 4

        # Replay all 43 incoming turns with synthetic identities and current working dates.
        replay = "6280000000003"
        monkeypatch.setattr(
            config,
            "chatbot_allowed_numbers",
            config.chatbot_allowed_numbers + "," + replay,
        )
        async with workflow() as bot:

            async def say(msg):
                return await turn(msg, replay)

            assert "Kak" in await say("Halo")
            overview = await say("Diklinik ada dokter apa saja dan jadwalnya apa aja")
            assert (
                "Jadwal terdekat" in overview
                and "Bayu" in overview
                and "WIB" in overview
            )
            # Use a different doctor so the last dental slots remain available after 14:00 WIB.
            await say("1")
            await say("2")
            assert "Data Pasien" in await say("1")
            data = sample.replace("0166", "0144")
            assert "Konfirmasi booking" in await say(data)
            await say(data.replace("Nov", "November"))
            for msg in ["Lelaki", "Lelaki", "JK: L"]:
                assert "BK-" not in await say(msg)
            confirmed = await say("1")
            key = next(w.strip("*") for w in confirmed.split() if "BK-" in w)
            await say("Saya mau cek booking dong")
            assert "Terkonfirmasi" in await say(key)
            assert "Sama-sama" in await say("Oke makasih bestie")
            await say("Halo boss")
            await say("Posisi boz")
            await say("Halo halo")
            await say("cek jadwal dokter dong bisa ga kak")
            await say("dokter bayu kak")
            outside = datetime.now(WIB).date() + timedelta(days=18)
            await say(f"{outside} bisa ga kak?")
            await say(f"saya maunya tanggal {outside.day}")
            await say(f"yaudah deh {day} aja")
            await say("jam 13.30 bisa ga ya kak?")
            await say("kalau jam 9 pagi gimana?")
            assert "NIK" in await say("Yaudah deh pilih jam 2 siang aja")
            assert "NIK" in await say(data.replace("0144", "01445"))
            assert "Konfirmasi booking" in await say("0000000000000145")
            assert "BK-" in await say("1")
            await say("Halooo")
            assert "Daftar Dokter" in await say("Dokternya siapa aja")
            assert "Jadwal terdekat" in await say("Saya mau jadwalnya")
            assert "dokter tertentu" in await say("Kok ga paham")
            await say("Jadwalnya dokter apa aja")
            await say("saya mau pesan sama dokter Bayu")
            await say(f"tanggal {outside.day} ada?")
            await say(f"{day} gabisa?")
            assert "Tidak apa-apa" in await say("Yahh gajadi dulu deh kak")
            # Move the test clock window past the per-minute webhook limit.
            async with sessions.begin() as db:
                await db.execute(
                    update(Inbox).values(
                        created_at=Inbox.created_at - timedelta(minutes=2)
                    )
                )
            assert "Kak" in await say("Woe minn")
            replies = [
                await say(msg)
                for msg in (
                    "dokter andini apa ada disini",
                    "Mau sama dokter andini kak",
                    "dokter andini",
                    "duh kok ga ada ya dokter andini",
                    "Dokter ali saja",
                )
            ]
            assert len(set(replies)) == 5
            assert not any(
                "Daftar Dokter" in msg or "tanggal berapa" in msg for msg in replies
            )
            assert "Alya" in replies[-1]
            assert "Bayu" in await say("dokter Bayuu")
            assert "Jadwal" in await say("iya")
            await say(str(day))
            assert "Data Pasien" in await say("jam 13")
            mixed = "NIK : 0000000000000149\nPasien Uji\n01 Des 2001\nPria\nKota Uji"
            assert "Konfirmasi booking" in await say(mixed)
            changed = await say("NIK : 0000000000000150")
            assert (
                "Konfirmasi booking" in changed
                and "Pasien Uji" in changed
                and "0000000000000150" in changed
            )
            await say("2")
            assert "NIK" in await say(mixed.replace("0149", "01499"))
            corrected = await say("NIK : 0000000000000149")
            assert (
                "Konfirmasi booking" in corrected
                and "Pasien Uji" in corrected
                and "Kota Uji" in corrected
            )
            await say("2")
            await say("0000000000000149")
            await say("nanti dulu")
            assert "dijeda" in await say("ya")
            assert "Nama lengkap" in await say("lanjut yang tadi")
            await say("Yah gajadi")
            assert "THT" in await say("spesialis THT ada?")
            assert "jantung" in await say("dokter jantung")
            assert "Kak" in await say("Woe minn")
            assert all(
                len(call.args[2].split(", ")) <= 6 for call in ai.social.call_args_list
            )
            outgoing = str(ai.classify.call_args_list) + str(ai.social.call_args_list)
            assert not any(
                token in outgoing
                for token in (
                    replay,
                    first,
                    other,
                    key,
                    nik,
                    "Pasien Contoh",
                    "Jalan Uji",
                    "0000000000000149",
                )
            )
            async with sessions() as db:
                assert await db.scalar(select(func.count(Booking.id))) == 6

        def ack(req):
            assert first in req.content.decode()
            return httpx.Response(200, json={"status": True, "id": ["f-1"]})

        async with httpx.AsyncClient(transport=httpx.MockTransport(ack)) as mock:
            assert await send_one(mock)
        for status in ["sent", "delivered", "sent"]:
            res = await client.post(
                "/webhooks/fonnte/status/" + secret,
                json={"device": config.fonnte_device, "id": "f-1", "status": status},
            )
            assert res.status_code == 200
        async with sessions() as db:
            assert (
                await db.scalar(
                    select(Delivery.state).where(Delivery.provider_ref == "f-1")
                )
                == "delivered"
            )

        def timeout(req):
            raise httpx.ReadTimeout("response lost", request=req)

        async with httpx.AsyncClient(transport=httpx.MockTransport(timeout)) as mock:
            assert await send_one(mock)
        async with sessions() as db:
            assert (
                await db.scalar(
                    select(func.count(Delivery.id)).where(Delivery.state == "unknown")
                )
                == 1
            )
    await engine.dispose()


def test_flexible_inputs():
    from app.bot.graph import local
    from app.bot.parse import choice_number, extract

    mixed = "NIK : 0000000000000111\r\nPasien Uji\r\n01 Des 2001\r\nPria\r\nKota Uji"
    expected = {
        "nik": "0000000000000111",
        "name": "Pasien Uji",
        "birth_date": "2001-12-01",
        "gender": "Laki-laki",
        "address": "Kota Uji",
    }
    assert extract(mixed, "nik") == expected
    assert extract(mixed.split("\n", 1)[1], "name") == {
        k: v for k, v in expected.items() if k != "nik"
    }
    assert extract(mixed.replace("NIK : ", "").replace("Pria", "JK: Pria")) == expected
    assert extract(
        mixed.replace("01 Des", "Tanggal lahir: 01 Des") + "\nBlok A"
    ) == dict(expected, address="Kota Uji\nBlok A")
    assert extract("NIK: 0000000000000111\nPasien Uji") == {
        "nik": expected["nik"],
        "name": expected["name"],
    }
    assert extract("Nama: Pasien Uji\nNIK: 0000000000000111") == {
        "nik": expected["nik"],
        "name": expected["name"],
    }
    assert extract("0000000000000111", "address") == {"nik": expected["nik"]}
    for month in ("Nov", "Nov.", "NOVEMBER", "nov"):
        assert extract(f"TTL: 1 {month} 2000") == {"birth_date": "2000-11-01"}
    for day in ("01/11/2000", "01-11-2000"):
        assert extract("Tgl   lahir : " + day) == {"birth_date": "2000-11-01"}
    for day in ("31 Feb 2000", "01/13/2000", "30 Feb 2004", "1 Nov 2099", "1 Nov"):
        assert not extract("Tanggal lahir: " + day)
    for gender in ("Lelaki", "Laki", "laki-laki", "PRIA", "cowok", "L"):
        assert extract("Gender: " + gender) == {"gender": "Laki-laki"}
    for gender in ("Perempuan", "Wanita", "cewek", "P"):
        assert extract(gender, "gender") == {"gender": "Perempuan"}
    for option in ("yang kedua", "pilih nomor 2", "nomor 2 ya kak", "ke-2"):
        assert choice_number(option) == "2"
    assert local("Halo boss", "identity") == "greet"
    assert local("Terima kasih, Kak!", "identity") == "thanks"
    assert local("jam buka klinik?", "identity") == "clinic"
    assert local("ya?", "review") != "confirm"
    assert local("dokter pertama", "review") != "confirm"


@pytest.mark.asyncio
async def test_social_fallback(monkeypatch):
    from langchain_core.messages import AIMessage
    from pydantic import SecretStr

    from app.bot import ai

    monkeypatch.setattr(ai.config, "deepseek_api_key", SecretStr("synthetic"))
    client = AsyncMock()
    monkeypatch.setattr(ai, "model", lambda: client)
    client.bind = lambda **kwargs: client
    client.ainvoke.side_effect = [
        TimeoutError(),
        AIMessage(content="Booking berhasil, Kak!"),
        AIMessage(content="Halo, Kak! 👋"),
    ]
    for expected in ("", "", "Halo, Kak! 👋"):
        assert await ai.social("greet", "start", "thanks", "halo") == expected


@pytest.mark.asyncio
async def test_schedule_conversation(monkeypatch):
    from datetime import date
    from types import SimpleNamespace

    from app.bot import dialog, parse
    from app.bot.graph import local, public_intent
    from app.core.security import cipher

    def today():
        return date(2026, 12, 29)

    async def available(db, doc, day):
        if day.weekday() >= 5 or not today() <= day <= today() + timedelta(days=14):
            return []
        return [f"{h}:00" for h in range(10, 15)]

    monkeypatch.setattr(parse, "today", today)
    monkeypatch.setattr(dialog, "today", today)
    monkeypatch.setattr(dialog, "available", available)
    monkeypatch.setattr(
        dialog, "pattern", AsyncMock(return_value=([[], *[["10:00"]] * 5, []], {}))
    )
    replies = []
    monkeypatch.setattr(dialog, "notify", lambda db, b, c, text: replies.append(text))
    doctor = SimpleNamespace(id=uuid4(), name="drg. Bayu Putra", specialty="Gigi")
    draft = SimpleNamespace(
        conversation_id=uuid4(),
        payload_cipher=cipher.encrypt(b"{}"),
        step="start",
        revision=1,
    )

    async def turn(message):
        bot = dialog.Dialog(None, draft, [doctor], None)
        intent = local(message, draft.step) or await public_intent(
            message, [doctor], draft.step
        )
        await bot.handle(message, intent)
        return replies[-1]

    for greeting in ["Halo halo", "Halo, halo Kak!", "HALO HALO 👋", "Hai hai boss"]:
        assert local(greeting, "hour") == "greet"
    assert not local("Halo halo mau jadwal dokter", "start")
    first = await turn("drg. Bayu 16 januari bisa ga kak?")
    assert (
        "16 Januari" in first and "12 Januari" in first and "tidak dijadwalkan" in first
    )
    followup = await turn("saya maunya tanggal 16")
    assert "2 Januari 2027" in followup and followup != first
    listed = await turn("yaudah deh tanggal 12 aja")
    assert "Selasa, 12 Januari 2027" in listed and listed.count("WIB") == 5
    near = await turn("jam 13.30 bisa ga ya kak?")
    assert all(t in near for t in ("13:30", "13:00", "14:00"))
    assert "12:00" not in near and "Jadwal" not in near
    early = await turn("kalau jam 9 pagi gimana?")
    assert "09:00" in early and "10:00" in early and "11:00" not in early
    assert "Data Pasien" in await turn("boleh kak")
    await turn("kembali")
    await turn("jam 13.30")
    assert "Data Pasien" in await turn("yang kedua")
    assert dialog.Dialog(None, draft, [doctor], None).state["hour"] == "14:00"
    await turn("kembali")
    closed = await turn("tanggal 10 Januari")
    assert (
        "10 Januari" in closed and "tidak ada jam" in closed and "11 Januari" in closed
    )


@pytest.mark.asyncio
async def test_intent_matrix(monkeypatch):
    from types import SimpleNamespace

    from app.bot import ai
    from app.bot.graph import interpret
    from app.bot.parse import match_doctors, similar_doctors
    from app.seed import DOCTORS

    docs = [SimpleNamespace(name=d[0], specialty=d[1]) for d in DOCTORS] + [
        SimpleNamespace(name="dr. Ian Ale S.Tr.Kom", specialty="IT")
    ]
    monkeypatch.setattr(ai, "classify", AsyncMock(return_value=""))
    cases = [
        ("date", "greet", "Woe minn|Hai min|Halo halo|permisi kak"),
        ("identity", "chat", "lagi sibuk ga|wkwkwk|hehe|apa kabar"),
        ("verify", "thanks", "Oke makasih bestie|makasih boss|terima kasih|thanks"),
        ("date", "frustrated", "kok ga paham|kurang paham|maksudnya gimana|bingung"),
        ("identity", "frustrated", "kok lama|ribet banget|ga ngerti|kok gak nyambung"),
        ("identity", "disappointed", "yah kok ga ada|duh|sayang sekali|kecewa"),
        (
            "review",
            "cancel",
            "Yahh gajadi dulu deh kak|ga jadi deh|batal aja|tidak jadi",
        ),
        (
            "identity",
            "pause",
            "nanti dulu|saya pikir-pikir dulu|lanjut nanti|sebentar dulu",
        ),
        ("date", "resume", "lanjut yang tadi|lanjutkan|jadi deh|lanjut lagi"),
        ("start", "location", "Posisi boz|alamat klinik|lokasinya di mana?|lokasi"),
        (
            "date",
            "doctors",
            "Dokternya siapa aja|dokter apa saja|daftar dokter|ada dokter apa",
        ),
        (
            "date",
            "unknown",
            "dokter andini apa ada disini|Mau sama dokter andini kak|dokter andini|duh kok ga ada ya dokter andini",
        ),
        ("doctor", "unknown", "Dr. Citraa|Bayuu|dokter Cittra|dr. Alyaa"),
        ("date", "unknown", "dokter ali saja|dr ali|mau dr. Ali|dokter ali ada?"),
        ("start", "schedule", "dokter kulit|dokter umum|dokter gigi|spesialis anak"),
        (
            "date",
            "profile",
            "profil dr Bayu|tentang dokter Bayu|lulusan mana|pengalaman dokter Bayu",
        ),
        (
            "date",
            "compare",
            "Bayu sama Citra bedanya apa|bandingkan Bayu dan Citra|beda Bayu dan Citra|perbedaan Bayu sama Citra",
        ),
        (
            "start",
            "overview",
            "jadwal dokter|besok siapa yang praktik|Saya mau jadwalnya|jadwalnya kapan",
        ),
        (
            "date",
            "schedule",
            "dokter Bayu kapan kosong|jadwal Bayu|Bayu besok|praktik dokter Bayu",
        ),
        ("hour", "schedule", "yang pagi|setelah makan siang|yang sore|paling awal"),
        (
            "hour",
            "alternatives",
            "selain itu ada lagi|alternatif|opsi lain|tanggal lain",
        ),
        (
            "date",
            "switch",
            "ganti dokter|pindah ke dokter Citra|ubah dokter|gak jadi yang ini, ganti ke dokter Bayu",
        ),
        ("date", "reference", "yang tadi|tadi itu|dokter tadi|yang itu aja"),
        (
            "start",
            "overview",
            "jadwalnya dokter apa aja|dokternya siapa aja dan jadwalnya?|daftar dokter besok|semua dokter yang praktik",
        ),
        (
            "identity",
            "family",
            "daftarin ibu saya|buat ayah|untuk anak saya|atas nama istri",
        ),
        ("identity", "identity", "Nama: Pasien Uji|JK: Lelaki|1 Nov 2000|Jalan Uji"),
        (
            "review",
            "edit",
            "salah tanggal lahir|perbaiki nama|ubah alamat|koreksi data",
        ),
        ("review", "confirm", "iya|ya benar|sudah benar|1"),
        (
            "start",
            "lookup",
            "pesanan saya sudah masuk belum|cek booking|cek kode order|BK-TEST000001",
        ),
        (
            "review",
            "change",
            "batalkan booking|booking kemarin bisa dibatalkan?|reschedule booking|ubah jadwal pesanan",
        ),
        ("identity", "medical", "obat batuk apa|saya demam|sakit kepala|minta resep"),
        (
            "start",
            "cost",
            "berapa biaya|tarif dokter|bpjs bisa ga|berapa harganya bayar",
        ),
        ("identity", "fallback", "hmm|...|?|🤔"),
        ("correct", "bye", "dadah|sampai jumpa|bye|selamat tinggal"),
        ("hour", "keep", "jangan batal|tidak mau batal|ga mau batal|jangan dibatalkan"),
    ]
    errors = []
    for step, expected, messages in cases:
        for msg in messages.split("|"):
            actual = await interpret(msg, docs, step, {}, [])
            if expected != actual:
                errors.append((msg, expected, actual))
    for msg in ("spesialis THT", "dokter jantung", "poli mata", "dokter saraf"):
        assert await interpret(msg, docs, "date", {}, []) == "no_specialty"
    assert not errors, errors
    assert not match_doctors("yang itu aja", docs)
    assert [d.name for d in match_doctors("dokter kulit", docs)] == [DOCTORS[4][0]]
    assert not similar_doctors("andini", docs)
    assert len(similar_doctors("ali", docs)) == 2
    assert [d.name for d in similar_doctors("citraa", docs)] == [DOCTORS[2][0]]
