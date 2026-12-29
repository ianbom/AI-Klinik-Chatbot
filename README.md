# Booking Clinic Chatbot

Pasien mencari dokter dan memesan slot lewat WhatsApp. Satu admin memantau operasional klinik melalui dashboard. Baca [PRD](prd.md), [arsitektur](docs/architecture.md), [desain](design.md) dan [indeks](docs/README.md).

## Status dan lingkungan

[Dashboard Next.js](frontend/README.md) terhubung ke [FastAPI dan PostgreSQL](backend/README.md). Jalankan backend di port 8002 dan frontend di port 3000. Login admin wajib. Webhook WhatsApp memakai port 8003. Ikuti [panduan worker, ngrok dan Fonnte](backend/README.md#whatsapp-lokal).

## Persiapan lokal

Gunakan Node.js dengan npm/npx serta uv untuk skrip BMAD. Pada salinan yang sudah menyertakan skill dan konfigurasi, jalankan dari root.

```sh
npx bmad-method@7.1.0 status
uv run _bmad/scripts/resolve_config.py --project-root .
```

Periksa 11 skill Core Tools, 13 Method, nama proyek dan folder keluaran. Installer tanpa tag modul dapat mengambil rilis baru. Untuk memasang ulang skill pada salinan kosong, gunakan sumber yang sama dengan [lockfile](skills-lock.json).

```sh
npx skills add https://github.com/bmad-code-org/BMAD-METHOD/tree/v7.1.0/skills/core-tools -a codex -y
npx skills add https://github.com/bmad-code-org/BMAD-METHOD/tree/v7.1.0/skills/method -a codex -y
```

Gunakan `$bmad` untuk setup sesuai [INIT](INIT.md). Simpan artefak di `_bmad-output/`. Ikuti [panduan kontribusi](CONTRIBUTING.md), [konfigurasi target](docs/deployment/ENVIRONMENT.md), [pengujian](docs/engineering/TESTING-RULES.md) dan [deployment](docs/deployment/DEPLOYMENT.md).
