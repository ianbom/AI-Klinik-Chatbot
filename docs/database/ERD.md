# ERD usulan

Untuk membuka diagram interaktif, salin isi [ERD.dbml](ERD.dbml) ke editor [dbdiagram.io](https://dbdiagram.io/). Migrasi Alembic menerapkan indeks unik parsial untuk booking aktif.

```mermaid
erDiagram
  doctor {
    uuid id PK
    text specialty
    text name
    text profile
    boolean active
    int version
  }
  patient {
    uuid id PK
    text nik UK
    text name
    text gender
    text birth_date
    text address
    int version
  }
  doctor ||--o{ weekly_slot : praktik
  doctor ||--o{ exception_day : pengecualian
  exception_day ||--o{ special_slot : menggantikan
  doctor ||--o{ slot : menyediakan
  slot ||--o{ booking : riwayat
  patient ||--o{ booking : menerima
  conversation ||--o{ inbox : menerima
  conversation ||--o{ draft : memulai
  slot |o--o{ draft : dipilih
  draft ||--o| booking : menghasilkan
  conversation ||--o{ message : menyimpan
  booking ||--o{ delivery : memicu
  conversation ||--o{ delivery : tujuan
  admin ||--o{ session : membuka
  admin ||--o{ audit : melakukan
  settings {
    uuid id PK
    text clinic_name
    text public_info
    text greeting
  }
```

Nomor pemesan ditelusuri melalui draf dan percakapan. Slot dapat mempunyai beberapa booking historis dengan [batas satu aktif](DATABASE-RULES.md). Tabel internal checkpoint mengikuti migrasi resmi LangGraph. Lihat [kamus](DATA-DICTIONARY.md).
