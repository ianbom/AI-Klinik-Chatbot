# Dashboard admin klinik

Jalankan [FastAPI](../backend/README.md) di port 8002 dan gunakan Node.js 24 dengan npm dari folder `frontend/`.

```sh
npm ci
npm run dev
```

Buka [http://localhost:3000](http://localhost:3000). Gunakan `ADMIN_LOGIN` dan kata sandi awal `ADMIN_PASSWORD` dari `backend/.env`. Jangan salin rahasia backend ke environment Next.js. API diteruskan oleh Next.js melalui `/api/`. Alamat internal default `http://127.0.0.1:8002` dapat diganti dengan `API_INTERNAL_URL` sebelum startup atau build.

Data dan sesi tersimpan di PostgreSQL. Preferensi tema tetap lokal. Admin dapat membuat booking untuk pasien baru atau terdaftar. Kalender menggunakan WIB. Perubahan jadwal perlu ditinjau sebelum disimpan. Pengaturan menampilkan status worker dan Fonnte. Percakapan memuat ulang pesan dan status pengiriman setiap lima detik saat terlihat.

## Verifikasi

```sh
npm run lint
npx tsc --noEmit
npm run build
```

Untuk uji browser, jalankan Next.js di port 3000, lalu ikuti [prosedur database dan API uji](../backend/README.md). Pasang Chromium dengan `npx playwright install chromium` jika belum tersedia. Dari terminal lokal tepercaya jalankan perintah berikut.

```sh
node --env-file=../backend/.env tests/clinic.mjs
```

Playwright memeriksa nama database uji dan mengarahkan request API ke port 8012. Tes menulis data sintetis dan memeriksa hasil melalui antarmuka.

## Sumber

Adaptasi [OrbynAdmin 6c2796f7baf7330ca9f4e8260a92af59cb97070d](https://github.com/masondevx/orbynadmin/tree/6c2796f7baf7330ca9f4e8260a92af59cb97070d) dengan [lisensi MIT](LICENSE). Shell, tema, komponen UI, grafik dan tata letak Overview mengikuti sumber asli. Menu, isi, formulir dan tindakan disesuaikan untuk klinik.
