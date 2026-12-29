# Aturan reservasi

## K02 dan K04

Hitung hari kalender menurut Asia/Jakarta (WIB). Hari ini sampai H+14 inklusif berarti 15 tanggal. Jam mulai harus lebih besar dari waktu server. Setiap dokter memiliki slot mingguan 60 menit untuk satu pasien. Jadwal khusus menggantikan jadwal tanggal tersebut, libur mengosongkannya. Singkirkan jam yang sudah terisi. Larang tumpang tindih per dokter.

Pemilihan belum mengunci slot. Minta persetujuan atas ringkasan dokter, tanggal, jam dan pasien dengan NIK lengkap. Perubahan pilihan membatalkan persetujuan lama. Izinkan beberapa booking aktif per pasien dan dokter. Terbitkan kode unik setelah transaksi sukses.

## K03 dan K05

Selalu kumpulkan NIK berupa 16 digit, nama lengkap, tanggal lahir valid hingga hari ini, jenis kelamin dan alamat. Tolak isian kosong. Satu nomor pemesan dapat mewakili beberapa pasien. Nomor pemesan bukan bukti kepemilikan NIK.

Jika NIK sudah ada, bandingkan nama, tanggal lahir dan jenis kelamin. Abaikan beda alamat dan pertahankan alamat lama. Jika ada perbedaan lain, verifikasi kewenangan sebelum mengungkapkan data lama. Beri tahu bahwa NIK pernah dipakai, tampilkan hanya perbedaan kepada pihak terverifikasi dan tanyakan nilai yang benar per bidang. Simpan pilihan yang dikonfirmasi pada pasien yang sama. Jika verifikasi gagal, jangan buka atau ubah data. Minta kode booking lama milik pasien dan nomor pemesan yang sama.

Pencarian memakai kode dan nomor pengirim terverifikasi. Jika salah satu tidak cocok, jawab “Booking tidak ditemukan.” Jangan kembalikan NIK.

## K07

| Dari | Aksi | Hasil |
| --- | --- | --- |
| Draf | Persetujuan dan transaksi sukses | `confirmed` |
| `confirmed` | Admin pindah ke slot valid | `confirmed`, slot lama bebas |
| `confirmed` | Admin membatalkan | `cancelled`, slot dilepas |
| `confirmed` | Admin mencatat selesai atau absen | `completed` atau `no_show` |

Usulan status akhir tidak dapat diubah. Saat libur atau jam berubah, tandai booking aktif yang kehilangan slot untuk tindak lanjut dan kirim notifikasi ke pemesan masing-masing. Pertahankan status sampai admin memutuskan. Jangan menjanjikan jam baru sebelum admin menetapkannya.
