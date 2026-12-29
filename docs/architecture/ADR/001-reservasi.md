# ADR 001 — Kendali reservasi

2026-12-29 · Diterima untuk K02, K04, K06 dan K10

Pasien dapat menyela percakapan dan dua nomor bisa memilih jam yang sama. LangGraph menyimpan langkah, PostgreSQL menentukan keberhasilan transaksi, FastAPI memvalidasi dan memberikan hasil ke bot.

SDK LLM langsung memerlukan pemulihan percakapan manual. Menyimpan kapasitas hanya di checkpoint tidak melindungi antarpercakapan. Konsekuensinya, pemulihan checkpoint harus membaca ulang status draf dan booking sebelum mengulang efek samping. Uji restart tepat setelah commit.
