# API klinik

FastAPI menggunakan SQLAlchemy async, asyncpg, Alembic dan PostgreSQL 16. Jalankan perintah dari folder `backend/` dengan Python 3.11+ dan uv.

## Lingkungan lokal

Database `ai-klinik-chatbot` harus sudah ada. Konfigurasi tersimpan di `backend/.env` yang diabaikan Git. Pada mesin baru, salin `.env.example` sekali, isi URL database dan buat tiga nilai acak yang berbeda. Gunakan `secrets.token_urlsafe(32)` untuk `ADMIN_PASSWORD` dan `LOOKUP_KEY` serta `Fernet.generate_key().decode()` dari paket cryptography untuk `DATA_ENCRYPTION_KEY`. Simpan kunci bersama prosedur pemulihan yang aman. Mengubah kunci dapat membuat data lama tidak dapat dibaca atau dicari.

```sh
uv sync --locked
uv run alembic upgrade head
uv run python -m app.seed
uv run uvicorn app.main:app --host 127.0.0.1 --port 8002 --no-access-log
```

Buka [Swagger](http://127.0.0.1:8002/docs) untuk skema dan [dashboard](http://localhost:3000) untuk login. Permintaan mutasi browser harus berasal dari `APP_ORIGIN`. Lihat [kontrak](../docs/api/API-SPECIFICATION.md).

Seeder mengisi satu admin, pengaturan klinik dan lima dokter contoh dengan 129 jam praktik mingguan. Seeder menggunakan ID tetap dan mempertahankan perubahan admin saat diulang. Kata sandi awal dibaca dari `ADMIN_PASSWORD` saat akun dibuat. Mengubah file setelah itu tidak mengganti hash Argon2id di database.

Gunakan kredensial PostgreSQL lokal hanya untuk pengembangan. Sebelum produksi, gunakan peran DB terbatas, HTTPS dan origin produksi. Identitas pasien disimpan sebagai teks biasa sesuai keputusan klinik. Nomor WhatsApp, draf dan isi antrean dienkripsi. Notifikasi tetap `pending`. Belum ada worker, webhook, Fonnte atau LLM.

## Pengujian

Gunakan database lokal khusus `ai-klinik-chatbot-test`. Buat sekali jika belum tersedia. Pengujian **mengosongkan tabel aplikasi di database uji**. Jangan isi dengan data yang perlu dipertahankan. Gunakan PowerShell dari folder ini tanpa variabel `DATABASE_URL` global.

```powershell
$env:DATABASE_URL = (Get-Content .env | Where-Object { $_ -like 'DATABASE_URL=*' }).Substring(13) + '-test'
try { uv run alembic upgrade head } finally { Remove-Item Env:DATABASE_URL }
uv run ruff check app tests
uv run pytest -q
uv run python -m tests.test_clinic
```

Perintah terakhir menjalankan API uji di port 8012 untuk [tes browser](../frontend/README.md). Jalankan pytest sebelum setiap pengulangan tes browser. Hentikan API uji setelah selesai.
