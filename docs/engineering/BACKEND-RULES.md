# FastAPI

Validasi input di batas API dengan model bertipe. Pisahkan skema admin, publik dan penyedia. Handler hanya memverifikasi, memetakan dan memanggil layanan. Pakai layanan jadwal yang sama untuk dashboard dan bot. Gunakan I/O asinkron dengan timeout dan pool terbatas. Jangan tahan transaksi selama panggilan eksternal.

Pisahkan state LangGraph per ID percakapan. Serialisasi pesan per nomor. Persetujuan melekat pada revisi draf, bukan keluaran model. Ikuti [integritas](../database/DATABASE-RULES.md) dan [integrasi](../api/INTEGRATIONS.md).
