"use client";

import { useState } from "react";
import Link from "next/link";

import {
  IconArrowUpRight,
  IconDownload,
  IconDotsVertical,
} from "@tabler/icons-react";

import { PageHeader } from "@/components/page-header";
import { StatCard } from "@/components/stat-card";
import { BookingChart } from "@/components/charts/revenue-area-chart";
import { StatusChart } from "@/components/charts/traffic-donut-chart";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuTrigger,
  DropdownMenuItem,
} from "@/components/ui/dropdown-menu";
import { currentUser, useClinic } from "@/clinic/store";
import { today, shift, labels, exportCSV, type Status } from "@/clinic/model";
import { NewBooking } from "@/clinic/booking";
import { StatusBadge } from "@/clinic/ui";
export default function DashboardPage() {
  const { data } = useClinic();
  const [period, setPeriod] = useState(0);
  const start = today(),
    end = shift(start, period - 1);
  const url = period ? "/bookings?from=" + start + "&to=" + end : "/bookings";
  const orders = data.bookings
    .filter((b) => !period || (b.day >= start && b.day <= end))
    .map((b) => ({ ...b, customer: data.patients[b.patient].name }));
  const recentActivity = data.activity;
  const top = data.doctors
    .map((d) => ({
      ...d,
      total: orders.filter((b) => b.doctor === d.id).length,
    }))
    .filter((d) => d.total)
    .sort((a, b) => b.total - a.total)
    .slice(0, 5);
  const trafficSources = (Object.keys(labels) as Status[]).map((s, i) => ({
    source: labels[s],
    value: orders.filter((b) => b.status === s).length,
    fill: "var(--chart-" + (i + 1) + ")",
  }));
  const dates = orders.map((b) => b.day).sort();
  const step = period ? 1 : 7;
  const from = period ? start : dates[0],
    to = period ? end : dates.at(-1)!;
  const series = [];
  for (let d = from; d <= to; d = shift(d, step)) {
    const until = shift(d, step);
    const list = orders.filter((b) => b.day >= d && b.day < until);
    series.push({
      day: d.slice(8) + "/" + d.slice(5, 7),
      total: list.length,
      doctors: new Set(list.map((b) => b.doctor)).size,
    });
  }
  const ratio = (a: number, b: number) => (b ? Math.round((a * 100) / b) : 0);
  const card = (
    label: string,
    value: number,
    change: number,
    hint: string,
  ) => ({ label, value, change, hint, trend: "up" });
  const overviewStats = [
    card(
      "Total pasien",
      data.patients.length,
      ratio(new Set(orders.map((b) => b.patient)).size, data.patients.length),
      "Pasien dengan booking",
    ),
    card(
      "Total dokter",
      data.doctors.length,
      ratio(data.doctors.filter((d) => d.active).length, data.doctors.length),
      "Persentase dokter aktif",
    ),
    card(
      "Total booking",
      orders.length,
      ratio(orders.length, data.bookings.length),
      "Porsi dari seluruh booking",
    ),
    card(
      "Terkonfirmasi",
      trafficSources[0].value,
      ratio(trafficSources[0].value, orders.length),
      "Porsi dari booking periode ini",
    ),
  ];
  function handleExport() {
    exportCSV(orders, data);
  }
  return (
    <div className="space-y-6">
      <PageHeader
        title="Selamat datang, Admin 👋"
        description="Ringkasan aktivitas dan jadwal klinik."
      >
        <Button variant="outline" onClick={handleExport}>
          <IconDownload className="size-4" /> Ekspor CSV
        </Button>
        <NewBooking />
      </PageHeader>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {overviewStats.map((s) => (
          <StatCard key={s.label} stat={s} />
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Tren booking</CardTitle>
            <CardDescription>
              Booking dan dokter ·{" "}
              {period === 0 ? "Mingguan" : period + " hari"}
            </CardDescription>
            <CardAction>
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button
                    size="icon"
                    variant="ghost"
                    aria-label="Pilih periode"
                  >
                    <IconDotsVertical />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  {[0, 1, 7, 15].map((n) => (
                    <DropdownMenuItem key={n} onSelect={() => setPeriod(n)}>
                      {n === 0
                        ? "Semua tanggal"
                        : n === 1
                          ? "Hari ini"
                          : n + " hari termasuk hari ini"}
                    </DropdownMenuItem>
                  ))}
                </DropdownMenuContent>
              </DropdownMenu>
            </CardAction>
          </CardHeader>
          <CardContent>
            <BookingChart data={series} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Status booking</CardTitle>
            <CardDescription>Jumlah per status kunjungan</CardDescription>
          </CardHeader>
          <CardContent>
            <StatusChart trafficSources={trafficSources} />
          </CardContent>
          <CardFooter className="flex-col items-stretch gap-2">
            {[
              ...trafficSources,
              { source: "Total", value: orders.length, fill: "var(--chart-5)" },
            ].map((t) => (
              <div key={t.source} className="flex items-center gap-2 text-sm">
                <span
                  className="size-2.5 rounded-full"
                  style={{ background: t.fill }}
                />
                <span className="text-muted-foreground">{t.source}</span>
                <span className="ml-auto font-medium tabular-nums">
                  {t.value.toLocaleString()}
                </span>
              </div>
            ))}
          </CardFooter>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Booking terbaru</CardTitle>
            <CardDescription>Reservasi pasien klinik</CardDescription>
            <CardAction>
              <Button variant="ghost" size="sm" asChild>
                <Link href={url}>
                  Semua <IconArrowUpRight className="size-4" />
                </Link>
              </Button>
            </CardAction>
          </CardHeader>
          <CardContent className="px-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="pl-6">Pasien</TableHead>
                  <TableHead>Dokter</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="pr-6 text-right">Jadwal</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {!orders.length && (
                  <TableRow>
                    <TableCell colSpan={4}>Belum ada booking.</TableCell>
                  </TableRow>
                )}
                {orders.slice(0, 6).map((o) => (
                  <TableRow key={o.code}>
                    <TableCell className="pl-6">
                      <div className="flex items-center gap-2.5">
                        <Avatar className="size-7">
                          <AvatarFallback>
                            {o.customer.slice(0, 2)}
                          </AvatarFallback>
                        </Avatar>
                        <span className="font-medium">
                          <Link href={"/bookings?code=" + o.code}>
                            {o.customer}
                          </Link>
                        </span>
                      </div>
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {data.doctors[o.doctor].name}
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={o.status} />
                    </TableCell>
                    <TableCell className="pr-6 text-right font-medium tabular-nums">
                      {o.day.slice(8)}/{o.day.slice(5, 7)} · {o.hour}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Dokter terpopuler</CardTitle>
            <CardDescription>Berdasarkan jumlah booking</CardDescription>
          </CardHeader>
          <CardContent className="space-y-0.5">
            {!top.length && <p>Belum ada booking.</p>}
            {top.map((p, i) => {
              return (
                <div
                  key={p.id}
                  className="-mx-2 flex items-center gap-3 rounded-lg px-2 py-2 transition-colors hover:bg-muted/50"
                >
                  <span className="w-4 shrink-0 text-center text-sm font-medium text-muted-foreground tabular-nums">
                    {i + 1}
                  </span>
                  <Avatar className="size-10 rounded-md">
                    <AvatarFallback className="rounded-md">
                      {p.name.split(" ")[1]?.slice(0, 2) ?? "Dr"}
                    </AvatarFallback>
                  </Avatar>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium">{p.name}</p>
                    <p className="truncate text-xs text-muted-foreground">
                      {p.specialty}
                    </p>
                  </div>
                  <div className="shrink-0 text-right">
                    <p className="text-sm font-medium tabular-nums">
                      {p.total} booking
                    </p>
                    <p className="text-xs font-medium text-emerald-600 tabular-nums dark:text-emerald-400">
                      {Math.round((p.total / orders.length) * 100)}%
                    </p>
                  </div>
                </div>
              );
            })}
          </CardContent>
        </Card>
      </div>

      <Card id="aktivitas" className="scroll-mt-20">
        <CardHeader>
          <CardTitle>Aktivitas terbaru</CardTitle>
          <CardDescription>Riwayat perubahan oleh admin</CardDescription>
        </CardHeader>
        <CardContent>
          <ol className="relative space-y-5 border-l pl-6">
            {recentActivity.map((a) => (
              <li key={a.id} className="relative">
                <span className="absolute -left-[31px] top-0.5">
                  <Avatar className="size-6 ring-4 ring-background">
                    <AvatarImage
                      src={currentUser.avatar}
                      alt={currentUser.name}
                    />
                    <AvatarFallback>
                      {currentUser.name.slice(0, 2)}
                    </AvatarFallback>
                  </Avatar>
                </span>
                <p className="text-sm">
                  <span className="font-medium">{currentUser.name}</span>{" "}
                  {a.action}{" "}
                  {a.target && <span className="font-medium">{a.target}</span>}
                </p>
                <span className="text-xs text-muted-foreground">{a.time}</span>
              </li>
            ))}
          </ol>
        </CardContent>
      </Card>
    </div>
  );
}
