import {
  IconLayoutDashboard,
  IconStethoscope,
  IconCalendar,
  IconUsers,
  IconCalendarCheck,
  IconMessages,
  IconSettings,
} from "@tabler/icons-react";
export const navGroups = [
  {
    label: "Utama",
    items: [
      { title: "Dashboard", url: "/dashboard", icon: IconLayoutDashboard },
    ],
  },
  {
    label: "Klinik",
    items: [
      { title: "Dokter", url: "/doctors", icon: IconStethoscope },
      { title: "Jadwal", url: "/schedule", icon: IconCalendar },
      { title: "Pasien", url: "/patients", icon: IconUsers },
      { title: "Booking", url: "/bookings", icon: IconCalendarCheck },
      { title: "Percakapan", url: "/conversations", icon: IconMessages },
    ],
  },
  {
    label: "Sistem",
    items: [{ title: "Pengaturan", url: "/settings", icon: IconSettings }],
  },
];
export type NavItem = (typeof navGroups)[number]["items"][number];
