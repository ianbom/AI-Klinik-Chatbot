# Inisialisasi BMAD untuk chatbot WhatsApp dan dashboard klinik

Untuk memulai sesi inisialisasi, kirim instruksi berikut dari root proyek.

> Baca INIT.md. Gunakan keputusan produk di bagian 1 dan batas pekerjaan di bagian 2. Jalankan bagian 3 sampai 12 mulai dari discovery.

## 1. Spesifikasi chatbot klinik

Klinik memiliki satu cabang dan dokter dengan beragam spesialisasi. Pasien menggunakan WhatsApp dalam bahasa Indonesia untuk mencari dokter, memeriksa jadwal, memesan konsultasi, dan mengecek kode order (kode booking). Satu admin mengelola operasional melalui dashboard web.

### Alur pasien

1. Pasien menanyakan profil dokter, spesialisasi atau jadwal. Tampilkan informasi dari database dan tawarkan hanya slot yang tersedia.
2. Pasien memilih dokter, tanggal dan jam. Jika pasien menyela dengan pertanyaan lain, pertahankan pilihan agar pemesanan bisa dilanjutkan.
3. Minta NIK, nama lengkap, tanggal lahir, jenis kelamin dan alamat setiap kali booking, termasuk untuk pasien lama. Satu nomor WhatsApp dapat memesan untuk beberapa orang. NIK unik per pasien. Jangan membuka atau menimpa data pasien lama hanya berdasarkan kecocokan NIK.
4. Tampilkan ringkasan dengan NIK tersamarkan. Minta persetujuan eksplisit. Pilihan slot belum menjamin ketersediaan.
5. Setelah pasien setuju, validasi ulang dan simpan booking secara atomik. Kirim kode booking unik setelah transaksi berhasil. Status langsung `confirmed` tanpa persetujuan admin. Jika slot sudah terisi, tawarkan alternatif tanpa mengulang pengisian data.
6. Saat pasien mengecek kode, cocokkan kode dan nomor WhatsApp pengirim dengan nomor pemesan. Gunakan respons yang sama untuk kode tidak ditemukan dan nomor yang tidak berhak.

### Jadwal dan operasional

- Jadwal rutin mingguan per dokter dengan pengecualian tanggal untuk libur atau perubahan jam praktik. Pengecualian berlaku sebelum menghitung ketersediaan.
- Tiap slot berdurasi 60 menit untuk satu pasien per dokter. Booking dibuka mulai hari ini hingga H+14 inklusif menurut waktu lokal klinik. Jam mulai harus masih di masa depan.
- Pasien boleh memiliki beberapa booking aktif, termasuk untuk dokter yang sama pada slot berbeda.
- Hanya admin yang dapat membatalkan, menjadwalkan ulang dan memperbarui status. Status yang tersedia ialah `confirmed`, `completed`, `cancelled` dan `no_show`.
- Jika admin mengubah jadwal atau meliburkan dokter, identifikasi booking terdampak dan kirim pemberitahuan WhatsApp otomatis ke nomor pemesan masing-masing. Catat kegagalan pengiriman agar dapat dicoba ulang.
- Chatbot hanya melayani administrasi. Di luar cakupan rilis pertama adalah konsultasi medis, pembayaran atau DP, reminder rutin, pengambilalihan chat oleh admin, serta pembatalan atau penjadwalan ulang melalui chatbot.

### Backend dan integrasi

| Komponen | Tanggung jawab |
| --- | --- |
| Fonnte API | Meneruskan pesan WhatsApp ke webhook FastAPI dan mengirim balasan serta notifikasi perubahan jadwal. |
| FastAPI | Menangani autentikasi admin, API dashboard, verifikasi webhook, validasi data, hak akses dan transaksi booking. Cegah pemrosesan ganda saat webhook dikirim ulang. |
| LangGraph (`langgraph`) | Mengatur percabangan percakapan, interupsi, pengisian data dan konfirmasi. Simpan checkpoint per percakapan WhatsApp di PostgreSQL dengan `langgraph-checkpoint-postgres` agar alur dapat dilanjutkan setelah restart. |
| LangChain Core (`langchain-core`) | Mendefinisikan pesan, prompt dan skema tool untuk pencarian dokter, jadwal dan pengecekan booking melalui layanan FastAPI. |
| DeepSeek Flash API (`langchain-deepseek`) | Memahami maksud pasien dan menyusun jawaban bahasa Indonesia berdasarkan hasil tool. Backend memeriksa persetujuan dan menentukan keberhasilan booking. |
| PostgreSQL | Menyimpan dokter, spesialisasi, jadwal, pengecualian, pasien, booking, riwayat percakapan dan checkpoint. Gunakan constraint database untuk mencegah dua booking aktif pada slot dokter yang sama. |
| VPS tanpa Docker | Dokumentasikan cara menjalankan FastAPI, Next.js dan PostgreSQL, konfigurasi HTTPS untuk webhook, pengelolaan rahasia, backup dan pemulihan. |

Pisahkan riwayat percakapan dari data identitas pasien. Tangani isian pribadi di backend dan gunakan referensi draf di state LangGraph. Samarkan data sensitif sebelum pesan masuk ke model, riwayat chat, checkpoint, log atau tracing. Batasi akses data pasien melalui autentikasi dan otorisasi server.

### Dashboard admin Next.js

Gunakan kode sumber [masondevx/orbynadmin](https://github.com/masondevx/orbynadmin) sebagai template Next.js dengan TypeScript, Tailwind CSS dan shadcn/ui. Pertahankan pemberitahuan hak cipta dan lisensi MIT. Catat commit template yang dipakai saat implementasi.

**Desain harus sama persis dengan [demo OrbynAdmin](https://orbynadmin.vercel.app/)**. Gunakan [Overview di /dashboard](https://orbynadmin.vercel.app/dashboard) sebagai acuan halaman utama. Pertahankan komponen asli, sidebar, header, grid, urutan kartu, grafik, tabel, ikon, tipografi, warna, jarak, radius, bayangan, tema terang dan gelap, interaksi serta perilaku responsif. Sesuaikan label, isi, menu dan tindakan dengan kebutuhan klinik. Gunakan pola halaman bawaan untuk modul lain.

| Halaman | Fungsi admin |
| --- | --- |
| Ringkasan | Memantau statistik dokter, pasien, grafik booking dan distribusi status. |
| Dokter | Mengelola profil dokter dan spesialisasi. |
| Jadwal | Mengatur slot mingguan, libur dan perubahan jadwal serta melihat booking terdampak. |
| Pasien | Mengelola identitas dan melihat riwayat kunjungan. |
| Booking | Mencari kode, melihat detail, mengubah status dan menjadwalkan ulang. |
| Percakapan | Membaca riwayat WhatsApp per nomor tanpa mengambil alih chat. |
| Pengaturan | Mengelola informasi klinik dan konfigurasi chatbot. |

Gunakan data dari FastAPI untuk menggantikan data demo. Sediakan login untuk satu admin. Jangan aktifkan modul demo yang tidak terkait dengan klinik.

### Keputusan lanjutan

- Gunakan WIB (`Asia/Jakarta`). Saat dokter libur, admin memilih jadwal pengganti atau membatalkan secara manual setelah pemberitahuan.
- Jika NIK pernah dipakai dan nama, tanggal lahir atau jenis kelamin berbeda, verifikasi hak akses sebelum memperlihatkan perbedaan. Tanyakan mana yang benar dan perbarui sesuai konfirmasi pasien. Abaikan perbedaan alamat.
- Simpan draf, riwayat percakapan dan data pasien tanpa batas waktu. Jangan hapus otomatis.

## 2. Tujuan dan batas pekerjaan

Siapkan BMAD dan dokumentasi proyek langsung di repository aktif. Gunakan bahasa Indonesia dan istilah teknis standar. Hasilnya harus membantu developer dan agen AI memahami produk, merencanakan implementasi, serta memeriksa perubahan.

Batasi perubahan pada konfigurasi BMAD, skill terkait, dan dokumentasi. Jangan implementasikan fitur, menjalankan migrasi, mengubah data produksi, melakukan commit, atau push. Pertahankan pekerjaan pengguna. Jika dokumen sudah ada, perbarui bagian relevan tanpa menimpa keputusan lain.

## 3. Discovery

1. Baca instruksi repo, dokumentasi, manifest, lockfile, dan kode yang tersedia. Tentukan apakah proyek masih kosong atau sudah berjalan.
2. Ringkas tujuan, alur utama pengguna, peran, izin, data, integrasi, dan risiko. Bedakan kondisi aktual dari target.
3. Gunakan bagian 1 sebagai acuan. Pisahkan keputusan terkonfirmasi, usulan, asumsi, pertanyaan terbuka dan hal di luar cakupan. Jangan menanyakan ulang keputusan yang sudah jelas.
4. Ajukan pertanyaan penting secara bertahap. Sertakan rekomendasi, alasan, dan konsekuensi pilihan. Dahulukan keputusan yang mengubah cakupan, biaya, keamanan, atau model data.
5. Lanjutkan pekerjaan yang tidak bergantung pada jawaban. Jangan menganggap usulan sudah disetujui.

## 4. Instalasi dan konfigurasi BMAD

Periksa instalasi lokal dan versi terkunci. Pertahankan instalasi yang kompatibel. Untuk proyek baru gunakan [BMAD-METHOD resmi](https://github.com/bmad-code-org/BMAD-METHOD) versi 7.1.0 sebagai acuan, kecuali versi lain telah disepakati.

Jalankan dari root proyek baru jika BMAD belum terpasang.

```sh
npx bmad-method@7.1.0 install
```

Pilih Codex, BMad Core Tools, dan BMad Method. Konfigurasikan nama proyek, bahasa Indonesia, serta lokasi artefak kerja di `_bmad-output/`. Verifikasi dengan versi yang terpasang.

```sh
npx bmad-method@7.1.0 status
```

Periksa hasil installer di `.agents/skills/`, `_bmad/config.toml`, dan `skills-lock.json`. Gunakan struktur sesuai versi aktual. Jangan membuat lockfile atau hasil instalasi tiruan. Jika instalasi terhambat, catat penyebab dan lanjutkan dokumentasi yang bisa dikerjakan.

## 5. Struktur dokumentasi

Gunakan struktur berikut sebagai acuan. Sertakan desain dashboard admin. Catat bagian yang dilewati beserta alasannya.

```text
project/
├── AGENTS.md
├── README.md
├── CONTRIBUTING.md
├── SECURITY.md
├── CHANGELOG.md
├── prd.md
├── design.md
├── skills-lock.json
├── .agents/skills/
├── _bmad/
│   └── config.toml
├── _bmad-output/
└── docs/
    ├── README.md
    ├── architecture.md
    ├── product/
    │   ├── BUSINESS-RULES.md
    │   ├── USER-ROLES.md
    │   └── FEATURE-LIST.md
    ├── architecture/
    │   ├── SYSTEM-FLOW.md
    │   ├── PROJECT-STRUCTURE.md
    │   └── ADR/
    ├── database/
    │   ├── ERD.md
    │   ├── DATA-DICTIONARY.md
    │   └── DATABASE-RULES.md
    ├── engineering/
    │   ├── BACKEND-RULES.md
    │   ├── FRONTEND-RULES.md
    │   ├── CODING-STANDARDS.md
    │   └── TESTING-RULES.md
    ├── security/
    │   ├── AUTHENTICATION.md
    │   ├── AUTHORIZATION.md
    │   └── SECURITY-RULES.md
    ├── ui-ux/
    │   ├── DESIGN-SYSTEM.md
    │   ├── PAGE-SPECIFICATION.md
    │   ├── COMPONENT-RULES.md
    │   └── admin/
    │       └── DESIGN.md
    ├── api/
    │   ├── API-SPECIFICATION.md
    │   └── INTEGRATIONS.md
    └── deployment/
        ├── ENVIRONMENT.md
        └── DEPLOYMENT.md
```

## 6. Isi minimum tiap dokumen


| Dokumen atau area      | Isi yang diperlukan                                                                                                                                                                                                                                                 |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `README.md`            | Tujuan, fitur, stack, prasyarat, instalasi, environment, database, development, testing, build, struktur proyek, tautan dokumentasi dan BMAD. Cantumkan hanya perintah yang didukung proyek.                                                                        |
| `docs/README.md`       | Indeks dokumen menurut tugas dengan tautan relatif dan ringkasan fungsi tiap dokumen.                                                                                                                                                                               |
| `prd.md`               | Masalah, visi, tujuan bisnis, persona, perjalanan pengguna, kebutuhan fungsional dan nonfungsional, prioritas MVP, batas cakupan, metrik, risiko, dependensi, dan roadmap. Beri ID unik, user story, dan kriteria penerimaan yang dapat diuji untuk tiap kebutuhan. |
| `docs/product/`        | Daftar fitur dan ID kebutuhan terkait, matriks peran dan izin, aturan bisnis, validasi, transisi status, pengecualian, serta kondisi gagal.                                                                                                                         |
| `docs/architecture.md` | Arsitektur, tanggung jawab modul, siklus request, aliran data, penanganan error, integrasi, cache dan antrean jika relevan.                                                                                                                                         |
| `docs/architecture/`   | Alur sistem dengan Mermaid, struktur direktori, serta ADR untuk keputusan penting beserta alternatif dan konsekuensinya.                                                                                                                                            |
| `docs/database/`       | ERD Mermaid, relasi, tabel, kolom, tipe, nullability, default, kunci, indeks, constraint, integritas, transaksi, migrasi, dan retensi.                                                                                                                              |
| `design.md`            | Arah visual, identitas merek, hierarki informasi, prinsip interaksi, dan referensi yang disetujui.                                                                                                                                                                  |
| `docs/ui-ux/`          | Warna, tipografi, jarak, grid, komponen, aksesibilitas, navigasi keyboard, perilaku responsif dan spesifikasi halaman. Sertakan kondisi memuat, kosong, gagal, dan berhasil. Petakan halaman admin ke komponen OrbynAdmin.                                                 |
| `docs/engineering/`    | Konvensi backend dan frontend, penamaan, pembagian tanggung jawab, validasi, state, tipe, dependensi, performa, strategi pengujian dan perintah verifikasi.                                                                                                         |
| `docs/security/`       | Autentikasi, sesi, kata sandi, otorisasi server, kepemilikan data, validasi input, CSRF, XSS, SQL injection, pembatasan request, unggahan, API, rahasia, privasi, audit dan pengujian sesuai risiko OWASP.                                                          |
| `SECURITY.md`          | Cakupan kebijakan dan prosedur pelaporan kerentanan secara privat. Tandai kanal yang belum disepakati. Jangan mengarang alamat kontak.                                                                                                                              |
| `CONTRIBUTING.md`      | Alur kontribusi, branch, commit, pull request, checklist review, pengujian, dokumentasi dan Definition of Done.                                                                                                                                                     |
| `CHANGELOG.md`         | Gunakan Keep a Changelog dengan bagian Unreleased dan kategori Added, Changed, Deprecated, Removed, Fixed, Security sesuai kebutuhan. Catat tanggal, area, perubahan, alasan dan hasil verifikasi.                                                                  |
| `docs/api/`            | Endpoint, metode HTTP, skema request dan response, autentikasi, izin, error dan kontrak integrasi pihak ketiga.                                                                                                                                                     |
| `docs/deployment/`     | Nama variabel environment tanpa nilai rahasia, prosedur deployment, pemeriksaan layanan, backup, pemulihan dan rollback.                                                                                                                                            |


## 7. Kepemilikan aturan

Gunakan satu dokumen utama untuk setiap keputusan sesuai tabel bagian 6. Dokumen lain cukup menautkan aturan terkait. Simpan artefak kerja BMAD di `_bmad-output/`. Setelah keputusan disepakati, perbarui dokumen utama dan tautkan ID kebutuhan yang sesuai.

Jika dua sumber bertentangan, catat kedua rujukan, dampak, dan keputusan yang dibutuhkan. Jangan menetapkan salah satunya sebagai aturan final tanpa dasar.

## 8. Panduan agen dalam AGENTS.md

Gunakan `$bmad-project-context` untuk membuat atau memperbarui panduan ringkas. Cantumkan identitas proyek, stack dan versi, entrypoint, struktur direktori, batas implementasi, perintah yang tersedia, cara menggunakan BMAD, dan Definition of Done.

Buat tabel dengan tautan relatif ke file yang benar-benar ada. Gunakan pemetaan berikut.

| Tugas           | Referensi                                                   |
| --------------- | ----------------------------------------------------------- |
| Fitur           | PRD, aturan bisnis, arsitektur                              |
| Database        | ERD, kamus data, aturan database                            |
| Backend         | Arsitektur, aturan backend, standar kode                    |
| Frontend dan UI | Desain, sistem desain, spesifikasi halaman, aturan frontend |
| Akun dan izin   | Autentikasi, otorisasi, matriks peran, aturan keamanan      |
| API             | Spesifikasi API, integrasi, keamanan                        |
| Pengujian       | Aturan testing, kriteria penerimaan                         |
| Deployment      | Environment, deployment, keamanan                           |

Masukkan aturan kerja berikut untuk sesi pengembangan berikutnya.

1. Sebelum mengubah kode, baca acuan terkait, periksa implementasi, nyatakan asumsi penting, tentukan dampak dan kriteria keberhasilan.
2. Pilih solusi paling sederhana yang memenuhi kebutuhan. Utamakan fasilitas framework dan komponen yang tersedia. Batasi perubahan pada tugas. Pertahankan validasi, keamanan, aksesibilitas, dan pekerjaan pengguna.
3. Jangan menambah dependensi tanpa kebutuhan jelas. Minta izin sebelum tindakan destruktif, perubahan produksi, commit, atau push jika belum diotorisasi.
4. Sesudah perubahan, uji alur normal dan kondisi gagal. Jalankan lint, pemeriksaan tipe, serta tes yang relevan jika tersedia. Periksa diff dan tautan.
5. Perbarui dokumen pemilik aturan yang berubah dan catat perubahan di Unreleased. Laporkan pemeriksaan yang lulus, gagal, dan belum dijalankan.

## 9. Pemilihan skill

Panggil `$bmad` untuk memeriksa workflow yang tersedia. Pilih skill sesuai tugas dan ikuti ketentuan sesi setiap skill.


| Kebutuhan                                      | Skill                                                            |
| ---------------------------------------------- | ---------------------------------------------------------------- |
| Discovery dan riset repo                       | `$bmad-agent-analyst`, `$bmad-brainstorming`, `$bmad-deep-recon` |
| PRD dan prioritas                              | `$bmad-agent-pm`                                                 |
| Arsitektur dan data                            | `$bmad-agent-architect`                                          |
| Desain dan pengalaman pengguna                 | `$bmad-agent-ux-designer`                                        |
| Backlog dan user story                         | `$bmad-agent-po`                                                 |
| Panduan agen                                   | `$bmad-project-context`                                          |
| Review dokumen                                 | `$bmad-review`                                                   |
| Implementasi pada sesi berikutnya              | `$bmad-build`                                                    |
| Review kode dan pengujian setelah implementasi | `$bmad-code-review`, `$bmad-qa-generate-e2e-tests`               |
| Evaluasi setelah epic selesai                  | `$bmad-retrospective`                                            |


Jika tersedia dan relevan, gunakan `$documentation-and-adrs`, `$security-and-hardening`, `$api-and-interface-design`, `$domain-modeling`, `$code-review-and-quality`, atau skill framework proyek. Jangan menganggap skill tambahan terpasang bersama BMAD.

## 10. Standar kualitas

Gunakan contoh spesifik proyek, tautan Markdown relatif, tabel untuk pemetaan, dan Mermaid untuk alur kompleks. Hindari konten generik dan placeholder tanpa penjelasan pada dokumen hasil.

Tandai status kebutuhan sebagai **Menunggu keputusan**, **Direncanakan**, **Diimplementasikan**, atau **Terverifikasi**. Cantumkan bukti kode untuk implementasi dan hasil pemeriksaan untuk verifikasi. Pada proyek kosong, pisahkan rancangan dari kondisi aktual.

Masukkan skenario berikut ke kriteria penerimaan dan rencana pengujian. Jalankan saat implementasi tersedia.

- **Jadwal** — Terima slot mendatang hari ini dan H+14. Tolak slot yang sudah mulai, H+15, tanggal libur dan jam lama setelah perubahan jadwal.
- **Booking** — Dua pemesan berebut slot yang sama menghasilkan satu booking aktif. Pengulangan webhook konfirmasi tidak menghasilkan booking baru. Kegagalan transaksi tidak menghasilkan pesan sukses.
- **Identitas** — Uji dua pasien dari satu nomor, pengisian ulang NIK lama tanpa duplikasi pasien, serta penolakan akses kode dari nomor lain.
- **Percakapan** — Uji interupsi, restart di tengah booking, isolasi antar nomor dan penolakan konsultasi medis. Pastikan data identitas mentah tidak muncul di input model atau checkpoint.
- **Notifikasi** — Uji perubahan jadwal dan hari libur. Hanya pemesan terdampak menerima pesan. Kegagalan pengiriman dapat dipulihkan tanpa membuat booking baru.
- **Dashboard** — Bandingkan tangkapan layar dengan demo OrbynAdmin pada ukuran layar desktop dan seluler yang sama, dalam tema terang dan gelap. Periksa juga sidebar, dialog dan tabel. Catat dan perbaiki selisih visual di luar penyesuaian konten klinik.

## 11. Urutan pengerjaan dan pemeriksaan

1. **Discovery** — Konfirmasi pemahaman produk dan daftar keputusan terbuka.
2. **BMAD** — Periksa status kedua modul, konfigurasi, versi dan tujuan keluaran.
3. **Produk** — Cocokkan fitur MVP dengan ID kebutuhan, aturan bisnis, peran dan kriteria penerimaan.
4. **Arsitektur** — Telusuri alur utama dari pengguna hingga penyimpanan data. Cocokkan ERD dengan kamus data.
5. **UI/UX** — Cocokkan halaman, izin, interaksi dan kondisi gagal dengan alur pengguna.
6. **Engineering dan keamanan** — Periksa cakupan validasi, kontrol akses, penanganan error, serta rencana pengujian.
7. **Dokumen repository** — Periksa README, indeks, kontribusi, keamanan dan changelog terhadap kondisi repo.
8. **Konteks proyek** — Pastikan AGENTS.md menunjuk ke dokumen yang benar untuk setiap jenis tugas.
9. **Review akhir** — Periksa tautan lokal, konsistensi istilah dan keputusan, file yang berubah, serta kemungkinan kredensial tersalin.

## 12. Kriteria selesai dan laporan

Pastikan konfigurasi BMAD terverifikasi, semua dokumen relevan tersimpan, tautan internal valid, keputusan terbuka ditandai, dan perubahan tercatat di Unreleased. Pastikan tidak ada fitur aplikasi yang ikut diimplementasikan.

Laporkan struktur file yang dibuat atau diperbarui, skill yang benar-benar digunakan, status BMAD, keputusan utama, pertanyaan tersisa, hasil pemeriksaan, serta rekomendasi implementasi pertama. Jika ada hambatan, sebutkan bagian yang belum selesai dan penyebabnya.

Mulai dari bagian 3 setelah membaca deskripsi dan batas pekerjaan. Akhiri sesi inisialisasi setelah laporan.

---

## Prompt terpisah untuk sesi lanjutan

Gunakan satu prompt sesuai kebutuhan setelah inisialisasi selesai.

### Memulai sesi

```text
$bmad
Baca AGENTS.md dan periksa status proyek. Baca dokumentasi yang
relevan untuk tugas berikut. Ikuti Definition of Done proyek.

Tugas saya adalah [jelaskan tugas].
```

### Menambahkan fitur

```text
Saya ingin menambahkan [nama dan deskripsi fitur].
Analisis dampaknya terhadap PRD, aturan bisnis, database,
arsitektur, UI/UX, dan keamanan. Gunakan workflow BMAD yang
relevan. Perbarui dokumen terkait dan kriteria penerimaan
sebelum implementasi.
```

### Audit proyek

```text
$bmad-review
Bandingkan implementasi dengan AGENTS.md, prd.md, design.md,
dan docs/. Laporkan penyimpangan, dokumen kedaluwarsa,
kontradiksi, dan kebutuhan yang belum diimplementasikan.
Urutkan menurut prioritas dan sertakan bukti lokasi file.
Jangan mengubah kode.
```

