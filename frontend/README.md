# Dashboard demo klinik

Gunakan Node.js 24 dan npm. Jalankan dari folder ini.

```sh
npm ci
npm run dev
```

Buka [dashboard](http://localhost:3000/dashboard). Tab baru langsung masuk. Setelah keluar, gunakan `admin@klinik.demo` dan kata sandi `demo123`. Login hanya simulasi di browser.

**Gunakan data sintetis saja.** Data klinik dan status login berada di `sessionStorage` per tab. Refresh mempertahankan perubahan. Buka Pengaturan, pilih Data demo lalu Reset data demo untuk memulihkan 12 dokter, 100 pasien, 250 booking dan 30 percakapan. Preferensi tema tersimpan terpisah.

## Mencoba alur

1. Klik Buat Booking. Pilih dokter, tanggal dan jam WIB. Masukkan nomor contoh, misalnya `080000000000`, lalu pilih pasien atau isi data contoh baru.
2. Tinjau ringkasan, konfirmasi dan cari kodenya pada halaman Booking. Ekspor CSV mengikuti filter aktif.
3. Pada Jadwal, pilih dokter serta tanggal booking tersebut. Tandai libur dan tinjau dampaknya. Lihat pesan simulasi di Percakapan. Admin dapat memindahkan atau membatalkan booking melalui Detail.

Demo tidak menghubungi FastAPI, PostgreSQL, Fonnte atau DeepSeek. Perubahan jadwal, validasi dan notifikasi berjalan lokal. Tidak ada jaminan konsistensi antar-tab. Nonaktifkan dokter setelah semua booking aktifnya ditangani.

## Pemeriksaan

Jalankan perintah berikut dari terminal kedua selama server demo aktif. Gunakan `DEMO_URL` bila alamat server berbeda. Pasang Chromium dengan `npx playwright install chromium` jika belum tersedia.

```sh
npm run lint
npx tsc --noEmit
npm run build
node tests/demo.mjs
```

Playwright membuka konteks browser terpisah. Pengujian meliputi pembuatan dan pemindahan booking, validasi, dampak jadwal, ekspor, login, reset dan tampilan seluler.

## Sumber

Adaptasi [OrbynAdmin 6c2796f7baf7330ca9f4e8260a92af59cb97070d](https://github.com/masondevx/orbynadmin/tree/6c2796f7baf7330ca9f4e8260a92af59cb97070d) dengan [lisensi MIT](LICENSE). Shell, tema, komponen UI, grafik dan tata letak Overview mengikuti sumber asli. Menu, isi, formulir dan tindakan disesuaikan untuk klinik.
