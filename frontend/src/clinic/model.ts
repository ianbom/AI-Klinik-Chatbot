export const labels = {
  confirmed: "Terkonfirmasi",
  completed: "Selesai",
  cancelled: "Dibatalkan",
  no_show: "Tidak hadir",
};
export type Status = keyof typeof labels;
export type Patient = {
  id: string;
  nik: string;
  name: string;
  gender: string;
  birth_date: string;
  address: string;
  version: number;
};
export type Doctor = {
  id: string;
  name: string;
  specialty: string;
  profile: string;
  active: boolean;
  version: number;
  week: string[][];
  exceptions: Record<string, string[]>;
};
export type Booking = {
  code: string;
  id: string;
  customer: string;
  doctor_name: string;
  patient: string;
  doctor: string;
  phone: string;
  day: string;
  hour: string;
  status: Status;
  affected: boolean;
};
export type Message = {
  incoming: boolean;
  text: string;
  time: string;
  delivery?: string;
};
export type Chat = { id: string; phone: string; text: string; time: string };
export const days = [
  "Minggu",
  "Senin",
  "Selasa",
  "Rabu",
  "Kamis",
  "Jumat",
  "Sabtu",
];
export const now = () =>
  new Date(Date.now() + 7 * 3600000).toISOString().slice(0, 16);
export const today = () => now().slice(0, 10);
export const shift = (day: string, n: number) =>
  new Date(Date.parse(day) + 86400000 * n).toISOString().slice(0, 10);
export const dateLabel = (day: string) =>
  new Date(day).toLocaleDateString("id-ID", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
export const weekday = (day: string) => new Date(day).getUTCDay();
export const minutes = (hour: string) =>
  Number(hour.slice(0, 2)) * 60 + Number(hour.slice(3));
export const overlaps = (a: string, b: string) =>
  Math.abs(minutes(a) - minutes(b)) < 60;
export const hours = (doc: Doctor, day: string) =>
  doc.active ? (doc.exceptions[day] ?? doc.week[weekday(day)]) : [];
export function patientError(p: Patient) {
  if (!/^\d{16}$/.test(p.nik)) return "NIK harus terdiri dari 16 digit.";
  if (!p.name.trim() || !p.gender || !p.address.trim())
    return "Lengkapi semua data pasien.";
  if (
    !p.birth_date ||
    p.birth_date > today() ||
    !Number.isFinite(Date.parse(p.birth_date)) ||
    shift(p.birth_date, 0) !== p.birth_date
  )
    return "Tanggal lahir tidak valid.";
}

export type PatientRow = Pick<
  Patient,
  "id" | "nik" | "name" | "gender" | "birth_date"
> & { visits: number };
export type Page<T> = {
  items: T[];
  total: number;
  summary: Record<string, number>;
  counts: Partial<Record<Status, number>>;
};
export type Settings = {
  name: string;
  info: string;
  greeting: string;
  enabled: boolean;
  worker: boolean;
  connected: boolean;
};
export type Activity = {
  id: string;
  action: string;
  target: string;
  time: string;
};
export type Overview = {
  patients: number;
  doctors: number;
  active: number;
  customers: number;
  total: number;
  all_bookings: number;
  counts: Partial<Record<Status, number>>;
  orders: Booking[];
  top: (Doctor & { total: number })[];
  series: { day: string; total: number; doctors: number }[];
};
