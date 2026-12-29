# Konfigurasi target

Konfigurasi server tanpa nilai rahasia. Saat startup, validasi isian wajib dan hentikan layanan terkait bila tidak valid.

| Variabel | Pemakai |
| --- | --- |
| DATABASE_URL | Backend dan worker dengan hak minimum |
| ADMIN_LOGIN, ADMIN_PASSWORD | Inisialisasi satu akun admin |
| FONNTE_TOKEN, FONNTE_DEVICE | Pengiriman WhatsApp server |
| FONNTE_WEBHOOK_SECRET | Secret URL acak minimal 32 karakter |
| CHATBOT_TEST_MODE, CHATBOT_ALLOWED_NUMBERS | Mode uji aktif secara bawaan, daftar nomor format 62 dipisah koma |
| DEEPSEEK_API_KEY, DEEPSEEK_MODEL | Adapter deepseek-flash |
| DATA_ENCRYPTION_KEY, LOOKUP_KEY | Enkripsi draf dan antrean, deduplikasi webhook, perlindungan CSRF |
| APP_ORIGIN | Pemeriksaan asal browser |
| API_INTERNAL_URL | Server Next.js |

Sesuaikan autentikasi webhook dengan kemampuan Fonnte yang diverifikasi. Simpan rahasia di pengelola rahasia atau file terbatas milik layanan di luar repo. Pisahkan lingkungan uji dan produksi.
