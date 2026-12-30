# Evaluasi chatbot klinik

Codex menulis pesan pasien setelah membaca balasan aktual dan menilai percakapan setelah selesai. DeepSeek Flash tetap dipakai oleh chatbot. Python mengirim pesan, merekam bukti, memeriksa invariansi transaksi, dan menghasilkan laporan.

## Jalankan dari root

```powershell
$evalPython = 'backend/.venv/Scripts/python.exe'
& $evalPython evals/chat.py start --persona P001 --scenario info --goal 'Cari jenis dokter dan jam buka'
& $evalPython evals/chat.py send --session SESSION_ID --message 'Kak, klinik ada dokter apa saja?'
& $evalPython evals/chat.py history --session SESSION_ID
& $evalPython evals/chat.py inspect --session SESSION_ID
& $evalPython evals/chat.py finish --session SESSION_ID --evaluation evals/.local/assessment.json
& $evalPython evals/report.py generate
& $evalPython evals/progress.py status
```

Kirim gelombang dari daftar objek JSON dengan `batch --input FILE`. Gunakan `session_id`, `message` dan opsional `state`. Gunakan `--input -` untuk stdin. Jika pengiriman terputus, baca `history`. Panggil `resume --session SESSION_ID` hanya untuk giliran tertunda.

Penilaian JSON memuat `outcome`, `reason`, `reactions` menurut nomor giliran, serta `scores` menurut metrik dengan `value`, `turn`, `quote` dan `note`. Setiap `findings` memuat `severity`, `type`, `turn`, `quote`, `note` dan `better`. Kutipan harus muncul dalam balasan aktual pada giliran tersebut. Metrik yang tidak teramati dibiarkan kosong. Tandai kasus klinis sebagai `klinis` sambil menunggu peninjauan SOP.

## Lingkungan dan cakupan

- PostgreSQL loopback, clone per sesi, webhook FastAPI melalui ASGI, LangGraph dan antrean masuk. Waktu jadwal dibekukan pada 29 Desember 2026 pukul 08.00 WIB. Data pasien sintetis. Pengiriman WhatsApp tidak dijalankan.
- Plafon kumulatif US$1. Cadangan biaya dicatat sebelum panggilan DeepSeek dan dipertahankan ketika tagihan belum teramati. [Tarif input tanpa cache dan output puncak](https://api-docs.deepseek.com/quick_start/pricing).
- Smoke 20 percakapan, kemudian putaran persona hingga target 3.000 valid. Maksimal 30 giliran per sesi, atau 40 untuk konteks panjang. Jejak internal hanya dibuka saat evaluasi. Kegagalan chatbot, provider, infrastruktur dan ketidakcocokan persona dicatat dengan bukti.
- Jika pelaksanaan terputus, ikuti [langkah resume](NEXT_TASK.md) dan cocokkan dengan [progres](PROGRESS.md).
