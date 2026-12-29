# Kontrak HTTP usulan

JSON untuk admin. Kecuali login, semua rute `/api/` memerlukan sesi admin. Mutasi memakai proteksi CSRF. ID berupa UUID. Daftar menerima `page`, `limit` terbatas dan `q` bila relevan. Balasan daftar `{items,total}`. Detail mengikuti [kamus](../database/DATA-DICTIONARY.md) tanpa kunci, hash atau ciphertext.

| Metode dan rute | Masukan | Sukses |
| --- | --- | --- |
| POST /webhooks/fonnte | Event menurut [integrasi](INTEGRATIONS.md) | 200 setelah tersimpan atau duplikat |
| POST /api/session | login, password | 200 akun dan cookie |
| DELETE /api/session | Cookie aktif | 204 sesi dicabut |
| GET /api/overview | from, to tanggal lokal | 200 jumlah dokter, pasien, booking per hari dan status |
| GET, POST /api/specialties | Filter atau name | 200 daftar atau 201 spesialisasi |
| PATCH /api/specialties/{id} | name | 200 hasil |
| GET, POST /api/doctors | Filter atau name, specialty_id, profile | 200 daftar atau 201 dokter |
| PATCH /api/doctors/{id} | Kolom profil atau active | 200 hasil |
| GET /api/doctors/{id}/schedule | from, to | 200 pola, pengecualian, slot dan dampak |
| PUT /api/doctors/{id}/schedule | weekly, exceptions, preview | 200 booking terdampak, preview tidak menulis |
| GET /api/patients | Filter | 200 daftar tersamarkan |
| GET, PATCH /api/patients/{id} | ID atau koreksi tervalidasi dan versi | 200 detail dan riwayat |
| GET /api/bookings | code, status, date opsional | 200 daftar |
| GET, PATCH /api/bookings/{id} | ID atau status atau slot_id | 200 booking |
| GET /api/conversations | Filter | 200 daftar nomor tersamarkan |
| GET /api/conversations/{id}/messages | Halaman | 200 pesan tersaring |
| GET, PUT /api/settings | Kosong atau clinic_name, public_info, greeting | 200 pengaturan |

Galat `{code,message,request_id}` tanpa input mentah. Gunakan 401 untuk autentikasi gagal, 403 untuk izin, 404 untuk objek hilang, 409 untuk konflik, 422 untuk input invalid, 429 untuk pembatasan dan 503 saat penyimpanan tidak tersedia.
