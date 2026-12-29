# Halaman admin K08

Rute tersedia di [demo frontend](../../frontend/README.md). Tab baru langsung mendapat sesi admin simulasi. Tombol Buat Booking di ringkasan dan daftar booking menyimulasikan pesanan masuk khusus untuk demo. Produksi tetap memerlukan autentikasi server.

| Halaman | Tindakan dan bukti sukses |
| --- | --- |
| /login | Masuk membuka ringkasan. Galat kredensial bersifat umum. |
| /dashboard | Pilih periode. Total pada grafik cocok dengan daftar terfilter. |
| /doctors | Tambah, edit dan nonaktifkan dokter. Isi spesialisasi langsung pada formulir dokter. |
| /schedule | Edit pola mingguan atau pengecualian. Tinjau dampak sebelum menyimpan dan tampilkan hasil notifikasi. |
| /patients | Cari pasien, buka riwayat, konfirmasi koreksi. Jika versi berubah, muat ulang. |
| /bookings | Cari kode, saring status, pindahkan atau ubah status. Tampilkan konflik tanpa melepas jam lama. |
| /conversations | Buka pesan tersamarkan per nomor. Tanpa kolom kirim. |
| /settings | Simpan nama, info publik dan salam chatbot. Jangan tampilkan token. |

Ikuti [aturan komponen](COMPONENT-RULES.md) untuk setiap kondisi halaman.
