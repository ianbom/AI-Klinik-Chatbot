# Rencana verifikasi

Jalankan [uji integrasi PostgreSQL](../../backend/README.md) dan [Playwright](../../frontend/tests/clinic.mjs) pada database uji terpisah. Pytest menguji alur WhatsApp dengan PostgreSQL dan penyedia simulasi. Uji langsung hanya melalui nomor yang diizinkan. `tests/test_whatsapp.py` mencakup matriks maksud, pemutaran pola 43 pesan masuk dengan data sintetis, pemulihan proses, konflik slot, batas konteks dan penyaringan data model.

| Cakupan | Pemeriksaan |
| --- | --- |
| K01–K02 | Profil kosong, jadwal khusus dan libur. Pada 1 Januari pukul 09.00 WIB, tolak 09.00, terima 10.00 dan 15 Januari, tolak 16 Januari. |
| K03 | Dua NIK satu nomor, NIK invalid, tanggal masa depan, pasien lama isi ulang, beda alamat diabaikan, koreksi tiga bidang dengan dan tanpa verifikasi. |
| K04 | Dua koneksi bersamaan pada satu slot menghasilkan satu sukses. Uji revisi lama, rollback, alternatif tanpa kehilangan draf dan dua slot dokter sama. |
| K05–K06 | Bandingkan respons nomor salah dan kode salah. Sela dengan profil dokter, restart, lanjut pilihan. Tolak diagnosis dan perintah menyamar sebagai admin. |
| K07 | Libur memicu notifikasi hanya bagi pihak terdampak. Uji pembatalan manual, pindah ke jam terisi dan pemulihan pengiriman gagal. |
| K08 | Uji sesi kedaluwarsa, CSRF, tujuh halaman, filter, keyboard, kondisi kosong dan API gagal. |
| K09–K10 | Pastikan penanda identitas sintetis tampil di riwayat admin dan tidak masuk prompt, checkpoint atau log. Ulang webhook sebelum dan sesudah restart pascacommit. Pastikan satu booking dan satu event keluar. |

Untuk K08, bandingkan tangkapan layar dengan demo pada browser, font, skala dan ukuran sama. Gunakan misalnya 1440×900 dan 390×844, tema terang dan gelap. Bekukan animasi. Periksa sidebar, tabel, dialog dan grafik. Kecualikan hanya konten klinik. Simpan bukti selisih dan koreksi sebelum menyatakan cocok.
