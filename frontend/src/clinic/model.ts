export const labels = {
  confirmed: "Terkonfirmasi",
  completed: "Selesai",
  cancelled: "Dibatalkan",
  no_show: "Tidak hadir",
};
export type Status = keyof typeof labels;
export type Patient = {
  id: number;
  nik: string;
  name: string;
  gender: string;
  birth_date: string;
  address: string;
  version: number;
};
export type Doctor = {
  id: number;
  name: string;
  specialty: string;
  profile: string;
  active: boolean;
  week: string[][];
  exceptions: Record<string, string[]>;
};
export type Booking = {
  code: string;
  patient: number;
  doctor: number;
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
  delivery?: "Terkirim";
};
export type Chat = { phone: string; messages: Message[] };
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
export function available(
  doc: Doctor,
  day: string,
  list: Booking[],
  except?: string,
) {
  const time = now();
  if (!day || day < time.slice(0, 10) || day > shift(time.slice(0, 10), 14))
    return [];
  return hours(doc, day).filter(
    (h) =>
      day + "T" + h > time &&
      !list.some(
        (b) =>
          b.code !== except &&
          b.doctor === doc.id &&
          b.day === day &&
          b.status === "confirmed" &&
          overlaps(b.hour, h),
      ),
  );
}
export function impacted(doc: Doctor, list: Booking[]) {
  return list.filter(
    (b) =>
      b.doctor === doc.id &&
      b.status === "confirmed" &&
      b.day + "T" + b.hour > now() &&
      !hours(doc, b.day).includes(b.hour),
  );
}
export function patientError(p: Patient, patients: Patient[]) {
  if (!/^\d{16}$/.test(p.nik)) return "NIK harus terdiri dari 16 digit.";
  if (patients.some((x) => x.id !== p.id && x.nik === p.nik))
    return "NIK sudah terdaftar. Pilih pasien yang ada.";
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
export function notify(chats: Chat[], phone: string, text: string) {
  const messages = chats.find((c) => c.phone === phone)?.messages ?? [];
  const msg: Message = {
    incoming: false,
    text,
    time: now(),
    delivery: "Terkirim",
  };
  return [
    { phone, messages: [...messages, msg] },
    ...chats.filter((c) => c.phone !== phone),
  ];
}
export function seed() {
  const day = today();
  const doctors: Doctor[] = [
    ["dr. Alya Pratiwi", "Umum"],
    ["drg. Bayu Putra", "Gigi"],
    ["dr. Citra Larasati", "Anak"],
    ["dr. Dimas Setiawan", "Penyakit Dalam"],
    ["dr. Eka Lestari", "Kulit"],
    ["dr. Fajar Wijaya", "Mata"],
    ["dr. Gita Permata", "Kandungan"],
    ["dr. Hadi Santoso", "Saraf"],
    ["dr. Intan Sari", "THT"],
    ["dr. Johan Gunawan", "Jantung"],
    ["dr. Kirana Dewi", "Umum"],
    ["drg. Lutfi Hakim", "Gigi"],
  ].map(([name, specialty], id) => ({
    id,
    name,
    specialty,
    active: true,
    profile: `Melayani konsultasi poli ${specialty} di klinik.`,
    week: days.map(() =>
      id % 2
        ? ["10:00", "11:00", "13:00", "14:00", "15:00"]
        : ["08:00", "09:00", "10:00", "11:00", "13:00"],
    ),
    exceptions: {},
  }));
  doctors[0].exceptions[shift(day, 5)] = [];
  doctors[1].exceptions[shift(day, 3)] = ["16:00", "17:00"];
  const patients: Patient[] = Array.from({ length: 100 }, (_, id) => ({
    id,
    nik: String(id + 1).padStart(16, "0"),
    name:
      [
        "Ayu",
        "Rizki",
        "Nadia",
        "Arif",
        "Dewi",
        "Ilham",
        "Ratna",
        "Yoga",
        "Sinta",
        "Andi",
      ][id % 10] +
      " " +
      [
        "Lestari",
        "Permana",
        "Santoso",
        "Cahya",
        "Kusuma",
        "Utama",
        "Pratama",
        "Hidayat",
        "Wijaya",
        "Ramadhan",
      ][Math.floor(id / 10)],
    gender: id % 2 ? "Laki-laki" : "Perempuan",
    birth_date: shift("1972-01-01", id * 151),
    address: "Jl. Contoh No. " + (id + 1),
    version: 1,
  }));
  // Dua pekan mendatang dan sepuluh pekan riwayat, dimulai dari periode terbaru.
  const distribution = [26, 22, 32, 29, 27, 22, 19, 21, 16, 12, 14, 10];
  const bookings: Booking[] = [];
  for (const [week, count] of distribution.entries()) {
    for (let index = 0; index < count; index++) {
      const i = bookings.length;
      const future = week < 2;
      const offset = future ? (1 - week) * 7 + 1 : -7 * (week - 1);
      const d = shift(
        day,
        offset + (index % (week === 2 ? 6 : 7)) + (future ? 0 : 1),
      );
      const availableDoctors = doctors.filter((doc) => hours(doc, d).length);
      const doctor =
        availableDoctors[
          ((index %
            Math.min(availableDoctors.length, 5 + Math.floor(count / 5))) +
            week * 3) %
            availableDoctors.length
        ].id;
      const slots = hours(doctors[doctor], d);
      bookings.push({
        code: "BK-" + (10250 - i),
        patient: (i * 17) % 100,
        phone: "628000000" + String((i % 30) + 1).padStart(3, "0"),
        doctor,
        day: d,
        hour: slots[i % slots.length],
        status: future
          ? "confirmed"
          : i % 11 === 0
            ? "no_show"
            : i % 7 === 0
              ? "cancelled"
              : "completed",
        affected: false,
      });
    }
  }
  const chats: Chat[] = bookings.slice(0, 30).map((b, i) => {
    const doctor = doctors[b.doctor];
    const time = shift(day, -Math.floor(i / 10)) + "T00:00";
    return {
      phone: b.phone,
      messages: [
        {
          incoming: true,
          text: `Apakah ada dokter ${doctor.specialty.toLowerCase()}?`,
          time,
        },
        {
          incoming: false,
          text: `Ada, ${doctor.name} praktik pada ${dateLabel(b.day)} pukul ${b.hour} WIB.`,
          time,
        },
        { incoming: true, text: "Saya ingin pesan jam tersebut.", time },
        { incoming: true, text: "[Identitas pasien disamarkan]", time },
        {
          incoming: false,
          text: `Booking berhasil. Kode Anda ${b.code}.`,
          time,
        },
        { incoming: true, text: `Cek kode ${b.code}`, time },
        {
          incoming: false,
          text: `Booking ${b.code} terkonfirmasi untuk ${dateLabel(b.day)}.`,
          time,
        },
      ],
    };
  });
  const activity = bookings.slice(0, 5).map((b, id) => ({
    id,
    action: "mencatat booking",
    target: b.code,
    time: dateLabel(shift(day, -id)),
  }));
  return {
    doctors,
    patients,
    bookings,
    chats,
    activity,
    settings: {
      name: "Klinik Sehat",
      info: "Buka setiap hari pukul 08.00–18.00 WIB.",
      greeting: "Selamat datang di Klinik Sehat. Ada yang bisa kami bantu?",
    },
  };
}
export type Data = ReturnType<typeof seed>;
export function exportCSV(rows: Booking[], data: Data) {
  const records = rows.map((b) => [
    b.code,
    data.patients[b.patient].name,
    data.doctors[b.doctor].name,
    b.day,
    b.hour,
    labels[b.status],
  ]);
  const csv = [
    ["Kode", "Pasien", "Dokter", "Tanggal", "Jam WIB", "Status"],
    ...records,
  ]
    .map((row) =>
      row
        .map(
          (s) =>
            '"' + s.replace(/^[=+@\-\t\r]/, "'$&").replaceAll('"', '""') + '"',
        )
        .join(","),
    )
    .join("\r\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob(["\uFEFF", csv], { type: "text/csv;charset=utf-8" }),
  );
  a.download = "booking-" + today() + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
