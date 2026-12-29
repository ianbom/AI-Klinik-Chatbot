# Konfigurasi target

Konfigurasi server tanpa nilai rahasia. Saat startup, validasi isian wajib dan hentikan layanan terkait bila tidak valid.

| Variabel | Pemakai |
| --- | --- |
| DATABASE_URL | Backend dan worker dengan hak minimum |
| ADMIN_LOGIN, ADMIN_PASSWORD | Inisialisasi satu akun admin |
| FONNTE_TOKEN (ditunda) | Pengiriman WhatsApp server |
| DEEPSEEK_API_KEY, DEEPSEEK_MODEL (ditunda) | Adapter DeepSeek Flash |
| DATA_ENCRYPTION_KEY, LOOKUP_KEY | Enkripsi nomor WhatsApp, draf dan pesan keluar serta pencarian nomor WhatsApp |
| APP_ORIGIN | Pemeriksaan asal browser |
| API_INTERNAL_URL | Server Next.js |

Sesuaikan autentikasi webhook dengan kemampuan Fonnte yang diverifikasi. Simpan rahasia di pengelola rahasia atau file terbatas milik layanan di luar repo. Pisahkan lingkungan uji dan produksi.
