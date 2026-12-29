# Integrasi K01–K10

**Menunggu verifikasi penyedia.** Cocokkan dengan [dokumentasi Fonnte](https://docs.fonnte.com/) dan [DeepSeek](https://api-docs.deepseek.com/) sebelum mengunci adapter.

- Fonnte masuk melalui HTTPS. Verifikasi asal sebelum mempercayai nomor. Petakan perangkat, ID event stabil, pengirim personal dan teks. Abaikan grup, pesan sendiri dan media tak didukung. Konfirmasi format payload, mekanisme autentikasi dan kunci deduplikasi pada akun uji. Jangan mengandalkan nomor di body sebagai autentikasi.
- Fonnte keluar menerima tujuan dan teks dari server. Simpan referensi provider jika tersedia. Bedakan diterima API dari terkirim. Ulangi kegagalan sementara yang jelas dengan jeda bertambah. Jika timeout setelah pengiriman, periksa status sebelum mengulang.
- DeepSeek Flash melalui `langchain-deepseek`. Validasi ID model dan dukungan tool calling pada akun uji. `get_doctors(specialty)`, `get_doctor_details(id)` dan `get_available_slots(doctor_id,date)` mengembalikan data publik. `check_booking` memakai kode yang diekstrak backend dan nomor dari event sah. Jangan menerima nomor pemesan dari model.
- LangGraph memakai `langgraph-checkpoint-postgres`. Simpan langkah, referensi draf, slot dan revisi. Muat ulang transaksi setelah restart. Batasi waktu respons, jumlah panggilan tool dan retry. Bila respons model tidak valid, minta klarifikasi tanpa mutasi.
