# Integrasi K01–K10

[Petunjuk lokal](../../backend/README.md#whatsapp-lokal) · [Fonnte](https://docs.fonnte.com/) · [DeepSeek](https://api-docs.deepseek.com/)

Webhook memeriksa secret URL, perangkat dan pengirim personal. Kebocoran URL memungkinkan pemalsuan event. Matikan log URL dan inspeksi tunnel. Rotasi secret jika bocor. Deduplikasi memakai inboxid per perangkat dan pengirim. Jika kosong, gunakan waktu dan isi pesan. Tanpa timestamp, deduplikasi terbatas pada jendela 15 detik.

Webhook menyimpan teks lengkap di riwayat admin dalam transaksi yang sama dengan inbox. Untuk foto atau dokumen, simpan jenis dan caption, lalu minta pasien mengirim teks tanpa mengubah tahap booking. Worker tunggal memproses inbox berurutan. LangGraph memakai checkpoint PostgreSQL di skema langgraph. Draf terenkripsi menyimpan progres. DeepSeek Flash menerima potongan kata umum yang diizinkan dan ringkasan paling banyak enam giliran berupa maksud dan tahap. Nomor, identitas, kode booking dan isi draf diproses lokal. Model dapat memilih operasi baca atau merangkai respons sosial. Backend mengambil fakta dari PostgreSQL dan memvalidasi konfirmasi. Saat model tidak tersedia, aturan lokal tetap berjalan.

## Konteks percakapan

- Pertanyaan gabungan menampilkan dokter aktif, spesialisasi dan slot terdekat dalam rentang booking. Pencarian menggunakan kata utuh. Nama yang mirip perlu dikonfirmasi dengan maksimal dua kandidat.
- Draf menyimpan pilihan, klarifikasi dan status jeda. “Nanti dulu” menjeda tanpa menahan slot. “Lanjut” mengecek ketersediaan lagi. “Gajadi” menutup draf. Booking terkonfirmasi tetap menjadi wewenang admin.
- Bot membandingkan respons umum dengan tiga balasan terakhir. Pengulangan yang diminta pasien dan informasi wajib transaksi dapat tetap sama. Percakapan sosial tidak dihitung sebagai kegagalan verifikasi.

Pengiriman dimulai dari pending. Worker mencoba ulang kegagalan koneksi hingga empat percobaan. Jika pengiriman tidak pasti, status unknown memerlukan pemeriksaan manual sebelum pengiriman ulang. API menerima pesan dengan status accepted. Callback berdasarkan provider_ref memperbarui sent, delivered, read atau failed. Nomor di luar daftar uji mendapat status held.
