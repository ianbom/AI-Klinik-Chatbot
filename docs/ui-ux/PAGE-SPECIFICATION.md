# Halaman admin K08

Rute usulan. Semua halaman selain login memerlukan sesi admin.

| Halaman | Tindakan dan bukti sukses |
| --- | --- |
| /login | Masuk membuka ringkasan. Galat kredensial bersifat umum. |
| /dashboard | Pilih periode. Total pada grafik cocok dengan daftar terfilter. |
| /doctors | Tambah, edit dan nonaktifkan dokter. Kelola spesialisasi tanpa menghapus histori. |
| /schedule | Edit pola mingguan atau pengecualian. Tinjau dampak sebelum menyimpan dan tampilkan hasil notifikasi. |
| /patients | Cari pasien, buka riwayat, konfirmasi koreksi. Jika versi berubah, muat ulang. |
| /bookings | Cari kode, saring status, pindahkan atau ubah status. Tampilkan konflik tanpa melepas jam lama. |
| /conversations | Buka pesan tersamarkan per nomor. Tanpa kolom kirim. |
| /settings | Simpan nama, info publik dan salam chatbot. Jangan tampilkan token. |

Ikuti [aturan komponen](COMPONENT-RULES.md) untuk setiap kondisi halaman.
