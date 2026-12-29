# Reservasi klinik via WhatsApp

**Direncanakan** untuk satu cabang. Pasien perlu menemukan jadwal yang masih tersedia tanpa menunggu admin. Admin perlu mengelola perubahan tanpa kehilangan booking. Target utama adalah booking mandiri dengan bukti yang dapat diperiksa.

## Kebutuhan MVP

| ID | Sebagai pengguna | Kriteria penerimaan |
| --- | --- | --- |
| K01 | Pasien ingin mengenal dokter | Nama, spesialisasi dan profil berasal dari database. Jika kosong, bot menyatakan informasi tidak tersedia. |
| K02 | Pasien ingin memilih jam | Bot hanya menawarkan slot valid menurut [aturan jadwal](docs/product/BUSINESS-RULES.md), termasuk pengecualian. |
| K03 | Pemesan ingin mendaftarkan keluarga | Satu nomor bisa memasukkan dua NIK. Setiap booking meminta lima isian. Konfirmasi koreksi identitas tidak menggandakan pasien. |
| K04 | Pasien ingin memastikan pesanan | Setelah persetujuan, hanya satu pemesan menang saat berebut slot. Pemenang mendapat kode setelah commit. Yang lain dapat memilih ulang tanpa kehilangan draf. |
| K05 | Pemesan ingin memeriksa kode | Nomor pemesan melihat status. Nomor lain mendapat respons identik dengan kode tidak ditemukan. |
| K06 | Pasien ingin melanjutkan percakapan | Setelah interupsi atau restart, bot mengingat langkah terakhir. Jawaban berbahasa Indonesia dan terbatas pada administrasi. |
| K07 | Admin ingin menangani dokter libur | Pemesan terdampak diberi tahu otomatis. Status tetap sampai admin memindahkan atau membatalkan booking. |
| K08 | Admin ingin mengelola klinik | Satu akun dapat mengakses tujuh [halaman](docs/ui-ux/PAGE-SPECIFICATION.md). Data dan hasil filter sesuai API. |
| K09 | Pasien ingin identitasnya terlindungi | Isian mentah tidak masuk ke LLM, checkpoint, log atau riwayat chat. Data terlindungi tetap tersimpan setelah restart. |
| K10 | Admin ingin layanan andal | Webhook berulang menghasilkan paling banyak satu booking. Kegagalan pengiriman dapat ditelusuri dan dipulihkan. |

## Evaluasi dan urutan rilis

Ukur rasio draf yang menjadi booking, jumlah konflik slot, notifikasi gagal dan latensi respons persentil ke-95 tanpa identitas. Target integritas adalah nol booking aktif ganda dan nol pengungkapan lintas nomor. Ambang performa menunggu uji VPS.

1. Bangun jadwal dan transaksi PostgreSQL. Uji batas waktu serta persaingan slot.
2. Integrasikan FastAPI, LangGraph, DeepSeek dan Fonnte. Uji replay, interupsi dan privasi dengan data sintetis.
3. Hubungkan dashboard OrbynAdmin. Uji izin, perubahan jadwal, kesetaraan visual dan pemulihan VPS.

Risiko utama mencakup kebocoran identitas, reservasi ganda dan gangguan penyedia. Lihat [kontrol](docs/security/SECURITY-RULES.md) dan [cakupan](docs/product/FEATURE-LIST.md).
