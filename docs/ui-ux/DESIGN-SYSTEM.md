# Sistem desain K08

Ambil token dari `src/app/globals.css` dan font dari layout OrbynAdmin pada commit yang sama. Pertahankan `--background`, `--foreground`, `--sidebar`, `--chart-*`, `--font-sans`, radius, bayangan, skala spasi dan breakpoint bawaan. Gunakan tema terang serta gelap default tanpa aksen tambahan.

Salin grid, jarak antarkartu dan tinggi grafik halaman sumber. Uji sidebar terbuka, terlipat dan tampilan seluler. Pastikan teks panjang tidak menutup tombol atau menggeser lebar halaman.

Gunakan shadcn/ui gaya Radix Nova untuk pilihan dan tanggal. `Select` menangani pilihan tunggal, termasuk bulan dan tahun. `Popover` dan `Calendar` menampilkan tanggal berbahasa Indonesia. Kirim tanggal kalender sebagai `YYYY-MM-DD` dengan batas hari klinik mengikuti WIB.
