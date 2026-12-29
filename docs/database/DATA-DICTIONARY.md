# Kamus data

Setiap tabel memakai `id uuid` PK otomatis. Semua kolom wajib kecuali bertanda ?. Akhiran `_id` adalah FK UUID ke tabel senama. Waktu absolut memakai `timestamptz`, jam lokal memakai `time` WIB. Tanpa default kecuali disebut. Indeks FK untuk pencarian dan indeks unik sesuai catatan.

| Tabel | Kolom dan tipe | Integritas |
| --- | --- | --- |
| doctor | specialty text, name text, profile text, active boolean default true, version int default 1 | Indeks specialty untuk filter spesialisasi |
| weekly_slot | doctor_id, weekday int, start_time time | Hari ISO 1–7, unik per dokter, hari, jam |
| exception_day | doctor_id, day date, closed boolean | Unik per dokter dan tanggal |
| special_slot | exception_day_id, start_time time | Unik per pengecualian dan jam |
| slot | doctor_id, starts_at timestamptz | Unik per dokter dan awal, akhir dihitung 60 menit |
| patient | nik text, name text, gender text, birth_date text, address text, version int default 1 | NIK unik 16 digit, tanggal lahir YYYY-MM-DD. Lima isian disimpan sebagai teks biasa. |
| conversation | phone text | Nomor WhatsApp lengkap dan unik, diawali 62 |
| draft | conversation_id, slot_id?, payload_cipher bytea, step text, revision int default 1, approved_revision int? | Payload berisi isian dan pilihan koreksi. Awal berupa objek kosong terenkripsi |
| booking | draft_id, patient_id, slot_id, code text, status text default confirmed, affected boolean default false, created_at timestamptz default now() | draft_id dan code masing-masing unik, empat status K07 |
| message | conversation_id, event_key text, direction text, text text, created_at timestamptz default now() | event_key unik, indeks percakapan dan waktu |
| inbox | conversation_id, media_type text?,  event_key text, payload_cipher bytea, state text, attempts int, created_at timestamptz | event_key unik, isi terenkripsi |
| delivery | booking_id?, conversation_id, event_key text, payload_cipher bytea, state text default pending, attempts int default 0, provider_ref text? unik, ready_at timestamptz, failure text? | event_key unik per tujuan dan kejadian, indeks state |
| admin | login text, password_hash text | Satu akun, login unik |
| session | admin_id, token_hash bytea, expires_at timestamptz | Hash unik |
| audit | admin_id, action text, target text, created_at timestamptz default now() | Tanpa isi identitas |
| settings | clinic_name text, public_info text, greeting text, chatbot_enabled boolean, worker_seen_at timestamptz?, device_connected boolean | Satu baris |

`settings` berdiri sendiri. Enkripsi draf dan salinan antrean memakai kunci terpisah dari DB. Nomor dan riwayat pesan admin dapat dibaca langsung melalui SQL.
