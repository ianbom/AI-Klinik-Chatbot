# Integritas K02–K05 dan K07–K10

Usulan materialisasi slot sesuai kebutuhan. Kunci baris dokter yang sama saat mengubah jadwal dan memesan. Cegah slot 60 menit bertumpang tindih dalam jadwal efektif. Validasi ulang aturan tanggal dan pengecualian meski baris slot sudah ada.

1. Dalam satu transaksi, kunci draf dan periksa pemesan serta revisi yang disetujui. Jika draf sudah berhasil, kembalikan booking yang sama.
2. Kunci dokter dan validasi slot. Cari pasien melalui `patient.nik` yang unik. Validasi tanggal lahir sebagai tanggal kalender yang tidak melebihi hari ini di WIB sebelum menyimpannya sebagai teks YYYY-MM-DD. Jika versi identitas berubah, minta konfirmasi ulang. Jangan menimpa data saat konflik insert.
3. Simpan pasien, booking dan pesan keluar. Indeks unik parsial pada `booking(slot_id) WHERE status = 'confirmed'` menjaga kapasitas. Jika bentrok, rollback seluruh transaksi dan tawarkan pilihan baru. Pertahankan draf sebelumnya.
4. Saat reschedule kunci dokter terkait dalam urutan ID tetap. Jika slot baru gagal, slot lama tetap dimiliki. Simpan perubahan jadwal, tanda terdampak dan antrean notifikasi dalam satu transaksi.

Versikan migrasi skema aplikasi dan checkpoint secara terpisah. Uji pada database kosong dan salinan sintetis sebelum rilis. Simpan draf, pasien dan chat tanpa TTL sesuai [retensi](../security/SECURITY-RULES.md).
