from datetime import date, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import distinct, func, select

from ..core.config import WIB
from ..core.database import DB
from ..core.security import User, audit, authorized, cipher
from ..models import (
    Audit,
    Booking,
    Conversation,
    Delivery,
    Doctor,
    Message,
    Patient,
    Settings,
    Slot,
)
from ..schemas import DoctorEdit, DoctorInput, PatientEdit, PatientInput, SettingsInput
from ..services.clinic import conflict, page, required, view, visits

router = APIRouter(prefix="/api", dependencies=[Depends(authorized)])


@router.get("/doctors")
async def doctors(
    db: DB,
    index: int = Query(1, alias="page", ge=1),
    limit: int = Query(8, ge=1, le=100),
    q: str = Query("", max_length=140),
    specialty: str = "",
    sort: str = "",
    desc: bool = False,
):
    stmt = select(Doctor)
    if q:
        stmt = stmt.where(Doctor.name.icontains(q, autoescape=True))
    if specialty:
        stmt = stmt.where(Doctor.specialty == specialty)
    by = Doctor.specialty if sort == "spesialisasi" else Doctor.name
    total, rows = await page(
        db, stmt.order_by(by.desc() if desc else by, Doctor.id), index, limit
    )
    count, active, specialties = (
        await db.execute(
            select(
                func.count(Doctor.id),
                func.count().filter(Doctor.active),
                func.count(distinct(Doctor.specialty)),
            )
        )
    ).one()
    return {
        "total": total,
        "items": rows.scalars().all(),
        "summary": {
            "Total dokter": count,
            "Aktif": active,
            "Nonaktif": count - active,
            "Spesialisasi": specialties,
        },
    }


@router.get("/doctors/{id}")
async def doctor(id: UUID, db: DB):
    return await required(db, Doctor, id)


@router.post("/doctors", status_code=201)
async def add_doctor(data: DoctorInput, db: DB, admin: User):
    d = Doctor(**data.model_dump())
    db.add(d)
    await db.flush()
    audit(db, admin, "Menambahkan dokter", d.name)
    return d


@router.patch("/doctors/{id}")
async def edit_doctor(id: UUID, data: DoctorEdit, db: DB, admin: User):
    d = await required(db, Doctor, id, True)
    if d.version != data.version:
        conflict("Data dokter berubah. Muat ulang.")
    if not data.active and await db.scalar(
        select(Booking.id)
        .join(Slot)
        .where(Slot.doctor_id == id, Booking.status == "confirmed")
    ):
        conflict("Pindahkan atau batalkan booking aktif terlebih dahulu.")
    for k, v in data.model_dump(exclude={"version"}).items():
        setattr(d, k, v)
    d.version += 1
    audit(db, admin, "Memperbarui dokter", d.name)
    return d


@router.get("/patients")
async def patients(
    db: DB,
    index: int = Query(1, alias="page", ge=1),
    limit: int = Query(8, ge=1, le=100),
    search: str = Header("", alias="X-Search", max_length=1024),
    gender: str = "",
    sort: str = "",
    desc: bool = False,
):
    q = decode_search(search)
    stmt = (
        select(
            Patient.id,
            Patient.name,
            func.right(Patient.nik, 4).label("nik"),
            Patient.gender,
            Patient.birth_date,
            func.count(Booking.id)
            .filter(Booking.status == "completed")
            .label("visits"),
        )
        .outerjoin(Booking)
        .group_by(Patient.id)
    )
    if q:
        stmt = stmt.where(
            Patient.name.icontains(q, autoescape=True) | (Patient.nik == q)
        )
    if gender:
        stmt = stmt.where(Patient.gender == gender)
    by = Patient.birth_date if sort == "tanggal lahir" else Patient.name
    total, rows = await page(
        db, stmt.order_by(by.desc() if desc else by, Patient.id), index, limit
    )
    done, active, count = (
        await db.execute(
            select(
                func.count(distinct(Booking.patient_id)).filter(
                    Booking.status == "completed"
                ),
                func.count(distinct(Booking.patient_id)).filter(
                    Booking.status == "confirmed"
                ),
                func.count().filter(Booking.status == "completed"),
            ).select_from(Booking)
        )
    ).one()
    return {
        "items": rows.mappings().all(),
        "total": total,
        "summary": {
            "Total pasien": await db.scalar(select(func.count(Patient.id))),
            "Pernah berkunjung": done,
            "Dengan booking aktif": active,
            "Total kunjungan": count,
        },
    }


def decode_search(value):
    from urllib.parse import unquote

    return unquote(value).strip()


@router.get("/patients/{id}")
async def patient(id: UUID, db: DB):
    p = await required(db, Patient, id)
    rows = await db.execute(
        visits().where(Booking.patient_id == id).order_by(Slot.starts_at.desc())
    )
    return {"patient": p, "history": [view(r) for r in rows]}


@router.post("/patients", status_code=201)
async def add_patient(data: PatientInput, db: DB, admin: User):
    p = Patient(**data.model_dump())
    db.add(p)
    await db.flush()
    audit(db, admin, "Menambahkan pasien", p.id)
    return p


@router.patch("/patients/{id}")
async def edit_patient(id: UUID, data: PatientEdit, db: DB, admin: User):
    p = await required(db, Patient, id, True)
    if p.version != data.version:
        conflict("Data pasien berubah. Buka kembali detail pasien.")
    for k, v in data.model_dump(exclude={"version"}).items():
        setattr(p, k, v)
    p.version += 1
    audit(db, admin, "Memperbarui pasien", id)
    return p


@router.get("/settings")
async def settings(db: DB):
    row = await db.scalar(select(Settings))
    if not row:
        raise HTTPException(503, "Jalankan seeder klinik.")
    online=bool(row.worker_seen_at and datetime.now(WIB)-row.worker_seen_at<timedelta(seconds=100))
    return {"name": row.clinic_name, "info": row.public_info, "greeting": row.greeting,"enabled":row.chatbot_enabled,"worker":online,"connected":online and row.device_connected}


@router.put("/settings")
async def edit_settings(data: SettingsInput, admin: User, db: DB):
    row = await db.scalar(select(Settings).with_for_update())
    row.clinic_name, row.public_info, row.greeting = data.name, data.info, data.greeting
    if data.enabled is not None:row.chatbot_enabled=data.enabled
    audit(db, admin, "Menyimpan pengaturan klinik")
    return data


@router.get("/activities")
async def activity(db: DB):
    return [
        {
            "id": a.id,
            "action": a.action,
            "target": a.target,
            "time": a.created_at.astimezone(WIB).strftime("%d/%m/%Y %H:%M WIB"),
        }
        for a in await db.scalars(
            select(Audit).order_by(Audit.created_at.desc()).limit(50)
        )
    ]


@router.get("/conversations")
async def conversations(
    db: DB,
    search: str = Header("", alias="X-Search", max_length=32),
    index: int = Query(1, alias="page", ge=1),
    limit: int = Query(30, ge=1, le=100),
):
    last = (
        select(Message.conversation_id, Message.safe_text, Message.created_at)
        .distinct(Message.conversation_id)
        .order_by(Message.conversation_id, Message.created_at.desc())
        .subquery()
    )
    stmt = (
        select(Conversation, last.c.safe_text, last.c.created_at)
        .join(last, Conversation.id == last.c.conversation_id)
        .order_by(last.c.created_at.desc(), Conversation.id)
    )
    items = []
    q = decode_search(search).replace(" ", "").lstrip("+")
    if q.startswith("0"):
        q = "62" + q[1:]
    if q:
        # ponytail: pencarian sebagian nomor terenkripsi memerlukan pemindaian untuk satu klinik.
        rows = await db.execute(stmt)
    else:
        total, rows = await page(db, stmt, index, limit)
    for conv, body, dt in rows:
        number = cipher.decrypt(conv.phone_cipher).decode()
        if q in number:
            items.append(
                {
                    "id": conv.id,
                    "phone": "+" + number[:4] + " •••• " + number[-4:],
                    "text": body,
                    "time": dt.astimezone(WIB).strftime("%H:%M"),
                }
            )
    if q:
        return {
            "items": items[(index - 1) * limit : index * limit],
            "total": len(items),
        }
    return {"items": items, "total": total}


@router.get("/conversations/{id}/messages")
async def messages(
    id: UUID,
    db: DB,
    index: int = Query(1, alias="page", ge=1),
    limit: int = Query(50, ge=1, le=100),
):
    await required(db, Conversation, id)
    total, rows = await page(
        db,
        select(Message, Delivery.state)
        .outerjoin(Delivery, Delivery.event_key == Message.event_key)
        .where(Message.conversation_id == id)
        .order_by(Message.created_at.desc(), Message.id),
        index,
        limit,
    )
    return {
        "total": total,
        "items": list(
            reversed(
                [
                    {
                        "incoming": m.direction == "in",
                        "text": m.safe_text,
                        "time": m.created_at.astimezone(WIB).isoformat(
                            timespec="minutes"
                        )[:16],
                        "delivery": {"pending":"Belum dikirim","held":"Ditahan","processing":"Diproses","accepted":"Diterima Fonnte","sent":"Terkirim","delivered":"Diterima","read":"Dibaca","failed":"Gagal","unknown":"Belum pasti"}.get(state,state),
                    }
                    for m, state in rows
                ]
            )
        ),
    }


@router.get("/overview")
async def overview(
    db: DB,
    start: Annotated[date | None, Query(alias="from")] = None,
    to: date | None = None,
):
    if start and to and start > to:
        raise HTTPException(422, "Periode tidak valid.")
    filters = []
    day = func.date(Slot.starts_at)
    if start:
        filters.append(day >= start)
    if to:
        filters.append(day <= to)

    def grouped(*fields):
        return select(*fields).select_from(Booking).join(Slot).where(*filters)

    counts = dict(
        (
            await db.execute(
                grouped(Booking.status, func.count()).group_by(Booking.status)
            )
        ).all()
    )
    total = sum(counts.values())
    n_patients = await db.scalar(select(func.count(Patient.id)))
    n_doctors, active = (
        await db.execute(
            select(func.count(Doctor.id), func.count().filter(Doctor.active))
        )
    ).one()
    customers = await db.scalar(grouped(func.count(distinct(Booking.patient_id))))
    all_bookings = await db.scalar(select(func.count(Booking.id)))
    recent = await db.execute(
        visits().where(*filters).order_by(Booking.created_at.desc()).limit(6)
    )
    top = await db.execute(
        grouped(Doctor.id, Doctor.name, Doctor.specialty, func.count().label("total"))
        .join(Doctor, Doctor.id == Slot.doctor_id)
        .group_by(Doctor.id)
        .order_by(func.count().desc(), Doctor.name)
        .limit(5)
    )
    bucket = day if start else func.date(func.date_trunc("week", Slot.starts_at))
    series = await db.execute(
        grouped(bucket, func.count(), func.count(distinct(Slot.doctor_id)))
        .group_by(bucket)
        .order_by(bucket)
    )
    return {
        "patients": n_patients,
        "doctors": n_doctors,
        "active": active,
        "customers": customers,
        "all_bookings": all_bookings,
        "total": total,
        "counts": counts,
        "orders": [view(r) for r in recent],
        "top": top.mappings().all(),
        "series": [
            {"day": d.strftime("%d/%m"), "total": n, "doctors": m} for d, n, m in series
        ],
    }
