# Kontribusi

Usulan alur setelah Git tersedia. Gunakan branch singkat per kebutuhan, misalnya `feature/K02-jadwal`. Buat commit terfokus yang mencantumkan ID. Jangan commit atau push tanpa otorisasi. Pada pull request, sertakan tujuan, dampak data, bukti pengujian, rencana rollback dan tangkapan layar sintetis bila UI berubah.

## Definition of Done

- Cocokkan perubahan dengan [PRD](prd.md), [standar kode](docs/engineering/CODING-STANDARDS.md) dan [rencana uji](docs/engineering/TESTING-RULES.md).
- Periksa diff, izin, privasi, aksesibilitas, jalur gagal dan kompatibilitas migrasi. Jalankan lint, pemeriksaan tipe, tes dan build yang tersedia.
- Perbarui dokumen pemilik keputusan, tautan dan [Unreleased](CHANGELOG.md). Laporkan kegagalan dan pemeriksaan yang belum tersedia.

## Pemeriksaan dokumentasi

Jalankan dari root dengan PowerShell. Pemeriksaan gagal jika tautan berkas lokal putus.

```powershell
$files = @(Get-ChildItem -File *.md) + @(Get-ChildItem docs -Recurse -File -Filter *.md)
foreach ($file in $files) {
    foreach ($link in [regex]::Matches((Get-Content $file.FullName -Raw), '\]\((?!https?://)([^)#]+)')) {
        $path = Join-Path $file.DirectoryName $link.Groups[1].Value
        if (!(Test-Path -LiteralPath $path)) { throw "$($file.Name) $path" }
    }
}
```
