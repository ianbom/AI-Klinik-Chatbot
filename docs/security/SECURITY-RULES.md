# Privasi dan keamanan K09

Identitas pasien, `conversation.phone` dan `message.text` disimpan sebagai teks biasa. Siapa pun dengan akses baca tabel dapat melihat NIK dan identitas lengkap. Batasi hak baca, samarkan daftar pasien, hindari pencatatan parameter SQL dan enkripsi backup.

Simpan draf, chat lengkap dan data pasien tanpa penghapusan otomatis sesuai keputusan klinik. Kedaluwarsa sesi dan validitas slot tetap berlaku. Sebelum produksi, tinjau dasar retensi, hak subjek data, pemberitahuan privasi dan perlindungan backup sesuai ketentuan yang berlaku.

Tangkap identitas melalui handler khusus, termasuk bila dikirim di luar urutan. Teruskan hanya bidang administratif yang diizinkan. Bila pemisahan meragukan, minta ulang tanpa meneruskan pesan mentah. Lindungi identitas saat transit dan saat tersimpan. Pisahkan kunci, rotasi dengan prosedur pemulihan dan batasi akses operator.

Gunakan parameter SQL, encoding keluaran, batas ukuran payload, pembatasan request dan validasi skema. Jangan render HTML chat atau unduh lampiran. Simpan jenis dan caption saja. Rahasia hanya di server. Nonaktifkan logging body dan tracing sensitif. Uji akses lintas objek, XSS tersimpan, CSRF, replay dan injeksi instruksi sebelum rilis.
