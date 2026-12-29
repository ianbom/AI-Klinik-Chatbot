# Rencana VPS tanpa Docker

Usulan Linux dengan systemd dan Nginx. Lihat [perintah backend](../../backend/README.md).

1. Siapkan pengguna layanan terpisah, PostgreSQL privat, Node.js dan Python sesuai lockfile. Batasi port publik ke HTTPS, pengalihan HTTP dan akses administrasi terbatas.
2. Siapkan [environment](ENVIRONMENT.md), backup terenkripsi di luar VPS dan uji restore terisolasi. Simpan kunci pemulihan terpisah.
3. Pasang dependensi terkunci, build Next.js dan uji migrasi aplikasi serta checkpoint pada staging. Tinjau kompatibilitas rilis lama.
4. Jalankan PostgreSQL, FastAPI, worker dan server Next.js sebagai layanan yang diawasi systemd. Arahkan Nginx ke webhook 8003 untuk `/webhooks/fonnte/` tanpa log akses dan sisanya ke Next.js dengan API internal 8002. Aktifkan TLS dan pembaruan sertifikat.
5. Uji login, koneksi DB, pemulihan checkpoint dan webhook sintetis sebelum menyambungkan perangkat. Pantau latensi, error, antrean tertunda, ruang disk dan usia backup.
6. Bila gagal, hentikan penulisan dan worker. Kembalikan rilis kompatibel. Jika perlu pemulihan data, restore ke instance terpisah, rekonsiliasi booking serta pesan sejak backup dan verifikasi sebelum mengalihkan trafik.
