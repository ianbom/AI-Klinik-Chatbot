import json
import re
from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..core.config import config
from ..core.security import cipher
from ..models import Booking, Doctor, Draft, Patient
from ..schemas import Choice, PatientInput
from ..services.clinic import (
    available,
    create_confirmed,
    effective,
    notify,
    pattern,
    required,
    reserve,
    view,
    visits,
)
from .parse import (
    CODE,
    FIELDS,
    calendar,
    choice_number,
    clock,
    day_label,
    extract,
    filtered_hours,
    interval,
    invalid_schedule,
    match_doctors,
    missing_specialty,
    preference,
    requested_name,
    similar_doctors,
    today,
)

HELP = "Kakak mau cek jadwal dokter, buat janji, atau cek kode booking?"
FORM = (
    "Baik, Kak. Boleh bantu lengkapi data pasien berikut?\n\n*Data Pasien*\n"
    + "\n".join(f"{label}:" for label in FIELDS.values())
    + "\n\nBoleh dikirim sekaligus atau satu per satu ya, Kak 😊"
)
HINTS = {
    "nik": "Masukkan 16 digit tanpa spasi.",
    "name": "Tulis nama lengkap sesuai identitas.",
    "birth_date": "Contohnya 1 Nov 2000 atau 01/11/2000.",
    "gender": "Boleh tulis lelaki, perempuan, L, atau P.",
    "address": "Tulis jalan dan kota tempat tinggal pasien.",
}
EMERGENCY = "Segera hubungi layanan darurat medis 119 atau minta bantuan orang terdekat untuk menuju IGD terdekat. Jangan menunggu balasan chat atau jadwal klinik."
STATUS = {
    "confirmed": "Terkonfirmasi",
    "completed": "Selesai",
    "cancelled": "Dibatalkan",
    "no_show": "Tidak hadir",
}
YES = {
    "ya",
    "iya",
    "setuju",
    "konfirmasi",
    "ya konfirmasi",
    "ya, konfirmasi",
    "benar",
    "ya benar",
    "sudah benar",
    "sudah sesuai",
    "ya, sudah benar",
    "konfirmasi booking",
    "ya, benar",
    "1",
    "ok",
    "oke",
}
ACTIVE = Draft.step.not_in(("confirmed", "cancelled"))


async def current(db, cid):
    return await db.scalar(select(Draft).where(Draft.conversation_id == cid, ACTIVE))


async def owner(db, cid, code, patient=None):
    query = visits().where(Draft.conversation_id == cid, Booking.code == code.upper())
    if patient:
        query = query.where(Booking.patient_id == patient.id)
    return (await db.execute(query)).first()


def listing(values):
    return "\n".join(f"{i}. {v}" for i, v in enumerate(values, 1))


def pick(values, s):
    return (
        values[int(s) - 1]
        if s.isdecimal() and len(s) < 4 and 1 <= int(s) <= len(values)
        else None
    )


def diff(patient, fields):
    return [
        k
        for k in ("name", "birth_date", "gender")
        if getattr(patient, k).strip().casefold() != fields[k].strip().casefold()
    ]


class Dialog:
    def __init__(self, db, draft, doctors, settings):
        self.db = db
        self.draft = draft
        self.cid = draft.conversation_id
        self.doctors = doctors
        self.settings = settings
        self.state = json.loads(cipher.decrypt(draft.payload_cipher))
        self.fields = self.state.setdefault("fields", {})
        self.recent = []
        self.previous = []
        self.intent = ""

    @property
    def admin(self):
        if config.clinic_admin_contact:
            return f"Hubungi admin klinik di *{config.clinic_admin_contact}*."
        return "Silakan hubungi petugas di meja pendaftaran klinik."

    def information(self, s, intent):
        fields = {
            "location": ("alamat", r"\b(?:jalan|jl|lokasi|alamat|maps)\b"),
            "cost": ("tarif", r"\b(?:biaya|tarif|harga|rp)\b"),
            "bpjs": ("BPJS", r"\bbpjs\b"),
            "insurance": ("asuransi", r"\basuransi\b"),
            "hours": ("jam buka", r"\b(?:jam|buka|operasional|senin|minggu|tutup)\b"),
        }
        if intent == "cost":
            intent = (
                "bpjs" if "bpjs" in s else "insurance" if "asuransi" in s else intent
            )
        label, pattern_text = fields[intent]
        parts = re.split(r"[\n;]+|(?<=[.!?])\s+(?=[A-Za-z])", self.settings.public_info)
        info = [part.strip() for part in parts if re.search(pattern_text, part, re.IGNORECASE)]
        if not info:
            return self.reply(f"Informasi {label} belum tersedia, Kak. {self.admin}")
        answer = " ".join(info)
        if (
            intent == "hours"
            and not re.search(r"\d", answer)
            and re.search(r"jam|pukul", s)
        ):
            answer += " Jam pastinya belum tercantum. " + self.admin
        self.aside(answer)

    def fresh(self, *options):
        return next((v for v in options if v not in self.recent), options[-1])

    def reply(self, text, step=None):
        if self.state.get("conflict") and self.intent in {"confirm", "confirm_details"}:
            text = (
                "Booking belum tercatat, Kak. Slot tadi sudah tidak tersedia. Data pasien masih tersimpan di draf.\n\n"
                + text
            )
        if text in self.recent and step not in {
            "identity",
            "review",
            "verify",
            "correct",
            "confirmed",
        }:
            if self.intent in {
                "schedule",
                "doctors",
                "profile",
                "availability",
                "overview",
                "compare",
            }:
                self.state["repeat_text"] = text
                text = self.fresh(
                    "Pilihannya masih sama, Kak. Ada hari atau dokter lain yang ingin dicek?",
                    "Ketik *ulangi* kalau ingin melihat rincian tadi lagi, Kak.",
                    "Bagian mana yang ingin Kakak cek lebih lanjut?",
                )
            elif self.intent in {
                "fallback",
                "frustrated",
                "unknown",
                "location",
                "cost",
                "no_specialty",
            }:
                text = self.fresh(
                    "Supaya lebih jelas, boleh ceritakan bagian yang ingin dipastikan, Kak?",
                    "Admin klinik bisa membantu mengecek lebih lanjut, Kak.",
                )
            elif self.intent in {"chat", "greet", "thanks", "bye", "disappointed"}:
                text = self.fresh(
                    "Baik, Kak 😊",
                    "Siap, Kak.",
                    "Iya, Kak, saya di sini.",
                    "Senang bisa membantu, Kak.",
                )
        if step:
            self.draft.step = step
        self.draft.payload_cipher = cipher.encrypt(json.dumps(self.state).encode())
        notify(self.db, None, self.cid, text)

    def resume(self):
        if self.state.get("paused"):
            return ""
        step = self.draft.step
        if step == "identity":
            label = next(
                (label for key, label in FIELDS.items() if key not in self.fields), None
            )
            return f"Boleh lanjut kirim *{label}* pasien, Kak?" if label else ""
        return {
            "doctor": "Kakak pilih dokter yang mana? Boleh balas nama atau nomor.",
            "date": "Mau praktik tanggal berapa, Kak? Boleh pilih nomor di atas.",
            "hour": "Kakak mau ambil jam berapa?",
            "verify": "Untuk melanjutkan, kirim kode booking lama pasien dari nomor ini ya, Kak.",
            "correct": "Untuk data tadi, pilih 1 untuk data lama atau 2 untuk data baru.",
            "review": "Datanya sudah benar, Kak? Balas *1* untuk konfirmasi atau *2* untuk memperbaiki.",
            "blocked": self.admin,
        }.get(step, "")

    def aside(self, text):
        self.reply("\n\n".join(filter(None, [text, self.resume()])))

    def social(self, intent, opening):
        st = self.state
        if intent == "greet":
            if self.draft.step == "identity" and not st.get("paused"):
                return self.aside(opening)
            return self.reply(
                self.fresh(
                    f"{opening}\n\n{self.settings.greeting}"
                    if self.draft.step == "start"
                    else opening,
                    "Hai lagi, Kak! 👋",
                    "Iya, Kak, saya di sini.",
                )
            )
        if intent in {"thanks", "bye", "chat", "disappointed"}:
            return self.reply(
                self.fresh(
                    opening,
                    {
                        "thanks": "Dengan senang hati, Kak 😊",
                        "bye": "Semoga harinya menyenangkan, Kak.",
                        "chat": "Iya, Kak, silakan 😊",
                        "disappointed": "Saya mengerti, Kak.",
                    }[intent],
                )
            )
        if st.get("paused"):
            return self.reply(opening)
        if (
            intent == "frustrated"
            and not st.get("unknown")
            and st.get("topic") in {"doctors", "overview"}
        ):
            return self.reply(
                f"{opening}\n\nKakak ingin melihat jadwal semua dokter atau dokter tertentu?"
            )
        if st.get("unknown") and not st.get("suggestions"):
            return self.reply(
                f"{opening} Boleh sebutkan spesialisasi dokter yang dicari?"
            )
        if st.get("suggestions"):
            return self.reply(
                "Boleh sebutkan nama lengkapnya, Kak? Saya belum yakin dokter yang dimaksud."
            )
        prompt = self.resume()
        if st.get("failures", 0) >= 3:
            return self.reply(
                self.fresh(
                    "Saya belum bisa memastikan maksudnya, Kak. Admin klinik bisa membantu lebih lanjut.",
                    "Kalau ada detail lain, saya siap mendengarkan, Kak.",
                )
            )
        if st.get("failures") == 2:
            return self.reply(
                prompt or "Tadi Kakak sedang mencari informasi tentang apa?"
            )
        self.reply("\n\n".join(filter(None, [opening, prompt])))

    def unknown(self, s):
        st = self.state
        name = requested_name(s, "doctor")
        options = similar_doctors(name, self.doctors)
        same = st.get("unknown") == name
        st["unknown"] = name
        st.pop("suggestions", None)
        if options:
            st["suggestions"] = [str(d.id) for d in options]
            labels = " atau ".join(f"*{d.name}* ({d.specialty})" for d in options)
            return self.reply(
                f"Maksud Kakak {labels}?"
                if not same
                else f"Boleh pastikan ejaannya, Kak? Yang namanya mirip di sini {labels}."
            )
        label = name.capitalize()
        if re.search(r"duh|yah|kok|kecewa", s):
            return self.reply(
                f"Maaf ya, Kak. Saya belum menemukan {label} di daftar dokter klinik. Saya juga belum punya informasi alasannya."
            )
        return self.reply(
            self.fresh(
                f"Saya belum menemukan dokter bernama *{label}* di klinik ini, Kak. Beliau spesialis apa?",
                f"Kalau khusus dr. {label}, belum ada jadwal yang bisa saya tawarkan. Boleh cek ejaan atau nama lengkapnya?",
                f"Dokter {label} belum tercantum, Kak. Kalau ingin memastikan lebih lanjut, silakan hubungi admin klinik.",
                "Saya bisa bantu cari dokter lain kalau Kakak mau.",
            )
        )

    async def clarify(self, s):
        st = self.state
        options = st.get("suggestions", [])
        if s in {"bukan", "tidak", "bukan keduanya", "ga", "bukan itu"}:
            st.pop("suggestions", None)
            return self.reply(
                "Baik, Kak. Boleh sebutkan nama lengkap atau spesialisasinya?"
            )
        selected = pick(options, choice_number(s) or s)
        if not selected and len(options) == 1 and s in YES:
            selected = options[0]
        if not selected:
            return self.reply(
                "Yang pertama atau kedua, Kak? Boleh juga sebut namanya."
                if len(options) > 1
                else "Itu satu-satunya nama yang mirip, Kak. Apakah sudah sesuai?"
            )
        st.pop("suggestions", None)
        st.pop("unknown", None)
        doc = next((d for d in self.doctors if str(d.id) == selected), None)
        if not doc:
            return self.reply("Dokter itu sudah tidak aktif, Kak. Mau cek dokter lain?")
        if st.get("paused") or self.draft.step in {
            "identity",
            "review",
            "verify",
            "correct",
        }:
            return await self.availability(doc.name)
        self.choose(doc)
        st.pop("day", None)
        st.pop("hour", None)
        return await self.dates(doc)

    async def overview(self, s, docs=None):
        docs = self.doctors if docs is None else docs
        if not docs:
            return self.reply("Belum ada dokter aktif, Kak.")
        st = self.state
        day = calendar(s)
        period = preference(s)
        if day and not today() <= day <= today() + timedelta(days=14):
            return self.reply(await self.date_limit(day, None))
        days = [day] if day else [today() + timedelta(days=i) for i in range(15)]
        lines = []
        for doc in docs:
            first = "Belum ada slot yang sesuai"
            for d in days:
                hours = filtered_hours(d, await available(self.db, doc, d), period)
                if hours:
                    first = f"{day_label(d, weekday=False)}, {hours[0]} WIB"
                    break
            lines.append(f"*{doc.name}* · {doc.specialty}\n    {first}")
        st["topic"] = "overview"
        if not st.get("paused") and self.draft.step in {
            "start",
            "doctor",
            "date",
            "hour",
        }:
            st["choices"] = [str(d.id) for d in docs]
            st.pop("doctor", None)
            st.pop("day", None)
            st.pop("hour", None)
            step = "doctor"
        else:
            step = None
        body = "*Jadwal terdekat*\n\n" + listing(lines)
        self.reply(body, step)

    async def continue_draft(self):
        st = self.state
        st.pop("paused", None)
        step = self.draft.step
        doc = self.doctor()
        if step == "blocked":
            return self.reply(self.admin)
        if step == "start":
            return self.reply(
                "Belum ada pemesanan yang tertunda, Kak. Mau cek jadwal siapa?"
            )
        if not doc:
            return self.list_doctors(self.doctors)
        if step == "date" or not st.get("day"):
            return await self.dates(doc)
        day = date.fromisoformat(st["day"])
        if step == "hour":
            return await self.schedule("")
        if st.get("hour") not in await available(self.db, doc, day):
            st.pop("hour", None)
            self.invalidate()
            return await self.schedule("")
        if step == "review":
            return await self.identity("")
        self.reply(
            f"Kita lanjut untuk {doc.name}, {day_label(day)} pukul {st['hour']} WIB.\n\n{self.resume()}"
        )

    async def date_limit(self, day, doc):
        last = today() + timedelta(days=14)
        label = day_label(day, weekday=False)
        if day < today():
            return f"{label} sudah lewat, Kak."
        if day > last:
            if doc and not effective(day, *await pattern(self.db, doc)):
                if self.state.get("asked_day") == str(day):
                    return f"Kalau harus tanggal {day.day}, jadwal dokter lain baru bisa dicek mulai *{day_label(day - timedelta(days=14), weekday=False)}*."
                return f"Untuk *{day_label(day)}*, {doc.name} tidak dijadwalkan praktik, Kak. Booking juga baru dibuka sampai {day_label(last, weekday=False)} (14 hari ke depan)."
            if self.state.get("asked_day") == str(day):
                opens = day_label(day - timedelta(days=14), weekday=False)
                return (
                    f"Kalau tetap ingin *{label}*, Kakak bisa cek lagi mulai *{opens}*."
                )
            return f"Tanggal *{label}* belum bisa dipesan, Kak. Batas booking hari ini *{day_label(last, weekday=False)}* (14 hari ke depan)."
        return ""

    @staticmethod
    def hour_options(hour, slots):
        earlier = [t for t in slots if t < hour]
        later = [t for t in slots if t > hour]
        options = earlier[-1:] + later[:1]
        if not earlier:
            text = f"Kalau jam {hour} belum ada, Kak. Paling pagi yang masih kosong jam *{options[0]} WIB*."
        elif not later:
            text = f"Jam {hour} tidak tersedia, Kak. Yang paling dekat jam *{options[0]} WIB*."
        else:
            text = f"Jam {hour} tidak tersedia, Kak. Yang paling dekat pukul *{options[0]}* atau *{options[1]} WIB*."
        return text, options

    async def check_slot(self, s):
        st = self.state
        query = st.get("inquiry", {})
        reference = self.intent == "slot_reference"
        matches = match_doctors(s, self.doctors) if not reference else []
        if len(matches) > 1:
            return self.reply("Dokter mana yang ingin Kakak cek?")
        current = self.doctor()
        prior = next(
            (d for d in self.doctors if str(d.id) == query.get("doctor")), None
        )
        doc = (
            matches[0] if matches else (current if st.get("hour") else prior) or current
        )
        if not doc:
            return self.reply("Boleh sebutkan dokter atau poli yang ingin Kakak cek?")
        day = calendar(s) if not reference else None
        previous = st if st.get("hour") else query
        if not day:
            value = previous.get("day") or st.get("day")
            if not value:
                return self.reply(f"Untuk {doc.name}, mau cek tanggal berapa, Kak?")
            day = date.fromisoformat(value)
        if limit := await self.date_limit(day, doc):
            return self.reply(limit)
        hour = (previous.get("hour") or st.get("hour")) if reference else clock(s)
        label = f"{doc.name} · {day_label(day)}"
        hours = await available(self.db, doc, day)
        if not hour:
            return self.reply(
                label
                + "\n"
                + (
                    ", ".join(hours) + " WIB"
                    if hours
                    else "Tidak ada slot yang tersedia."
                )
            )
        if (
            not st.get("hour")
            and self.draft.step in {"start", "doctor", "date", "hour"}
            and not st.get("paused")
        ):
            st["inquiry"] = {"doctor": str(doc.id), "day": str(day), "hour": hour}
        if hour in hours:
            if reference:
                return self.reply(
                    f"{label}, pukul *{hour} WIB*. Slot ini belum dipesan."
                )
            return self.reply(
                f"Masih tersedia, Kak. {label}, pukul *{hour} WIB*. Kalau cocok, balas *pilih jam {hour}*."
            )
        if not hours:
            return self.reply(f"{label} tidak memiliki slot kosong. Mau cek hari lain?")
        answer, options = self.hour_options(hour, hours)
        if self.draft.step == "hour" and doc == current and str(day) == st.get("day"):
            st["slots"] = options
            st["asked_hour"] = hour
            answer += (
                " Mau pilih yang itu?"
                if len(options) == 1
                else " Pilih yang mana, Kak?"
            )
        return self.reply(f"{label}\n{answer}")

    async def availability(self, s):
        docs = match_doctors(s, self.doctors) or (
            [self.doctor()] if self.doctor() else []
        )
        if len(docs) != 1:
            return self.aside("Boleh sebutkan nama dokternya, Kak?")
        doc = docs[0]
        day = calendar(s)
        hour = clock(s)
        if not day and hour and self.state.get("day"):
            day = date.fromisoformat(self.state["day"])
        if day:
            if invalid_schedule(s):
                return self.reply(invalid_schedule(s))
            if limit := await self.date_limit(day, doc):
                self.state["asked_day"] = str(day)
                return self.aside(limit)
            hours = filtered_hours(
                day, await available(self.db, doc, day), preference(s)
            )
            if hour and hours:
                if hour in hours:
                    return self.aside(
                        f"Jam {hour} WIB masih tersedia pada {day_label(day)}, Kak. Ketik *ganti jadwal* untuk mengubah pilihan."
                    )
                text, _ = self.hour_options(hour, hours)
                return self.aside(text)
            detail = (
                day_label(day)
                + "\n"
                + ("\n".join(map(interval, hours)) or "Belum ada jam yang tersedia.")
            )
        else:
            days = await self.open_days(doc)
            detail = (
                "\n".join(day_label(date.fromisoformat(d)) for d in days)
                or "Belum ada jadwal dalam dua minggu ke depan."
            )
        self.aside(f"*Jadwal {doc.name}*\n{detail}")

    def invalidate(self):
        self.draft.revision += 1
        self.draft.approved_revision = None
        self.state.pop("review", None)

    def doctor(self):
        return next(
            (d for d in self.doctors if str(d.id) == self.state.get("doctor")), None
        )

    def choose(self, d):
        self.state["topic"] = "schedule"
        self.state.pop("unknown", None)
        self.state.pop("suggestions", None)
        self.state["doctor"] = str(d.id)
        self.state.pop("choices", None)
        self.invalidate()

    def list_doctors(self, docs):
        self.state["topic"] = "doctors"
        self.state["choices"] = [str(d.id) for d in docs]
        self.reply(
            "🩺 *Daftar Dokter*\n\n"
            + listing([f"*{d.name}*\n    {d.specialty}" for d in docs])
            + "\n\nKakak ingin cek jadwal dokter yang mana? Boleh balas nama atau nomor.",
            "doctor",
        )

    async def open_days(self, doc):
        days = []
        for n in range(15):
            day = today() + timedelta(days=n)
            if await available(self.db, doc, day):
                days.append(day.isoformat())
        return days

    async def dates(self, doc):
        days = await self.open_days(doc)
        self.state["dates"] = days
        if not days:
            return self.reply(
                f"Belum ada slot {doc.name} hingga 14 hari ke depan. Pilih dokter lain.",
                "doctor",
            )
        self.reply(
            f"📅 *Jadwal {doc.name}*\n\n"
            + listing([day_label(date.fromisoformat(d)) for d in days])
            + "\n\nMau pilih tanggal berapa, Kak? Boleh balas nomor atau tanggal.",
            "date",
        )

    async def other_dates(self, doc, day, reason):
        st = self.state
        for key in ("day", "hour", "slots", "asked_hour"):
            st.pop(key, None)
        repeated = st.get("asked_day") == str(day)
        st["asked_day"] = str(day)
        st["dates"] = []
        if not doc:
            return self.reply(reason + " Mau coba tanggal lain, Kak?", "date")
        days = [date.fromisoformat(d) for d in await self.open_days(doc)]
        if not days:
            return self.reply(
                reason
                + f"\n\nBelum ada jadwal lain untuk {doc.name}. Mau cek dokter lain?",
                "doctor",
            )
        nearest = sorted(days, key=lambda d: abs(d - day))[:2]
        st["dates"] = [str(d) for d in nearest]
        if repeated:
            return self.reply(reason + " Mau pilih tanggal lain dulu, Kak?", "date")
        labels = " atau ".join(f"*{day_label(d, weekday=False)}*" for d in nearest)
        return self.reply(
            f"{reason}\n\n{doc.name} masih ada jadwal {labels}. Mau pilih yang mana?",
            "date",
        )

    async def schedule(self, s):
        if not self.doctors:
            return self.reply("Belum ada dokter aktif. " + self.admin)
        st = self.state
        step = self.draft.step
        if error := invalid_schedule(s):
            return self.reply(error)
        chosen = pick(st.get("choices", []), s) if step == "doctor" else None
        matches = match_doctors(s, self.doctors)
        when = calendar(s)
        query = st.pop("inquiry", {})
        if query and (self.intent == "select_slot" or when and not matches):
            if not matches:
                matches = [d for d in self.doctors if str(d.id) == query["doctor"]]
                if not matches:
                    return self.reply(
                        "Dokter tadi sudah tidak aktif. Pilih dokter lain, Kak."
                    )
            when = when or date.fromisoformat(query["day"])
        if (
            step == "date"
            and not when
            and s in YES
            and s != "1"
            and st.get("asked_day")
            and len(st.get("dates", [])) == 1
        ):
            when = date.fromisoformat(st["dates"][0])
        if step == "date" and not when:
            selected = pick(st.get("dates", []), s)
            if selected:
                when = date.fromisoformat(selected)
        hour = clock(s)
        if step == "hour" and "tanggal lain" in s and self.doctor():
            st.pop("day", None)
            st.pop("hour", None)
            st.pop("asked_hour", None)
            self.invalidate()
            return await self.dates(self.doctor())
        if step == "hour" and not hour and not when and not matches:
            if s in YES and st.get("asked_hour") and len(st.get("slots", [])) == 1:
                hour = st["slots"][0]
            else:
                hour = pick(st.get("slots", []), s)
            if not hour and s.isdecimal() and len(s) <= 2:
                hour = clock("jam " + s)
        if chosen:
            matches = [d for d in self.doctors if str(d.id) == chosen]
        if matches:
            st.pop("asked_hour", None)
            st.pop("hour", None)
            if len(matches) == 1:
                self.choose(matches[0])
            else:
                st.pop("doctor", None)
        if when:
            if limit := await self.date_limit(when, self.doctor()):
                self.invalidate()
                return await self.other_dates(self.doctor(), when, limit)
            st.pop("asked_hour", None)
            st["day"] = str(when)
            st.pop("hour", None)
        if hour:
            st["hour"] = hour
        self.invalidate()
        doc = self.doctor()
        if not doc:
            docs = matches or self.doctors
            if when:
                docs = [d for d in docs if await available(self.db, d, when)]
                if not docs:
                    return self.reply(
                        "Tidak ada dokter tersedia pada tanggal tersebut. Pilih tanggal lain.",
                        "date",
                    )
            return self.list_doctors(docs)
        if "day" not in st or date.fromisoformat(st["day"]) < today():
            st.pop("day", None)
            return await self.dates(doc)
        day = date.fromisoformat(st["day"])
        slots = await available(self.db, doc, day)
        st["slots"] = slots
        if not slots:
            week, exceptions = await pattern(self.db, doc)
            times = effective(day, week, exceptions)
            if not times:
                reason = (
                    f"{doc.name} libur pada {day_label(day)}, Kak."
                    if str(day) in exceptions
                    else f"Pada {day_label(day)}, {doc.name} tidak praktik dan tidak ada jam yang tersedia, Kak."
                )
            else:
                reason = f"Jam praktik {doc.name} pada {day_label(day)} sudah penuh atau lewat, Kak."
            if st.get("asked_day") == str(day):
                reason = f"Untuk tanggal {day.day} masih belum ada pilihan jam, Kak."
            return await self.other_dates(doc, day, reason)
        st.pop("asked_day", None)
        if st.get("hour") not in slots:
            requested = st.pop("hour", None)
            if requested:
                if requested == st.get("asked_hour"):
                    st.pop("asked_hour", None)
                    st["slots"] = []
                    return self.reply(
                        f"Untuk {day_label(day, weekday=False)}, jam {requested} memang tidak tersedia. Mau coba tanggal berapa lagi, Kak?",
                        "hour",
                    )
                st["asked_hour"] = requested
                text, st["slots"] = self.hour_options(requested, slots)
                if len(st["slots"]) == 2:
                    question = " Kakak pilih yang mana?"
                elif requested < slots[0]:
                    question = " Jam segitu cocok?"
                else:
                    question = " Mau dimajukan ke jam itu?"
                return self.reply(text + question, "hour")
            st.pop("asked_hour", None)
            return self.reply(
                f"📅 *Jadwal {doc.name}*\n{day_label(day)}\n\n"
                + listing([interval(t) for t in slots])
                + "\n\nPilih nomor atau sebutkan jam yang Kakak mau, ya.",
                "hour",
            )
        st.pop("asked_hour", None)
        st.pop("conflict", None)
        return await self.identity("")

    async def identity(self, raw):
        st = self.state
        values = {}
        if raw:
            expected = next((k for k in FIELDS if k not in self.fields), None)
            values = extract(raw, expected)
            self.invalidate()
            if values:
                st.pop("retry_field", None)
                st.pop("corrections", None)
                st.pop("verified", None)
                st.pop("resolved", None)
                if (
                    "nik" in values
                    and self.fields.get("nik") not in (None, values["nik"])
                    and ("name" in values or "birth_date" in values)
                ):
                    self.fields.clear()
                self.fields.update(values)
        missing = [k for k in FIELDS if k not in self.fields]
        if missing:
            if not raw and not self.fields:
                return self.reply(FORM, "identity")
            key = missing[0]
            if raw and not values:
                if st.get("retry_field") == key:
                    prompt = f"Coba ketik bagian ini saja ya, Kak:\n*{FIELDS[key]}:* …\n\n{HINTS[key]} Bagian lain yang sudah benar tetap tersimpan."
                else:
                    prompt = f"Maaf, Kak, *{FIELDS[key]}* belum terbaca. {HINTS[key]}"
                st["retry_field"] = key
            else:
                prompt = f"Terima kasih, Kak. Boleh kirim *{FIELDS[key]}* pasien?\n{HINTS[key]}"
            return self.reply(prompt, "identity")
        patient = await self.patient()
        st["patient_version"] = patient.version if patient else None
        if (
            patient
            and diff(patient, self.fields)
            and st.get("resolved") != patient.version
        ):
            if st.get("verified") != patient.version:
                return self.reply(
                    "NIK ini pernah digunakan dengan data berbeda, Kak. Untuk verifikasi, kirim *kode booking lama* pasien dari nomor ini. Kalau tidak ada, "+self.admin,
                    "verify",
                )
            return self.correction(patient)
        return self.review()

    async def patient(self, lock=False):
        q = select(Patient).where(Patient.nik == self.fields["nik"])
        return await self.db.scalar(
            q.with_for_update().execution_options(populate_existing=True) if lock else q
        )

    async def verify(self, s):
        match = CODE.search(s)
        patient = await self.patient()
        if patient and match and await owner(self.db, self.cid, match[0], patient):
            self.state["verified"] = patient.version
            return self.correction(patient)
        self.state["attempts"] = self.state.get("attempts", 0) + 1
        if self.state["attempts"] >= 3:
            self.state["locked"] = True
            return self.reply("Verifikasi tidak berhasil. " + self.admin, "blocked")
        self.reply(
            "Kodenya tidak cocok, Kak. Coba cek kembali kode booking lama atau hubungi admin klinik."
        )

    def correction(self, patient):
        pending = self.state.setdefault("corrections", diff(patient, self.fields))
        if not pending:
            self.state["resolved"] = patient.version
            self.state.pop("corrections", None)
            return self.review()
        field = pending[0]
        self.reply(
            f"{FIELDS[field]} berbeda. Mana yang benar?\n1. Data lama: {getattr(patient, field)}\n2. Data baru: {self.fields[field]}\nPerubahan disimpan setelah konfirmasi booking.",
            "correct",
        )

    async def correct(self, s):
        p = await self.patient()
        if not p or p.version != self.state.get("verified"):
            self.state.pop("corrections", None)
            return await self.identity("")
        if s not in {"1", "2", "lama", "baru"}:
            return self.reply(
                "Mana yang benar, Kak? Balas *1* untuk data lama atau *2* untuk data baru."
            )
        key = self.state["corrections"].pop(0)
        if s in {"1", "lama"}:
            self.fields[key] = getattr(p, key)
        self.invalidate()
        self.correction(p)

    def review(self):
        st = self.state
        doc = self.doctor()
        if not doc or not st.get("hour"):
            return self.list_doctors(self.doctors)
        st.pop("review_interrupted", None)
        st["review"] = self.draft.revision
        p = self.fields
        self.reply(
            "📋 *Konfirmasi booking*\n\n*Data Pasien*\n"
            f"Nama: {p['name']}\nNIK: {p['nik']}\nTanggal lahir: {day_label(date.fromisoformat(p['birth_date']), weekday=False)}\n"
            f"Jenis kelamin: {p['gender']}\nAlamat: {p['address']}\n\n"
            f"*Jadwal Pemeriksaan*\nDokter: {doc.name}\nSpesialisasi: {doc.specialty}\n"
            f"Tanggal: {day_label(date.fromisoformat(st['day']))}\nJam: {interval(st['hour'])}\n\n"
            "Sudah benar, Kak?\n1. Ya, konfirmasi booking\n2. Perbaiki data\n3. Ganti jadwal\n4. Batalkan proses",
            "review",
        )

    async def confirm(self):
        st = self.state
        if self.draft.revision != st.get("review"):
            return self.review()
        doc = self.doctor()
        if not doc:
            return self.list_doctors(self.doctors)
        choice = Choice(doctor=doc.id, day=st["day"], hour=st["hour"])
        try:
            async with self.db.begin_nested():
                doctor = await required(self.db, Doctor, doc.id, True)
                slot = await reserve(self.db, doctor, choice)
                patient = await self.patient(True)
                if (patient.version if patient else None) != st["patient_version"]:
                    self.invalidate()
                    return await self.identity("")
                if patient:
                    changes = diff(patient, self.fields)
                    if changes and st.get("resolved") != patient.version:
                        return await self.identity("")
                    for key in changes:
                        setattr(patient, key, self.fields[key])
                    if changes:
                        patient.version += 1
                else:
                    patient = Patient(**PatientInput(**self.fields).model_dump())
                    self.db.add(patient)
                self.draft.step = "confirmed"
                self.draft.approved_revision = self.draft.revision
                self.draft.slot_id = slot.id
                self.draft.payload_cipher = cipher.encrypt(json.dumps(st).encode())
                await self.db.flush()
                await create_confirmed(
                    self.db, self.draft, patient, slot, doctor, choice
                )
        except (HTTPException, IntegrityError) as error:
            await self.db.refresh(self.draft)
            self.invalidate()
            if isinstance(error,IntegrityError):
                if await self.patient() and st.get("patient_version") is None:
                    return await self.identity("")
                if "booking_confirmed_slot" not in str(error.orig):
                    raise
            elif error.status_code!=409:
                raise
            st.pop("hour", None)
            st.pop("inquiry", None)
            st["conflict"] = True
            return await self.schedule("")

    async def handle(self, raw, intent):
        s = raw.casefold().strip().rstrip(".!?")
        step = self.draft.step
        st = self.state
        if intent == "urgent":
            return self.reply(EMERGENCY)
        if intent == "medical":
            return self.reply(
                "Untuk diagnosis atau dosis obat, silakan konsultasikan langsung dengan dokter atau apoteker, Kak. Saya hanya bisa membantu administrasi klinik."
                if re.search(r"dosis|obat|takaran", s)
                else "Diagnosis perlu pemeriksaan langsung oleh dokter, Kak. Silakan konsultasikan keluhannya dengan dokter."
            )
        if intent == "admin":
            return self.reply(
                "Chat ini tidak bisa dialihkan langsung ke petugas. " + self.admin
            )
        if intent == "privacy":
            return self.reply(
                "NIK wajib untuk booking agar klinik bisa mencocokkan pasien dan mencegah data ganda. Identitas dan riwayat chat disimpan tanpa penghapusan otomatis. Cek jadwal tidak memerlukan NIK."
            )
        if intent == "decline":
            return self.reply(
                "Tidak apa-apa, Kak. Booking lewat chat belum bisa diproses tanpa identitas. Untuk pilihan pendaftaran lain, "
                + self.admin
            )
        if intent == "guide":
            return self.reply(
                "Mulai dengan menyebutkan dokter atau poli dan hari yang diinginkan, Kak. Contohnya, *cek dokter umum besok pagi*. Setelah melihat jadwal, Kakak bisa memilih jamnya."
            )
        if intent == "new_patient":
            self.invalidate()
            return self.reply(
                "Kita mulai dari awal untuk pasien berikutnya, Kak. Sebutkan dokter dan hari yang diinginkan.",
                "cancelled",
            )
        if intent == "draft_status":
            return self.reply(
                "Booking belum tercatat karena slot tadi sudah tidak tersedia. Data pasien masih tersimpan. Silakan pilih jam pengganti."
            )
        if intent == "invalid_schedule":
            return self.reply(invalid_schedule(s))
        if intent in {"check_slot", "slot_reference"}:
            return await self.check_slot(s)
        if intent == "select_slot":
            if step in {"verify","correct","blocked"}:
                return self.reply(self.resume())
            return await self.schedule(s)
        if intent == "review_check":
            return self.reply(
                "Booking belum dikonfirmasi. Periksa kembali ringkasan terakhir, lalu balas *1* jika sudah sesuai."
            )
        if intent == "confirm_details":
            matches = match_doctors(s, self.doctors)
            when = calendar(s)
            hour = clock(s)
            doc = self.doctor()
            if (
                invalid_schedule(s)
                or not doc
                or (hour and hour != st.get("hour"))
                or (when and str(when) != st.get("day"))
                or (matches and matches != [doc])
                or (re.search(r"\b(?:drg?|dokter)\b", s) and matches != [doc])
                or (not matches and not hour)
            ):
                return self.reply(
                    "Detailnya berbeda dari ringkasan terakhir, Kak. Booking belum tercatat. Periksa dokter, tanggal, dan jam sebelum mengonfirmasi."
                )
            return await self.confirm()
        if intent == "ack":
            return self.reply(self.fresh("Baik, Kak 😊", "Siap, Kak.", "Oke, Kak."))
        if intent == "no_specialty":
            specialty = missing_specialty(s, self.doctors)
            return self.reply(
                self.fresh(
                    f"Saat ini belum ada dokter spesialis {specialty} di daftar klinik, Kak.",
                    f"Untuk layanan {specialty}, Kakak bisa menghubungi admin klinik untuk memastikan ketersediaannya.",
                )
            )
        if intent == "multiple":
            docs = match_doctors(s, self.doctors)
            if len(docs) > 2:
                return self.reply(
                    "Ada beberapa dokter yang cocok, Kak. Boleh sebutkan nama lengkap atau spesialisasinya?"
                )
            st["suggestions"] = [str(d.id) for d in docs]
            return self.reply(
                "Yang dimaksud "
                + " atau ".join(f"*{d.name}* ({d.specialty})" for d in docs)
                + "?"
            )
        if intent == "unknown":
            return self.unknown(s)
        if intent == "clarify":
            return await self.clarify(s)
        if intent == "pause":
            if step == "start":
                return self.reply("Tentu, Kak. Silakan dipikirkan dulu 😊")
            st["paused"] = True
            self.invalidate()
            return self.reply(
                "Baik, Kak. Kalau sudah siap, ketik *lanjut*. Jam praktiknya akan saya cek lagi saat itu."
            )
        if intent == "resume":
            return await self.continue_draft()
        if intent == "keep":
            return self.reply("Baik, Kak. Tidak ada yang dibatalkan.")
        if intent == "paused":
            return self.reply(
                "Pemesanan tadi masih dijeda, Kak. Ketik *lanjut* kalau sudah siap."
            )
        if intent == "repeat":
            if step in {"verify", "correct", "identity", "review"}:
                if st.get("paused"):
                    return self.reply(
                        "Ketik *lanjut* untuk kembali ke pemesanan tadi, Kak."
                    )
                if step == "review":
                    return await self.identity("")
                return self.reply(self.resume())
            if st.get("repeat_text"):
                return self.reply(st["repeat_text"])
            return self.reply(
                self.recent[0]
                if self.recent
                and not (
                    CODE.search(self.recent[0])
                    or re.search(r"\d{10,}|Data lama:", self.recent[0])
                )
                else "Bagian mana yang ingin diulang, Kak?"
            )
        if intent == "comparison_schedule":
            return await self.overview(s,[d for d in self.doctors if str(d.id) in st.get("comparison",[])])
        if intent == "overview":
            return await self.overview(
                s, match_doctors(s, self.doctors) or self.doctors
            )
        if intent == "reference":
            if st.get("suggestions"):
                return self.reply("Yang mana, Kak? Boleh sebutkan namanya?")
            if self.doctor() and not st.get("paused"):
                if step == "hour" and len(st.get("slots", [])) == 1:
                    return await self.schedule("1")
                return await self.availability(s)
            return self.reply("Yang dimaksud dokter atau jam yang mana, Kak?")
        if intent == "alternatives":
            if st.get("paused") or step in {"identity", "review", "verify", "correct"}:
                return await self.availability(s)
            if self.doctor() and step == "hour" and "tanggal" not in s:
                return await self.schedule("")
            if self.doctor() and "dokter" not in s:
                return await self.dates(self.doctor())
            return await self.overview(s)
        if intent == "switch":
            if st.get("paused") or step in {"verify", "correct", "blocked"}:
                return self.reply(
                    "Untuk memilih dokter lain, akhiri proses ini dengan *batal* atau ketik *lanjut* untuk melanjutkan."
                )
            for key in (
                "doctor",
                "day",
                "hour",
                "dates",
                "slots",
                "asked_day",
                "asked_hour",
                "choices",
                "suggestions",
                "unknown",
            ):
                st.pop(key, None)
            self.invalidate()
            if not match_doctors(s, self.doctors):
                return self.list_doctors(self.doctors)
            return await self.schedule(s)
        if intent == "family":
            return self.aside(
                "Bisa, Kak. Isi data orang yang akan diperiksa. Untuk beberapa pasien, buat satu booking per orang, ya."
            )
        if intent in {"location", "cost", "hours"}:
            return self.information(s, intent)
        if intent == "compare":
            docs = match_doctors(s,self.doctors)
            if len(docs) < 2:
                return self.reply("Dokter mana saja yang ingin dibandingkan, Kak?")
            st["comparison"]=[str(d.id) for d in docs]
            return self.reply("Ada, Kak. Berikut dokter yang sesuai:\n\n"+"\n\n".join(f"*{d.name}* · {d.specialty}\n{d.profile}" for d in docs)+"\n\nMau cek jadwal keduanya?")
        if step in {"doctor", "date", "hour", "correct"}:
            s = choice_number(s) or s
            if intent == "schedule" and re.fullmatch(
                r"(?:iya|ya|oke|ok|boleh|ambil)(?:[, ]+(?:itu|aja|kak|ya))*", s
            ):
                s = "ya"
        if intent == "availability":
            return await self.availability(s)
        if intent == "help":
            return self.aside(HELP)
        if intent == "media":
            return self.aside(
                "Maaf, Kak, saya tidak dapat membuka foto atau dokumen. Boleh kirim informasinya lewat teks?"
            )
        if intent == "change":
            return self.reply(
                "Pindah atau batal janji yang sudah dikonfirmasi hanya dapat diproses admin klinik. Booking tidak berubah. "
                + self.admin
            )
        if intent == "cancel":
            self.invalidate()
            if s != "batal":
                return self.reply(
                    "Baik, Kak. Tidak apa-apa, kalau nanti butuh bantuan tinggal kabari kami ya 😊",
                    "cancelled",
                )
            return self.reply(
                "Proses dibatalkan. Booking yang telah dikonfirmasi tidak berubah.",
                "cancelled",
            )
        if intent == "restart":
            st.clear()
            self.invalidate()
            return self.reply("Kita mulai lagi ya, Kak. " + HELP, "cancelled")
        if intent == "clinic":
            if re.search(r"jam|buka|tutup|operasional",s):
                return self.information(s,"hours")
            return self.aside(
                f"*{self.settings.clinic_name}*\n{self.settings.public_info}"
            )
        if intent == "verify":
            return await self.verify(s)
        if intent == "lookup":
            code = CODE.search(raw)
            if not code:
                return self.reply(
                    "Boleh kirim kode booking-nya, Kak? Contohnya *BK-XXXXXXXXXX*."
                )
            row = await owner(self.db, self.cid, code[0])
            if not row:
                return self.aside(
                    "Booking tidak ditemukan. Coba cek kembali kode dan nomor pemesan, Kak."
                )
            b = view(row)
            suffix = (
                "\nJadwal berubah. Tunggu konfirmasi admin klinik."
                if b["affected"]
                else ""
            )
            return self.aside(
                f"*Booking {b['code']}*\nStatus: {STATUS[b['status']]}\n\n{b['doctor_name']}\n{day_label(b['day'])}\n{interval(b['hour'])}"
                + suffix
            )
        if intent == "doctors":
            if (
                st.get("topic") == "doctors"
                and self.recent
                and "Daftar Dokter" in self.recent[0]
                and "ulang" not in s
            ):
                return self.reply(
                    "Kakak mencari dokter dengan spesialisasi tertentu atau mau lihat jadwal terdekatnya?"
                )
            if not self.doctors:
                return self.reply("Belum ada dokter aktif.")
            if step in {"start", "doctor"}:
                return self.list_doctors(self.doctors)
            return self.aside(
                "*Daftar Dokter*\n\n"
                + listing([f"{d.name} · {d.specialty}" for d in self.doctors])
            )
        if intent == "profile":
            docs = match_doctors(s, self.doctors) or (
                [self.doctor()] if self.doctor() else []
            )
            if not docs:
                return self.reply("Sebutkan nama dokter atau spesialisasinya.")
            if len(docs) == 1 and step == "start":
                self.choose(docs[0])
            return self.aside(
                "\n\n".join(f"*{d.name}* · {d.specialty}\n{d.profile}" for d in docs)
                + (
                    "\n\nKetik *jadwal* untuk melihat jam praktik."
                    if step == "start"
                    else ""
                )
            )
        if intent == "back":
            self.invalidate()
            if step == "doctor":
                return self.reply(HELP, "start")
            if step in {"hour", "date", "review"}:
                st.pop("day", None)
            if step == "date":
                st.pop("doctor", None)
            st.pop("hour", None)
            return await self.schedule("")
        if intent == "correct":
            return await self.correct(s)
        if intent == "edit":
            self.invalidate()
            for key in ("verified", "resolved", "corrections", "fields"):
                st.pop(key, None)
            return self.reply(FORM, "identity")
        if intent == "identity":
            return await self.identity(raw)
        if intent == "confirm":
            return await self.confirm()
        if intent == "schedule":
            period = preference(s)
            if period:
                query=st.get("inquiry",{})
                selected=self.doctor() or next((d for d in self.doctors if str(d.id)==query.get("doctor")),None)
                docs = match_doctors(s, self.doctors) or ([selected] if selected else self.doctors)
                if (
                    len(docs) != 1
                    or not (calendar(s) or st.get("day"))
                    or period == "weekend"
                ):
                    return await self.overview(s, docs)
                day = calendar(s) or date.fromisoformat(st["day"])
                if limit := await self.date_limit(day, docs[0]):
                    return self.reply(limit)
                slots = filtered_hours(
                    day, await available(self.db, docs[0], day), period
                )
                if not slots:
                    self.choose(docs[0])
                    self.invalidate()
                    return await self.other_dates(docs[0],day,f"Belum ada jam yang sesuai pada {day_label(day)}, Kak.")
                self.choose(docs[0])
                st.pop("inquiry", None)
                st.update(slots=slots, day=str(day))
                st.pop("hour", None)
                return self.reply(
                    f"*{docs[0].name}* · {day_label(day)}\n"
                    + listing([interval(h) for h in slots]),
                    "hour",
                )
            return await self.schedule(s)
        self.aside(HELP)
