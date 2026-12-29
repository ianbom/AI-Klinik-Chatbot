<!-- bmad:context -->
<!-- Diverifikasi 2026-12-29 melalui status CLI dan berkas lokal. Dikelola oleh bmad-project-context. -->
# Booking Clinic Chatbot

Gunakan bahasa Indonesia untuk komunikasi, artefak BMAD dan dokumentasi. Proyek masih pada tahap spesifikasi. Targetnya FastAPI, LangGraph, LangChain Core, DeepSeek Flash, PostgreSQL, Fonnte dan dashboard Next.js OrbynAdmin. Versi aplikasi dan entrypoint belum ditetapkan.

## Kebijakan

- Baca acuan sesuai tugas dan periksa implementasi aktual sebelum mengubah kode. Nyatakan asumsi penting, dampak dan kriteria keberhasilan.
- Batasi perubahan pada kebutuhan. Gunakan fitur bawaan dan komponen yang tersedia. Tambahkan dependensi hanya jika perlu. Jaga pekerjaan pengguna, keamanan, validasi dan aksesibilitas.
- Minta izin sebelum tindakan destruktif, perubahan produksi, commit atau push bila belum diotorisasi.
- Jika `.codegraph/` ada di root, gunakan CodeGraph sebelum pencarian atau pembacaan kode. Jangan membuat indeks sendiri.
- Bila delegasi diizinkan, gunakan default `gpt-6.2-sol`. Jika tidak tersedia, lanjutkan di sesi induk. Jangan gunakan, lanjutkan atau kirim tugas ke `gpt-6.2-astra`.

## Peta tugas

| Tugas | Baca sebelum bekerja |
| --- | --- |
| Fitur | [PRD](prd.md), [aturan](docs/product/BUSINESS-RULES.md), [arsitektur](docs/architecture.md) |
| Database | [ERD](docs/database/ERD.md), [kamus](docs/database/DATA-DICTIONARY.md), [transaksi](docs/database/DATABASE-RULES.md) |
| Backend | [Alur](docs/architecture/SYSTEM-FLOW.md), [FastAPI](docs/engineering/BACKEND-RULES.md), [kode](docs/engineering/CODING-STANDARDS.md) |
| Frontend | [Desain](design.md), [token](docs/ui-ux/DESIGN-SYSTEM.md), [halaman](docs/ui-ux/PAGE-SPECIFICATION.md), [Next.js](docs/engineering/FRONTEND-RULES.md) |
| Akun | [Login](docs/security/AUTHENTICATION.md), [otorisasi](docs/security/AUTHORIZATION.md), [peran](docs/product/USER-ROLES.md), [privasi](docs/security/SECURITY-RULES.md) |
| API | [Kontrak](docs/api/API-SPECIFICATION.md), [integrasi](docs/api/INTEGRATIONS.md), [keamanan](docs/security/SECURITY-RULES.md) |
| Tes | [Skenario](docs/engineering/TESTING-RULES.md), [penerimaan](prd.md) |
| Deployment | [Environment](docs/deployment/ENVIRONMENT.md), [VPS](docs/deployment/DEPLOYMENT.md), [keamanan](SECURITY.md) |

## Eksekusi dan verifikasi

- Jalankan `npx bmad-method@7.1.0 status` dari root. Gunakan `$bmad` untuk memilih workflow di `.agents/skills/`. Konfigurasi di `_bmad/config.toml`, artefak di `_bmad-output/`, spesifikasi di `docs/`.
- Ikuti [Definition of Done](CONTRIBUTING.md). Periksa diff dan tautan, uji jalur normal dan gagal, jalankan lint, tipe dan tes bila tersedia. Perbarui dokumen terkait dan [Unreleased](CHANGELOG.md). Laporkan hasil lulus, gagal dan belum dijalankan.
- Jangan gunakan data pasien nyata untuk tes. Pisahkan checkpoint dari identitas. Ketersediaan harus diperiksa lagi dalam transaksi.
<!-- /bmad:context -->
