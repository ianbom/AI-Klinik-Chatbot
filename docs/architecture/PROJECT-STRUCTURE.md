# Struktur

Saat ini `docs/` menyimpan spesifikasi, `.agents/skills/` berisi skill, `_bmad/` memuat konfigurasi dan skrip, `_bmad-output/` menampung hasil kerja. [README](../../README.md) memuat perintah yang tersedia.

Usulan satu repositori dengan `backend/` untuk FastAPI, worker, migrasi dan tes domain, serta `frontend/` untuk Next.js dan tes visual. Entrypoint aplikasi belum ada. Pisahkan handler webhook dari layanan reservasi agar tes transaksi tidak membutuhkan WhatsApp.
