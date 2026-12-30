# Changelog

Format mengikuti Keep a Changelog.

## Unreleased

### Changed

- Dashboard klinik memakai Select, Calendar dan Popover dari shadcn/ui untuk filter dan formulir. API uji browser memuat konfigurasi database uji sebelum membuat koneksi.

### Added

- Harness evaluasi pasien Codex dengan webhook chatbot asli, database terisolasi, checkpoint, dan plafon DeepSeek kumulatif. [Rencana evaluasi](evals/TESTING_PLAN.md).

- 2026-12-29 — Chatbot WhatsApp, webhook Fonnte, worker LangGraph, DeepSeek Flash dan status pengiriman di dashboard.

- 2026-12-29 — [API FastAPI](backend/README.md), migrasi PostgreSQL, login admin, seeder lima dokter dan pengujian integrasi pada database terpisah.

- 2026-12-29 — [Dashboard demo Next.js](frontend/README.md) dengan tujuh halaman admin, login simulasi, data per tab dan tes Playwright untuk alur klinik.

- 2026-12-29 — [ERD DBML](docs/database/ERD.dbml) untuk visualisasi skema klinik di dbdiagram.io.

- 2026-12-29 — Inisialisasi BMAD untuk Codex. Status CLI memverifikasi Core Tools dan Method 7.1.0.
- 2026-12-29 — [PRD](prd.md), [panduan agen](AGENTS.md) dan [spesifikasi](docs/README.md) untuk merencanakan reservasi dan operasional klinik. Pemeriksaan mencakup tautan dan keterlacakan K01–K10.

### Changed

- 2026-12-29 — Dashboard menggunakan API untuk seluruh data klinik. Fitur reset demo dihapus. Notifikasi disimpan tanpa pengiriman ke WhatsApp.

- 2026-12-29 — Identitas pasien dipisah menjadi lima kolom teks biasa. Spesialisasi langsung disimpan di `doctor.specialty`. ERD kini memuat 15 tabel dan 73 kolom.

- 2026-12-29 — [ERD DBML](docs/database/ERD.dbml) menjelaskan fungsi 16 tabel dan 72 kolom. Validasi parser memastikan struktur PostgreSQL tetap sama.

- 2026-12-29 — [INIT](INIT.md) mencatat WIB, konfirmasi koreksi identitas, keputusan manual saat dokter libur dan retensi tanpa batas sesuai keputusan klinik.
