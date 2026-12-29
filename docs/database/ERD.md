# ERD usulan

```mermaid
erDiagram
  specialty ||--o{ doctor : memiliki
  doctor ||--o{ weekly_slot : praktik
  doctor ||--o{ exception_day : pengecualian
  exception_day ||--o{ special_slot : menggantikan
  doctor ||--o{ slot : menyediakan
  slot ||--o{ booking : riwayat
  patient ||--o{ booking : menerima
  conversation ||--o{ draft : memulai
  draft ||--o| booking : menghasilkan
  conversation ||--o{ message : menyimpan
  booking ||--o{ delivery : memicu
  conversation ||--o{ delivery : tujuan
  admin ||--o{ session : membuka
  admin ||--o{ audit : melakukan
```

Nomor pemesan ditelusuri melalui draf dan percakapan. Slot dapat mempunyai beberapa booking historis dengan [batas satu aktif](DATABASE-RULES.md). Tabel internal checkpoint mengikuti migrasi resmi LangGraph. Lihat [kamus](DATA-DICTIONARY.md).
