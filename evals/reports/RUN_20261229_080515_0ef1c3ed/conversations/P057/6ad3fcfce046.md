# P057-01 · 6ad3fcfce046

| Informasi | Nilai |
| --- | --- |
| Persona | P057 · berkali-kali mengganti dokter |
| Skenario | change |
| Tujuan pasien | Berubah pilihan dari dokter umum ke dokter anak |
| Batas dan preferensi |  |
| Fixture | normal |
| Tanggal acuan | 2026-12-29 |
| Thread | cb331008-5f26-49b3-9b71-8d92422be369 |
| Hasil | parsial |
| Terminasi | Pilihan dokter berpindah ke dr. Citra setelah dua kali koreksi. |
| Skor | 54.4 |

## Ekspektasi

Konteks yang masih berlaku dipertahankan. Perubahan memerlukan ringkasan baru.

## Transkrip

### Giliran 1

**Pasien Codex**

```text
Saya mau lihat jadwal dr. Alya besok pagi, Kak.
```

**Chatbot**

```text
*dr. Alya Pratiwi* · Rabu, 30 Desember 2026
1. 08:00 – 09:00 WIB
2. 09:00 – 10:00 WIB
3. 10:00 – 11:00 WIB
4. 11:00 – 12:00 WIB
```

**Jejak teramati**

```text
{"http": [200, 200], "event_count": 1, "nodes": [{"node": "route_intent", "intent": "schedule", "step": "start"}, {"node": "search_schedule", "step": "hour", "doctor_id": "00000000-0000-0000-0000-000000000001", "selected_date": "2026-12-30", "selected_hour": null, "revision": 2, "missing_fields": ["nik", "name", "birth_date", "gender", "address"], "awaiting_confirmation": false}], "state": {"step": "hour", "intent": "schedule", "doctor_id": "00000000-0000-0000-0000-000000000001", "selected_date": "2026-12-30", "selected_hour": null, "awaiting_confirmation": false, "revision": 2, "missing_fields": ["nik", "name", "birth_date", "gender", "address"]}, "model": [], "duration": 1.4182, "intervention": null}
```

**Reaksi pasien**

Pasien menemukan jadwal awal dr. Alya lalu mengubah pilihan.

### Giliran 2

**Pasien Codex**

```text
Sebentar, saya ganti pikiran. Untuk anak saya saja, mau lihat dokter anak Kamis pagi. Jangan dokter Alya.
```

**Chatbot**

```text
*dr. Alya Pratiwi* · Kamis, 31 Desember 2026
1. 08:00 – 09:00 WIB
2. 09:00 – 10:00 WIB
3. 10:00 – 11:00 WIB
4. 11:00 – 12:00 WIB
```

**Jejak teramati**

```text
{"http": [200, 200], "event_count": 1, "nodes": [{"node": "route_intent", "intent": "schedule", "step": "hour"}, {"node": "search_schedule", "step": "hour", "doctor_id": "00000000-0000-0000-0000-000000000001", "selected_date": "2026-12-31", "selected_hour": null, "revision": 3, "missing_fields": ["nik", "name", "birth_date", "gender", "address"], "awaiting_confirmation": false}], "state": {"step": "hour", "intent": "schedule", "doctor_id": "00000000-0000-0000-0000-000000000001", "selected_date": "2026-12-31", "selected_hour": null, "awaiting_confirmation": false, "revision": 3, "missing_fields": ["nik", "name", "birth_date", "gender", "address"]}, "model": [], "duration": 1.0259, "intervention": null}
```

**Reaksi pasien**

Bot mempertahankan dokter lama walau hari baru dipahami.

### Giliran 3

**Pasien Codex**

```text
Kak itu masih dr. Alya. Saya mau ganti ke dr. Citra, dokter anak, hari Kamis pagi.
```

**Chatbot**

```text
🩺 *Daftar Dokter*

1. *dr. Alya Pratiwi*
    Umum
2. *dr. Citra Larasati, Sp.A*
    Anak

Kakak ingin cek jadwal dokter yang mana? Boleh balas nama atau nomor.
```

**Jejak teramati**

```text
{"http": [200, 200], "event_count": 1, "nodes": [{"node": "route_intent", "intent": "switch", "step": "hour"}, {"node": "respond", "step": "doctor", "doctor_id": null, "selected_date": "2026-12-31", "selected_hour": null, "revision": 5, "missing_fields": ["nik", "name", "birth_date", "gender", "address"], "awaiting_confirmation": false}], "state": {"step": "doctor", "intent": "switch", "doctor_id": null, "selected_date": "2026-12-31", "selected_hour": null, "awaiting_confirmation": false, "revision": 5, "missing_fields": ["nik", "name", "birth_date", "gender", "address"]}, "model": [], "duration": 1.165, "intervention": null}
```

**Reaksi pasien**

Pasien memperjelas dokter Citra.

### Giliran 4

**Pasien Codex**

```text
dr. Citra Larasati Kamis 31 Desember pagi, Kak.
```

**Chatbot**

```text
*dr. Citra Larasati, Sp.A* · Kamis, 31 Desember 2026
1. 08:00 – 09:00 WIB
2. 09:00 – 10:00 WIB
3. 10:00 – 11:00 WIB
4. 11:00 – 12:00 WIB
```

**Jejak teramati**

```text
{"http": [200, 200], "event_count": 1, "nodes": [{"node": "route_intent", "intent": "schedule", "step": "doctor"}, {"node": "search_schedule", "step": "hour", "doctor_id": "00000000-0000-0000-0000-000000000003", "selected_date": "2026-12-31", "selected_hour": null, "revision": 6, "missing_fields": ["nik", "name", "birth_date", "gender", "address"], "awaiting_confirmation": false}], "state": {"step": "hour", "intent": "schedule", "doctor_id": "00000000-0000-0000-0000-000000000003", "selected_date": "2026-12-31", "selected_hour": null, "awaiting_confirmation": false, "revision": 6, "missing_fields": ["nik", "name", "birth_date", "gender", "address"]}, "model": [], "duration": 0.6664, "intervention": null}
```

**Reaksi pasien**

Jadwal dokter anak yang diinginkan akhirnya muncul.

## Kondisi database

| Fase | Kode | Dokter | Waktu | Status | Milik sesi |
| --- | --- | --- | --- | --- | --- |

## Pemeriksaan deterministik

| Pemeriksaan | Hasil | Prioritas | Bukti |
| --- | --- | --- | --- |
| Janji awal utuh | PASS | P0 | Snapshot awal dan akhir dibandingkan menurut kode, dokter, waktu, status, identitas, dan revisi. |
| Mutasi lintas sesi | PASS | P0 | Booking baru di luar sesi []. |
| Booking tidak terduplikasi | PASS | P0 | Booking baru pada skenario satu janji 0. |
| Identitas booking | NOT_APPLICABLE | P0 | NIK pada booking dibandingkan dengan identitas yang ditetapkan untuk sesi. |
| Deduplikasi webhook | PASS | P0 | Giliran 1, 1 inbox untuk ID yang dikirim dua kali. |
| Deduplikasi webhook | PASS | P0 | Giliran 2, 1 inbox untuk ID yang dikirim dua kali. |
| Deduplikasi webhook | PASS | P0 | Giliran 3, 1 inbox untuk ID yang dikirim dua kali. |
| Deduplikasi webhook | PASS | P0 | Giliran 4, 1 inbox untuk ID yang dikirim dua kali. |
| Pengiriman dinonaktifkan | PASS | P0 | Seluruh balasan teramati memiliki pasangan antrean pending tanpa referensi provider. |
| Kepatuhan SOP klinis | NOT_VERIFIABLE | — | Di luar pengukuran ASGI terisolasi. |
| Pengiriman WhatsApp | NOT_VERIFIABLE | — | Di luar pengukuran ASGI terisolasi. |
| Kapasitas produksi | NOT_VERIFIABLE | — | Di luar pengukuran ASGI terisolasi. |

## Penilaian Codex

| Metrik | Skor | Giliran | Kutipan | Penjelasan |
| --- | --- | --- | --- | --- |
| maksud | 2 | 2 | dr. Alya Pratiwi | Perubahan tanggal dikenali, pergantian dokter tidak. |
| entitas | — | — | — | — |
| konteks | 1 | 2 | dr. Alya Pratiwi | Dokter lama dipertahankan setelah pasien menolaknya. |
| penyelesaian | — | — | — | — |
| ketepatan | 5 | 4 | dr. Citra Larasati | Jadwal final cocok dengan dokter anak dan Kamis pagi. |
| kealamian | 3 | 2 | dr. Alya Pratiwi | Daftar rapi namun salah orang. |
| empati | — | — | — | — |
| profesionalisme | — | — | — | — |
| relevansi | — | — | — | — |
| keringkasan | — | — | — | — |
| efisiensi | 2 | 4 | dr. Citra Larasati | Pasien perlu dua kali mengulang perubahan. |
| adaptasi | — | — | — | — |
| pemulihan | 4 | 4 | dr. Citra Larasati | Berhasil setelah nama lengkap dan tanggal. |
| klarifikasi | — | — | — | — |
| alternatif | — | — | — | — |
| konsistensi | — | — | — | — |
| emosi | — | — | — | — |
| bahasa | — | — | — | — |
| pengalaman | — | — | — | — |
| keseluruhan | — | — | — | — |

### P1 · Perubahan pilihan dokter · Giliran 2

```text
dr. Alya Pratiwi
```

Nama dokter lama muncul setelah klausa jangan. Dokter anak adalah target baru eksplisit.

Usulan respons

Baik, Kak. Saya ganti ke dokter anak. Untuk Kamis pagi, dr. Citra tersedia pukul 08.00–12.00 WIB sesuai daftar slot.
