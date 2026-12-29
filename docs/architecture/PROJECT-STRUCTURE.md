# Struktur

Saat ini `docs/` menyimpan spesifikasi, `.agents/skills/` berisi skill, `_bmad/` memuat konfigurasi dan skrip, `_bmad-output/` menampung hasil kerja. [README](../../README.md) memuat perintah yang tersedia.

[Next.js](../../frontend/README.md) memakai App Router di `frontend/src/app/` dan klien API di `frontend/src/clinic/`. [FastAPI](../../backend/README.md) dimulai dari `backend/app/main.py`. Endpoint berada di `app/api/`, aturan transaksi di `app/services/` dan migrasi di `backend/alembic/`.
