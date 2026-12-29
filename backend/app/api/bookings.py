import csv
import io
from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import Select, func, select

from ..core.database import DB
from ..core.security import User, audit, authorized, cipher
from ..models import Booking, Conversation, Doctor, Draft, Patient, Slot
from ..schemas import Choice, NewBooking, Status, StatusChange
from ..services.clinic import (
    conflict,
    conversation,
    create_confirmed,
    doctor_lock,
    notify,
    page,
    required,
    reserve,
    view,
    visits,
)

router = APIRouter(prefix="/api/bookings", dependencies=[Depends(authorized)])


def filtered(
    doctor: UUID | None = None,
    status: Status | None = None,
    day: date | None = None,
    q: str = Query("", max_length=64),
    start: Annotated[date | None, Query(alias="from")] = None,
    to: date | None = None,
    sort: str = "",
    desc: bool = False,
):
    stmt = visits()
    if doctor:
        stmt = stmt.where(Slot.doctor_id == doctor)
    if status:
        stmt = stmt.where(Booking.status == status)
    if day:
        stmt = stmt.where(func.date(Slot.starts_at) == day)
    if start:
        stmt = stmt.where(func.date(Slot.starts_at) >= start)
    if to:
        stmt = stmt.where(func.date(Slot.starts_at) <= to)
    if q:
        stmt = stmt.where(Booking.code.icontains(q, autoescape=True))
    by = {"pasien": Patient.name, "jadwal": Slot.starts_at}.get(sort)
    return stmt.order_by(
        (by.desc() if desc else by) if by is not None else Booking.created_at.desc(),
        Booking.id,
    )


@router.get("")
async def bookings(
    db: DB,
    stmt: Annotated[Select, Depends(filtered)],
    index: int = Query(1, alias="page", ge=1),
    limit: int = Query(8, ge=1, le=100),
):
    total, rows = await page(db, stmt, index, limit)
    counts = dict(
        (
            await db.execute(
                select(Booking.status, func.count()).group_by(Booking.status)
            )
        ).all()
    )
    return {"total": total, "items": [view(r) for r in rows], "counts": counts}


@router.get("/export")
async def export(db: DB, stmt: Annotated[Select, Depends(filtered)]):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Kode", "Pasien", "Dokter", "Tanggal", "Jam WIB", "Status"])
    for row in await db.execute(stmt):
        b = view(row)
        writer.writerow(
            [
                (
                    "'" + str(v)
                    if str(v).lstrip().startswith(("=", "+", "-", "@"))
                    else v
                )
                for v in (
                    b["code"],
                    b["customer"],
                    b["doctor_name"],
                    b["day"],
                    b["hour"],
                    b["status"],
                )
            ]
        )
    return Response(
        buf.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="booking.csv"'},
    )


@router.get("/{key}")
async def detail(key: str, db: DB):
    try:
        where = Booking.id == UUID(key)
    except ValueError:
        where = Booking.code == key
    row = (await db.execute(visits().where(where))).first()
    if not row:
        raise HTTPException(404, "Booking tidak ditemukan.")
    conversation = await required(db, Conversation, row[-1])
    return dict(**view(row), phone=cipher.decrypt(conversation.phone_cipher).decode())


@router.post("", status_code=201)
async def create(data: NewBooking, db: DB, admin: User):
    doctor = await required(db, Doctor, data.doctor, True)
    old = await db.scalar(select(Booking).where(Booking.draft_id == data.request_id))
    if old:
        draft = await required(db, Draft, data.request_id)
        if NewBooking.model_validate_json(cipher.decrypt(draft.payload_cipher)) != data:
            conflict("Konfirmasi sudah digunakan. Buka ulang formulir booking.")
        return {"code": old.code, "id": old.id}
    slot = await reserve(db, doctor, data)
    if data.new_patient:
        p = Patient(**data.new_patient.model_dump())
        db.add(p)
        await db.flush()
    else:
        p = await required(db, Patient, data.patient)
    cid=await conversation(db,data.phone)
    draft = Draft(
            id=data.request_id,
            conversation_id=cid,
            slot_id=slot.id,
            payload_cipher=cipher.encrypt(data.model_dump_json().encode()),
            step="confirmed",
            approved_revision=1,
    )
    db.add(draft)
    await db.flush()
    b = await create_confirmed(db,draft,p,slot,doctor,data)
    audit(db, admin, "Membuat booking", b.code)
    return {"code": b.code, "id": b.id}


@router.patch("/{id}")
async def change(id: UUID, data: Choice | StatusChange, db: DB, admin: User):
    prev = (
        await db.execute(
            select(Slot.doctor_id, Slot.id).join(Booking).where(Booking.id == id)
        )
    ).first()
    if not prev:
        raise HTTPException(404, "Booking tidak ditemukan.")
    doctors = await doctor_lock(
        db, [prev[0], data.doctor] if isinstance(data, Choice) else [prev[0]]
    )
    b = await required(db, Booking, id, True)
    if b.status != "confirmed" or b.slot_id != prev[1]:
        conflict("Booking sudah berubah atau berstatus akhir.")
    draft = await required(db, Draft, b.draft_id)
    if isinstance(data, Choice):
        if data.doctor not in doctors:
            raise HTTPException(404, "Dokter tidak ditemukan.")
        doc = doctors[data.doctor]
        slot = await reserve(db, doc, data, b.id)
        if slot.id == b.slot_id:
            conflict("Pilih jadwal berbeda.")
        b.slot_id = slot.id
        notify(
            db,
            b,
            draft.conversation_id,
            f"Booking {b.code} dipindahkan ke {doc.name}, {data.day} pukul {data.hour} WIB.",
        )
        action = "Memindahkan booking"
    else:
        b.status = data.status
        if data.status == "cancelled":
            notify(
                db, b, draft.conversation_id, f"Booking {b.code} dibatalkan oleh admin."
            )
        action = "Mengubah status menjadi " + data.status
    b.affected = False
    audit(db, admin, action, b.code)
    await db.flush()
    return {"code": b.code, "id": b.id}
