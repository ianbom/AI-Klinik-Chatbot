from datetime import date, datetime, time
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import delete

from ..core.config import WIB
from ..core.database import DB
from ..core.security import User, audit, authorized
from ..models import Booking, Doctor, ExceptionDay, Slot, Special, Weekly
from ..schemas import ScheduleChange
from ..services.clinic import (
    available,
    conflict,
    effective,
    notify,
    pattern,
    required,
    view,
    visits,
)

router = APIRouter(prefix="/api/doctors", dependencies=[Depends(authorized)])


@router.get("/{id}/availability")
async def availability(id: UUID, day: date, db: DB, ignore: UUID | None = None):
    return await available(db, await required(db, Doctor, id), day, ignore)


@router.get("/{id}/schedule")
async def schedule(id: UUID, db: DB):
    doctor = await required(db, Doctor, id)
    week, exceptions = await pattern(db, doctor)
    bookings = await db.execute(
        visits()
        .where(Slot.doctor_id == id, Booking.status == "confirmed")
        .order_by(Slot.starts_at)
    )
    return {
        "week": week,
        "exceptions": exceptions,
        "version": doctor.version,
        "bookings": [view(r) for r in bookings],
    }


@router.put("/{id}/schedule")
async def update(id: UUID, data: ScheduleChange, db: DB, admin: User):
    doc = await required(db, Doctor, id, True)
    if not doc.active or doc.version != data.version:
        conflict("Profil atau jadwal telah berubah. Muat ulang.")
    week, exceptions = await pattern(db, doc)
    if data.day:
        if data.restore:
            exceptions.pop(str(data.day), None)
        else:
            exceptions[str(data.day)] = data.slots
    else:
        week[data.weekday % 7] = data.slots
    changed = []
    flags = []
    for row in await db.execute(
        visits().where(
            Slot.doctor_id == id,
            Booking.status == "confirmed",
            Slot.starts_at > datetime.now(WIB),
        )
    ):
        b, s, *_ = row
        at = s.starts_at.astimezone(WIB)
        flag = at.strftime("%H:%M") not in effective(at.date(), week, exceptions)
        if flag and not b.affected:
            changed.append(row)
        if b.affected != flag:
            flags.append((b, flag))
    if data.preview:
        return {"affected": [view(row) for row in changed]}
    if set(data.affected) != {row[0].id for row in changed}:
        conflict("Daftar booking berubah. Tinjau dampak kembali.")
    times = [time.fromisoformat(h) for h in data.slots]
    if data.day:
        await db.execute(
            delete(ExceptionDay).where(
                ExceptionDay.doctor_id == id, ExceptionDay.day == data.day
            )
        )
        if not data.restore:
            exception = ExceptionDay(doctor_id=id, day=data.day, closed=not times)
            db.add(exception)
            await db.flush()
            db.add_all(
                Special(exception_day_id=exception.id, start_time=t) for t in times
            )
    else:
        await db.execute(
            delete(Weekly).where(Weekly.doctor_id == id, Weekly.weekday == data.weekday)
        )
        db.add_all(
            Weekly(doctor_id=id, weekday=data.weekday, start_time=t) for t in times
        )
    for b, flag in flags:
        b.affected = flag
    for row in changed:
        b, s, _, _, cid = row
        notify(
            db,
            b,
            cid,
            f"Jadwal {doc.name} pada {s.starts_at.astimezone(WIB):%d/%m/%Y %H:%M} WIB berubah. Admin akan menindaklanjuti booking {b.code}.",
        )
    doc.version += 1
    audit(db, admin, "Mengubah jadwal", doc.name)
    return {"affected": [view(row) for row in changed], "pending": len(changed)}
