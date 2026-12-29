import asyncio
from datetime import time
from uuid import UUID

from pwdlib import PasswordHash
from sqlalchemy import select

from .core.config import config
from .core.database import engine, sessions
from .models import Admin, Doctor, Settings, Weekly

DOCTORS = [
    ("dr. Alya Pratiwi", "Umum", 6, 8, 13),
    ("drg. Bayu Putra", "Gigi", 5, 10, 15),
    ("dr. Citra Larasati, Sp.A", "Anak", 6, 8, 12),
    ("dr. Dimas Setiawan, Sp.PD", "Penyakit Dalam", 5, 13, 17),
    ("dr. Eka Lestari, Sp.D.V.E.", "Kulit dan Kelamin", 6, 9, 14),
]


async def seed():
    async with sessions.begin() as db:
        if not await db.scalar(select(Admin.id)):
            db.add(
                Admin(
                    login=config.admin_login,
                    password_hash=PasswordHash.recommended().hash(
                        config.admin_password.get_secret_value()
                    ),
                )
            )
        if not await db.scalar(select(Settings.id)):
            db.add(
                Settings(
                    clinic_name="Klinik Sehat",
                    public_info="Buka Senin sampai Sabtu.",
                    greeting="Selamat datang di Klinik Sehat. Ada yang bisa kami bantu?",
                )
            )
        for i, (name, specialty, last, start, end) in enumerate(DOCTORS, 1):
            key = UUID(int=i)
            if await db.get(Doctor, key):
                continue
            db.add(
                Doctor(
                    id=key,
                    name=name,
                    specialty=specialty,
                    profile=f"Melayani konsultasi poli {specialty}.",
                )
            )
            await db.flush()
            db.add_all(
                Weekly(doctor_id=key, weekday=d, start_time=time(h))
                for d in range(1, last + 1)
                for h in range(start, end)
            )


async def main():
    try:
        await seed()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
