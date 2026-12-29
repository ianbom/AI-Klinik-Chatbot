# Pemetaan Overview

Sumber `src/app/(app)/dashboard/page.tsx` dan `src/components/app-sidebar.tsx` dari [template](https://github.com/masondevx/orbynadmin). Pertahankan urutan elemen pada sumber.

| Komponen | Isi klinik |
| --- | --- |
| PageHeader | Ringkasan dan tindakan operasional |
| StatCard | Dokter, pasien, booking dan booking terkonfirmasi |
| RevenueAreaChart | Jumlah booking menurut tanggal, tanpa format mata uang |
| TrafficDonutChart | Proporsi empat status |
| Table, Badge, Avatar | Booking terbaru dan status |

Halaman lain memakai pola tabel, kalender, dialog, pengaturan dan chat asli. Login mengikuti `src/app/(auth)/login/page.tsx`. Hilangkan tautan pendaftaran dan aksi demo. Lihat [uji visual](../../engineering/TESTING-RULES.md).
