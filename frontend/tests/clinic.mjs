import assert from "node:assert/strict";
import { chromium } from "playwright";
import { randomInt } from "node:crypto";

const baseURL = "http://localhost:3000";
const testApi = "http://127.0.0.1:8012";
assert.equal(
  await (await fetch(testApi + "/test-database")).json(),
  "ai-klinik-chatbot-test",
);
const browser = await chromium.launch();
const page = await browser.newPage({ baseURL });
page.setDefaultTimeout(12000);
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("response", (r) => {
  if (
    r.status() >= 400 &&
    !(r.status() === 401 && r.url().endsWith("/session"))
  )
    errors.push([r.status(), r.url()]);
});
const button = (name) => page.getByRole("button", { name, exact: true });
const field = (name) => page.getByLabel(name, { exact: true });
const pick = async (name, option) => {
  await page.getByRole("combobox", { name, exact: true }).click();
  await page.getByRole("option", { name: option, exact: true }).click();
};
const calendarDay = (value) =>
  page.locator('[data-slot="calendar"] button[data-day="' + value + '"]');
const go = async (path) => {
  await page.goto(path);
  await page.locator("h1").first().waitFor();
};
const nik = "0000" + String(randomInt(1e11, 1e12));
const localDay = new Date(Date.now() + 7 * 3600000);
localDay.setUTCDate(localDay.getUTCDate() + 4);
if (localDay.getUTCDay() === 0) localDay.setUTCDate(localDay.getUTCDate() + 1);
const day = localDay.toISOString().slice(0, 10);
const label = localDay.toLocaleDateString("id-ID", {
  timeZone: "UTC",
  day: "numeric",
  month: "short",
  year: "numeric",
});
try {
  // Mutations go exclusively to the test API, never to the default Next.js proxy.
  await page.route("**/api/**", async (route) => {
    const { pathname, search } = new URL(route.request().url());
    try {
      const response = await route.fetch({
        url: testApi + pathname + search,
        maxRedirects: 0,
      });
      await route.fulfill({ response });
    } catch {
      await route.abort();
    }
  });
  await page.goto("/");
  await page.waitForURL("**/login");
  await page.waitForLoadState("networkidle");
  await field("Email").fill(process.env.ADMIN_LOGIN);
  await field("Kata sandi").fill(process.env.ADMIN_PASSWORD);
  await button("Masuk").click();
  await button("Buat Booking").waitFor();
  await go("/doctors");
  await field("Cari dokter").fill("Alya");
  await page.getByText("dr. Alya Pratiwi", { exact: true }).waitFor();
  await button("Detail").first().click();
  await button("Simpan").click();
  await page.getByText("Profil dokter disimpan").waitFor();
  await go("/dashboard");
  await button("Buat Booking").click();
  await button("Tanggal konsultasi").click();
  if (
    day.slice(0, 7) !==
    new Date(Date.now() + 7 * 3600000).toISOString().slice(0, 7)
  )
    await page.locator("[data-slot=calendar] .rdp-button_next").click();
  await calendarDay(day).click();
  await page.locator("fieldset button").first().click();
  await field("WhatsApp pemesan").fill("080000000000");
  await pick("Pasien", "+ Pasien baru");
  await field("Nama lengkap").fill("Pasien Integrasi");
  await field("NIK").fill(nik);
  await pick("Jenis kelamin", "Perempuan");
  await button("Tanggal lahir").click();
  await pick("Tahun", "1995");
  await pick("Bulan", "Jan");
  await calendarDay("1995-01-02").click();
  await field("Alamat").fill("Jalan Contoh");
  await button("Tinjau booking").click();
  await button("Konfirmasi").click();
  await page.getByText("Booking berhasil", { exact: true }).waitFor();
  const code = await page.getByRole("dialog").locator("strong").innerText();
  assert.match(code, /^BK-/);
  await go("/patients");
  await field("Cari pasien").fill(nik);
  await page.getByText("Pasien Integrasi", { exact: true }).first().waitFor();
  await button("Detail").first().click();
  await field("Alamat").fill("Jalan Uji");
  await button("Simpan").click();
  await button("Konfirmasi perubahan").click();
  await page.getByText("Data pasien disimpan").waitFor();
  await go("/schedule");
  if (
    day.slice(0, 7) !==
    new Date(Date.now() + 7 * 3600000).toISOString().slice(0, 7)
  )
    await button("Bulan berikutnya").click();
  await button(label).click();
  await button("Ubah tanggal ini").click();
  await button("Tandai libur").click();
  await button("Tinjau dampak").click();
  await page.getByRole("dialog").getByText(new RegExp(code)).waitFor();
  await button("Simpan jadwal").click();
  await page.getByText("Jadwal disimpan").waitFor();
  await go("/bookings");
  await field("Cari kode").fill(code);
  await button(code).click();
  await button("Pindah jadwal").click();
  await pick("Dokter", "dr. Citra Larasati, Sp.A · Anak");
  await page.locator("fieldset button").first().click();
  await button("Tinjau booking").click();
  await button("Konfirmasi").click();
  await page.getByText("Booking berhasil", { exact: true }).waitFor();
  await go("/bookings?code=" + code);
  await pick("Status baru", "Dibatalkan");
  await button("Konfirmasi · Dibatalkan").click();
  await page.getByText("Status diperbarui").waitFor();
  const download = page.waitForEvent("download");
  await button("Ekspor CSV").click();
  assert.equal((await download).suggestedFilename(), "booking.csv");
  await go("/conversations");
  await page
    .getByText(new RegExp(code + " dibatalkan"))
    .last()
    .waitFor();
  await page
    .getByText(/Belum dikirim/)
    .first()
    .waitFor();
  await go("/settings");
  await field("Nama klinik").fill("Klinik Uji");
  await button("Simpan perubahan").click();
  await page.getByText("Pengaturan disimpan").waitFor();
  await page.reload();
  await page.getByText("Klinik Uji", { exact: true }).waitFor();
  await page
    .locator("header")
    .getByRole("button", { name: /Admin Klinik/ })
    .click();
  await page.getByText("Keluar", { exact: true }).click();
  await page.waitForURL("**/login");
  assert.deepEqual(errors, []);
  console.log("Integrasi dashboard lulus.");
} catch (e) {
  console.error(
    errors,
    await page
      .locator("body")
      .innerText()
      .then((t) => t.slice(-300)),
  );
  throw e;
} finally {
  await browser.close();
}
