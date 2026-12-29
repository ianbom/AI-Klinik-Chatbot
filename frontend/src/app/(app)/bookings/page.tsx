"use client";
import { useState } from "react";
import { useSearchParams } from "next/navigation";
import { IconDownload } from "@tabler/icons-react";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/page-header";
import { DataTable, SortableHeader } from "@/components/data-table";
import { Input } from "@/components/ui/input";
import {
  useClinic,
  useResource,
  useList,
  Loading,
  exportBookings,
} from "@/clinic/store";
import { labels, dateLabel, type Booking, type Status } from "@/clinic/model";
import { Details, NewBooking } from "@/clinic/booking";
import { StatusBadge, Pick } from "@/clinic/ui";
export default function Bookings() {
  const { data } = useClinic(),
    params = useSearchParams();
  const [doctor, setDoctor] = useState(params.get("doctor") ?? "");
  const [status, setStatus] = useState("");
  const [date, setDate] = useState("");
  const [query, setQuery] = useState("");
  const [code, setCode] = useState(params.get("code") ?? "");
  const detail = useResource<Booking>(
    code ? "bookings/" + encodeURIComponent(code) : "",
  );
  const selected = detail.value;
  const list = useList<Booking>("bookings", {
    doctor,
    status,
    day: date,
    q: query,
    from: params.get("from") ?? "",
    to: params.get("to") ?? "",
  });
  const rows = list.value?.items ?? [];
  return (
    <div className="space-y-6">
      <PageHeader
        title="Booking"
        description="Kelola reservasi dan status kunjungan pasien."
      >
        <Button
          variant="outline"
          onClick={() => exportBookings("?" + list.query)}
        >
          <IconDownload />
          Ekspor CSV
        </Button>
        <NewBooking />
      </PageHeader>
      {params.get("from") && (
        <p className="text-sm">
          {params.get("from")} – {params.get("to")} ·{" "}
          <a className="underline" href={"/bookings"}>
            Semua periode
          </a>
        </p>
      )}
      {detail.error && <Loading {...detail} />}
      {list.error && <Loading {...list} />}
      <DataTable
        remote={list.remote}
        summary={Object.fromEntries(
          Object.entries(labels).map(([status, label]) => [
            label,
            list.value?.counts[status as Status] ?? 0,
          ]),
        )}
        toolbar={
          <>
            <Input
              aria-label="Cari kode"
              placeholder="Cari kode booking…"
              className="max-w-xs"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            <Pick
              label="Filter dokter"
              value={doctor}
              onChange={(e) => setDoctor(e.target.value)}
            >
              <option value="">Semua dokter</option>
              {data.doctors.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </Pick>
            <Pick
              label="Filter status"
              value={status}
              onChange={(e) => setStatus(e.target.value)}
            >
              <option value="">Semua status</option>
              {Object.entries(labels).map(([id, v]) => (
                <option key={id} value={id}>
                  {v}
                </option>
              ))}
            </Pick>
            <Input
              type="date"
              className="w-auto"
              aria-label="Filter tanggal"
              value={date}
              onChange={(e) => setDate(e.target.value)}
            />
          </>
        }
        data={rows}
        columns={[
          {
            id: "kode",
            accessorKey: "code",
            header: "Kode",
            cell: ({ row }) => (
              <button
                className="cursor-pointer font-medium hover:underline"
                onClick={() => setCode(row.original.code)}
              >
                {row.original.code}
              </button>
            ),
          },
          {
            id: "pasien",
            accessorFn: (b) => b.customer,
            header: ({ column }) => (
              <SortableHeader column={column} title="Pasien" />
            ),
          },
          {
            id: "dokter",
            accessorFn: (b) => b.doctor_name,
            header: "Dokter",
          },
          {
            id: "jadwal",
            accessorFn: (b) => b.day + b.hour,
            header: ({ column }) => (
              <SortableHeader column={column} title="Jadwal" />
            ),
            cell: ({ row: { original: b } }) =>
              dateLabel(b.day) + " · " + b.hour,
          },
          {
            id: "status",
            header: "Status",
            cell: ({ row: { original: b } }) => (
              <>
                <StatusBadge status={b.status} />
                {b.affected && (
                  <span className="ml-2 text-destructive">Perlu tindakan</span>
                )}
              </>
            ),
          },
          {
            id: "aksi",
            enableHiding: false,
            cell: ({ row }) => (
              <Button
                variant="outline"
                size="sm"
                onClick={() => setCode(row.original.code)}
              >
                Detail
              </Button>
            ),
          },
        ]}
      />
      {selected && <Details booking={selected} close={() => setCode("")} />}
    </div>
  );
}
