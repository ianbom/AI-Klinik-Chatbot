# Kontrak dashboard

[OpenAPI lokal](http://127.0.0.1:8002/docs) memuat skema input. Next.js meneruskan `/api/` ke FastAPI. Semua rute selain login memerlukan cookie `clinic_session`. Mutasi memeriksa Origin. Selain login, mutasi juga memerlukan header `X-CSRF-Token` dari respons sesi. Masa berlaku sesi 12 jam.

| Metode dan rute | Masukan dan hasil |
| --- | --- |
| POST, GET, DELETE /api/session | Login dengan `login, password`, baca `email, csrf` atau logout 204 |
| GET /api/overview | `from, to` dalam WIB. Statistik, seri per minggu atau hari, dokter teratas dan enam booking terbaru |
| GET /api/activities | 50 tindakan admin terbaru |
| GET, POST /api/doctors | Filter `q, specialty` atau buat dokter dengan `name, specialty, profile, active` |
| GET, PATCH /api/doctors/{id} | Profil lengkap, sertakan `version` saat memperbarui |
| GET, PUT /api/doctors/{id}/schedule | Baca pola dan booking aktif. Kirim `version, slots, weekday` ISO atau `day`, serta `restore` untuk menghapus pengecualian. Pratinjau default. Simpan dengan `preview=false` dan daftar UUID `affected` dari pratinjau |
| GET /api/doctors/{id}/availability | `day` dan UUID booking `ignore` saat memindahkan. Hasil berupa jam HH:mm |
| GET, POST /api/patients | Filter `gender` atau simpan `name, nik, gender, birth_date, address`. Daftar hanya menyertakan empat digit terakhir NIK |
| GET, PATCH /api/patients/{id} | Detail dan histori. Kirim semua isian dan `version` untuk koreksi |
| GET /api/bookings | Filter `q, doctor, day, from, to, status` |
| POST /api/bookings | UUID `request_id` untuk satu konfirmasi, `doctor, day, hour, phone` dan salah satu dari UUID `patient` atau objek `new_patient`. Balasan 201 berisi `id, code` |
| GET /api/bookings/{key} | Detail berdasarkan UUID atau kode |
| PATCH /api/bookings/{id} | Kirim `status` akhir atau `doctor, day, hour` untuk pindah jadwal |
| GET /api/bookings/export | CSV seluruh baris sesuai filter booking |
| GET /api/conversations | Daftar nomor lengkap (+62) dan pesan terakhir |
| GET /api/conversations/{id}/messages | Riwayat lengkap termasuk informasi pasien dengan status notifikasi |
| GET, PUT /api/settings | `name, info, greeting, enabled`. GET juga memuat `worker, connected` |

ID menggunakan UUID. Tanggal menggunakan YYYY-MM-DD. Daftar berpaginasi memakai `page` mulai 1 dan `limit` sampai 100, dengan respons `items, total`. Untuk tabel admin gunakan `sort` sesuai kolom yang dapat diurutkan dan `desc=true` untuk urutan menurun. Pencarian nama atau NIK lengkap pasien serta nomor percakapan dikirim melalui `X-Search` dengan encodeURIComponent agar tidak masuk URL.

Galat mengembalikan `code, message, request_id`. 401 sesi tidak sah, 403 asal atau token tidak sah, 404 data hilang, 409 konflik, 422 input invalid, 429 batas login, 503 penyimpanan tidak tersedia.

## Webhook khusus port 8003

- `POST /webhooks/fonnte/{secret}` menerima JSON device, sender, message, inboxid dan timestamp. Respons 200 mengakui penerimaan atau pengabaian pesan.
- `POST /webhooks/fonnte/status/{secret}` menerima device, id dan status atau state.

Secret salah menghasilkan 404, perangkat salah 403, JSON rusak 400, payload di atas 64 KiB 413 dan lebih dari 40 pesan unik per menit per percakapan 429.
