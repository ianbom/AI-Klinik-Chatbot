# Arsitektur target

Dashboard menggunakan FastAPI dan PostgreSQL. Worker dan alur chatbot di bawah masih direncanakan. Usulan satu aplikasi FastAPI berbagi layanan domain dengan worker. Next.js mengakses API admin melalui HTTPS. PostgreSQL menyimpan data operasional dan checkpoint. Tidak perlu cache untuk memutuskan ketersediaan.

1. FastAPI memverifikasi sumber Fonnte, memvalidasi payload dan menyimpan event unik sebelum merespons. Proses pesan berurutan per percakapan.
2. Pisahkan isian identitas ke draf terenkripsi sebelum klasifikasi. LangGraph memulihkan langkah menggunakan ID percakapan internal. LangChain Core membatasi skema tool. DeepSeek Flash menerima konteks administrasi yang telah disaring.
3. Layanan jadwal membaca PostgreSQL. Layanan booking memeriksa persetujuan dan menulis transaksi. Model tidak memiliki akses SQL maupun operasi admin.
4. Worker mengambil pesan keluar yang sudah tersimpan dan mencatat hasil Fonnte. Jika model gagal, pertahankan draf dan beri respons administratif sederhana. Jika database gagal, jangan mengakui booking berhasil.

Lihat [alur](architecture/SYSTEM-FLOW.md), [keputusan](architecture/ADR/001-reservasi.md) dan [kontrak penyedia](api/INTEGRATIONS.md).
