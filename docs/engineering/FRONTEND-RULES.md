# Next.js

Pada [demo lokal](../../frontend/README.md), gunakan data sintetis, filter dan pagination di browser. Simpan perubahan per tab dalam `sessionStorage`. Aturan integrasi di bawah berlaku ketika FastAPI tersedia.

Gunakan App Router, TypeScript dan dependensi [template](../../design.md) yang terkunci saat impor. Batasi komponen klien pada interaksi yang memerlukannya. Gunakan fetch ke FastAPI, tipe sesuai kontrak dan state lokal untuk formulir. Jangan cache bersama halaman privat, simpan identitas di localStorage atau kirim rahasia lewat NEXT_PUBLIC.

Gunakan pagination server, muat ulang data terdampak setelah mutasi dan tangani 409 tanpa menghapus input. Pertahankan lisensi MIT dan pemberitahuan hak cipta.
