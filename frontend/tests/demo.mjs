import assert from "node:assert/strict";
import { chromium } from "playwright";

const browser = await chromium.launch();
const page = await browser.newPage({
  baseURL: process.env.DEMO_URL || "http://localhost:3000",
});
page.setDefaultTimeout(10000);
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
const button = (name) => page.getByRole("button", { name, exact: true });
const field = (name) => page.getByLabel(name, { exact: true });
const state = () =>
  page.evaluate(() => JSON.parse(sessionStorage.getItem("clinic-demo-v1")));
async function go(path) {
  await page.goto(path);
  await page.locator("h1").first().waitFor();
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
    path,
  );
}
try {
  await go("/");
  assert.equal(new URL(page.url()).pathname, "/dashboard");
  await page.keyboard.press("Control+k");
  await page.getByPlaceholder("Cari halaman…").waitFor();
  await page.keyboard.press("Escape");
  await button("Ganti tema").click();
  await page.locator("html.dark").waitFor({ state: "attached" });
  await button("Ganti tema").click();
  await button("Pilih periode").click();
  await page.getByText("Hari ini", { exact: true }).click();
  await page.getByText("Belum ada booking.").first().waitFor();
  await button("Pilih periode").click();
  await page.getByText("Semua tanggal", { exact: true }).click();
  const day = new Date(Date.now() + 31 * 3600000).toISOString().slice(0, 10);
  await button("Buat Booking").click();
  const limit = await field("Tanggal konsultasi").getAttribute("max");
  await field("Tanggal konsultasi").fill(limit);
  assert(await page.locator("fieldset button").count());
  await field("Tanggal konsultasi").fill(
    new Date(Date.parse(limit) + 86400000).toISOString().slice(0, 10),
  );
  assert.equal(await page.locator("fieldset button").count(), 0);
  await field("Tanggal konsultasi").fill(day);
  await page.locator("fieldset button").first().click();
  await field("WhatsApp pemesan").fill("080000000000");
  await field("Pasien").selectOption("0");
  await button("Tinjau booking").click();
  await button("Konfirmasi").click();
  await page.getByText("BK-10251", { exact: true }).first().waitFor();
  const data = await state();
  assert.deepEqual(
    [data.doctors.length, data.patients.length, data.bookings.length],
    [12, 100, 251],
  );
  const active = data.bookings.filter((b) => b.status === "confirmed");
  assert.equal(
    new Set(active.map((b) => [b.doctor, b.day, b.hour].join())).size,
    active.length,
  );
  await go("/schedule");
  await button("Pola mingguan").click();
  await field("Jam mulai (60 menit)").fill("08:30");
  await button("Tambah slot").click();
  await page.getByText("Jam tidak valid atau bertabrakan.").waitFor();
  await page.keyboard.press("Escape");
  const label = new Date(day).toLocaleDateString("id-ID", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
  await button(label).click();
  await button("Ubah tanggal ini").click();
  await button("Tandai libur").click();
  await button("Tinjau dampak").click();
  await page.getByText("BK-10251", { exact: false }).first().waitFor();
  await button("Simpan jadwal").click();
  assert((await state()).bookings[0].affected);
  await go("/bookings");
  await field("Cari kode").fill("BK-10251");
  await button("Detail").click();
  await button("Pindah jadwal").click();
  assert.equal(await page.locator("fieldset button").count(), 0);
  await field("Dokter").selectOption("1");
  await page.locator("fieldset button").first().click();
  await button("Tinjau booking").click();
  await button("Konfirmasi").click();
  await page.getByText("Booking berhasil", { exact: true }).waitFor();
  assert.equal((await state()).bookings[0].doctor, 1);
  await go("/bookings?code=BK-10251");
  await field("Status baru").selectOption("cancelled");
  await button("Konfirmasi · Dibatalkan").click();
  assert.equal((await state()).bookings[0].status, "cancelled");
  const download = page.waitForEvent("download");
  await button("Ekspor CSV").click();
  assert.match((await download).suggestedFilename(), /\.csv$/);
  await go("/conversations");
  await page
    .getByText(/BK-10251 dibatalkan/)
    .last()
    .waitFor();
  await go("/doctors");
  await button("Tambah Dokter").click();
  await field("Nama dokter").fill("dr. Contoh");
  await field("Spesialisasi").fill("Umum");
  await field("Profil").fill("Profil demo");
  await button("Simpan").click();
  assert.equal((await state()).doctors.length, 13);
  await go("/patients");
  await button("Detail").first().click();
  await field("Alamat").fill("Alamat demo");
  await button("Simpan").click();
  await button("Konfirmasi perubahan").click();
  assert.equal((await state()).patients[0].version, 2);
  await button("Tambah Pasien").click();
  await field("Nama lengkap").fill("Pasien Demo");
  await field("NIK").fill(data.patients[0].nik);
  await field("Tanggal lahir").fill("2000-01-02");
  await field("Jenis kelamin").selectOption("Perempuan");
  await field("Alamat").fill("Alamat contoh");
  await button("Simpan").click();
  await page.getByText(/NIK sudah terdaftar/).waitFor();
  await field("NIK").fill("0000000000000999");
  await button("Simpan").click();
  assert.equal((await state()).patients.length, 101);
  await go("/settings");
  await field("Nama klinik").fill("Klinik Uji");
  await button("Simpan perubahan").click();
  await page.reload();
  await page.getByText("Klinik Uji", { exact: true }).waitFor();
  await page.getByRole("tab", { name: "Data demo" }).click();
  await button("Reset data demo").click();
  await button("Ya, lanjutkan").click();
  assert.equal((await state()).bookings.length, 250);
  await page
    .locator("header")
    .getByRole("button", { name: /Admin Klinik/ })
    .click();
  await page.getByText("Keluar", { exact: true }).click();
  await field("Kata sandi").fill("salah");
  await button("Masuk").click();
  await page.getByText("Email atau kata sandi salah.").waitFor();
  await field("Kata sandi").fill("demo123");
  await button("Masuk").click();
  await page.waitForURL("**/dashboard");
  await page.setViewportSize({ width: 390, height: 844 });
  for (const path of [
    "dashboard",
    "doctors",
    "schedule",
    "bookings",
    "patients",
    "settings",
    "conversations",
    "login",
  ])
    await go("/" + path);
  assert.deepEqual(errors, []);
  console.log("Alur demo dan tampilan seluler lulus.");
} finally {
  await browser.close();
}
