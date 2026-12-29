# Alur K01–K10

```mermaid
flowchart TD
  WA[WhatsApp] --> F[Fonnte] --> V{Webhook sah dan baru?}
  V -->|Tidak| X[Tolak atau akui duplikat]
  V -->|Ya| P[Pisahkan identitas dan sanitasi]
  P --> G[LangGraph dan checkpoint]
  G --> Q{Tujuan}
  Q -->|Dokter atau jadwal| T[Tool baca FastAPI]
  T --> R[Jawaban dan lanjut langkah lama]
  Q -->|Cek kode| C[Cocokkan kode dan pemesan]
  Q -->|Pesan| D[Pilih slot dan lengkapi draf]
  D --> I{Koreksi identitas?}
  I -->|Ya| H[Verifikasi hak dan konfirmasi perubahan]
  H -->|Berhasil| S[Ringkasan]
  I -->|Tidak| S
  S -->|Setuju| B{Transaksi berhasil?}
  B -->|Slot habis| D
  B -->|Ya| K[Kode booking]
  A[Admin] --> J[Ubah jadwal dan catat dampak]
  J --> N[Notifikasi]
  R --> O[Antrean keluar]
  C --> O
  K --> O
  N --> O
  O --> F
```

Jika verifikasi gagal, hentikan koreksi. Jika persetujuan belum ada, tunggu atau perbaiki draf. Kirim jawaban ke WhatsApp melalui API keluar Fonnte, terpisah dari webhook masuk.
