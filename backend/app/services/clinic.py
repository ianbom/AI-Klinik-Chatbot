import secrets
from datetime import datetime, time, timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from ..core.config import WIB
from ..core.security import cipher, keyed
from ..models import (
    Booking,
    Conversation,
    Delivery,
    Doctor,
    Draft,
    ExceptionDay,
    Message,
    Patient,
    Slot,
    Special,
    Weekly,
)


def conflict(message):
    raise HTTPException(409, message)


async def required(db, model, key, lock=False):
    obj = await db.get(model, key, with_for_update=lock)
    if obj is None:
        raise HTTPException(404, "Data tidak ditemukan.")
    return obj


async def page(db, query, index, limit):
    total = await db.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    )
    rows = await db.execute(query.limit(limit).offset((index - 1) * limit))
    return total, rows


def stamp(day, hour):
    return datetime.combine(day, time.fromisoformat(hour), WIB)


async def pattern(db, doctor):
    week = [[] for _ in range(7)]
    for w in await db.scalars(
        select(Weekly).where(Weekly.doctor_id == doctor.id).order_by(Weekly.start_time)
    ):
        week[w.weekday % 7].append(w.start_time.strftime("%H:%M"))
    exceptions = {}
    for day, clock in await db.execute(
        select(ExceptionDay.day, Special.start_time)
        .outerjoin(Special)
        .where(ExceptionDay.doctor_id == doctor.id)
        .order_by(Special.start_time)
    ):
        slots = exceptions.setdefault(day.isoformat(), [])
        if clock is not None:
            slots.append(clock.strftime("%H:%M"))
    return week, exceptions


def effective(day, week, exceptions):
    return exceptions.get(day.isoformat(), week[day.isoweekday() % 7])


async def available(db, doctor, day, ignore=None):
    now = datetime.now(WIB)
    if not doctor.active or not now.date() <= day <= now.date() + timedelta(days=14):
        return []
    start = stamp(day, "00:00")
    query = (
        select(Slot.starts_at)
        .join(Booking)
        .where(
            Slot.doctor_id == doctor.id,
            Booking.status == "confirmed",
            Slot.starts_at >= start,
            Slot.starts_at < start + timedelta(days=1),
        )
    )
    if ignore:
        query = query.where(Booking.id != ignore)
    busy = (await db.scalars(query)).all()
    return [
        h
        for h in effective(day, *await pattern(db, doctor))
        if stamp(day, h) > now
        and all(abs(stamp(day, h) - taken) >= timedelta(hours=1) for taken in busy)
    ]


async def reserve(db, doctor, choice, ignore=None):
    if choice.hour not in await available(db, doctor, choice.day, ignore):
        conflict("Slot tidak tersedia. Pilih jam lain.")
    at = stamp(choice.day, choice.hour)
    slot = await db.scalar(
        select(Slot).where(Slot.doctor_id == doctor.id, Slot.starts_at == at)
    )
    if not slot:
        slot = Slot(doctor_id=doctor.id, starts_at=at)
        db.add(slot)
        await db.flush()
    return slot


def notify(db, booking, conversation_id, body, safe=None):
    event = str(uuid4())
    db.add(
        Message(
            conversation_id=conversation_id,
            event_key=event,
            direction="out",
            safe_text=safe if safe is not None else body,
        )
    )
    db.add(
        Delivery(
            booking_id=booking.id if booking else None,
            conversation_id=conversation_id,
            event_key=event,
            payload_cipher=cipher.encrypt(body.encode()),
            state="pending",
        )
    )


def visits():
    return (
        select(Booking, Slot, Patient.name, Doctor.name, Draft.conversation_id)
        .join_from(Booking, Slot)
        .join_from(Booking, Patient)
        .join_from(Slot, Doctor)
        .join_from(Booking, Draft, Booking.draft_id == Draft.id)
    )


def view(row):
    b, s, name, doctor, _ = row
    at = s.starts_at.astimezone(WIB)
    return {
        "id": b.id,
        "code": b.code,
        "patient": b.patient_id,
        "customer": name,
        "doctor": s.doctor_id,
        "doctor_name": doctor,
        "day": at.date(),
        "hour": at.strftime("%H:%M"),
        "status": b.status,
        "affected": b.affected,
    }


async def doctor_lock(db, ids):
    doctors = await db.scalars(
        select(Doctor).where(Doctor.id.in_(ids)).order_by(Doctor.id).with_for_update()
    )
    return {d.id: d for d in doctors}

async def conversation(db, phone):
    number = "62" + phone.removeprefix("+").removeprefix("62").removeprefix("0")
    stmt = insert(Conversation).values(
        phone_key=keyed(number), phone_cipher=cipher.encrypt(number.encode())
    )
    cid = await db.scalar(
        stmt.on_conflict_do_update(
            index_elements=[Conversation.phone_key],
            set_={"phone_cipher": stmt.excluded.phone_cipher},
        ).returning(Conversation.id)
    )
    return cid

async def create_confirmed(db, draft, patient, slot, doctor, choice):
    b = Booking(
        draft_id=draft.id,
        patient_id=patient.id,
        slot_id=slot.id,
        code="BK-" + secrets.token_hex(5).upper(),
    )
    db.add(b)
    await db.flush()
    notify(
        db,
        b,
        draft.conversation_id,
        f"Booking {b.code} terkonfirmasi untuk {doctor.name}, {choice.day} pukul {choice.hour} WIB.",
    )
    return b
