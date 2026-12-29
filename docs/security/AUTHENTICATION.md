# Autentikasi K08

Usulan satu akun admin dibuat melalui prosedur privat tanpa registrasi publik. Hash kata sandi dengan Argon2id melalui pustaka terpelihara. Batasi percobaan per akun dan IP. Jangan bocorkan keberadaan akun.

Gunakan sesi acak server-side dengan hash token di PostgreSQL. Rotasi saat login, cek kedaluwarsa per request, cabut saat logout atau penggantian password. Pakai cookie HttpOnly, Secure, SameSite dan HTTPS. Verifikasi asal serta token CSRF untuk mutasi browser. Pisahkan [autentikasi webhook](../api/INTEGRATIONS.md).
