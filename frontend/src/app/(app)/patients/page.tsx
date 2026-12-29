"use client";
import { useState } from "react";
import { toast } from "sonner";
import { IconPlus } from "@tabler/icons-react";
import { Button } from "@/components/ui/button";
import { DataTable, SortableHeader } from "@/components/data-table";
import { PageHeader } from "@/components/page-header";
import { useClinic } from "@/clinic/store";
import { dateLabel, patientError, type Patient } from "@/clinic/model";
import { blank, Pick, Modal, PatientFields, StatusBadge } from "@/clinic/ui";
import { Input } from "@/components/ui/input";
import Link from "next/link";
export default function Patients() {
  const { data, save } = useClinic();
  const [p, set] = useState<Patient>();
  const [review, confirm] = useState(false);
  const [query, search] = useState("");
  const [gender, filter] = useState("");
  const rows = data.patients.filter(
    (x) =>
      (!gender || gender === x.gender) &&
      (x.name.toLowerCase().includes(query.toLowerCase()) ||
        x.nik.includes(query)),
  );
  const history = data.bookings.filter((b) => b.patient === p?.id);
  const current = p && data.patients[p.id];
  function close() {
    set(undefined);
    confirm(false);
  }
  return (
    <div className="space-y-6">
      <PageHeader
        title="Pasien"
        description="Data pasien dan riwayat kunjungan."
      >
        <Button onClick={() => set(blank(data.patients.length))}>
          <IconPlus />
          Tambah Pasien
        </Button>
      </PageHeader>
      <DataTable
        summary={{
          "Total pasien": data.patients.length,
          "Pernah berkunjung": new Set(
            data.bookings
              .filter((b) => b.status === "completed")
              .map((b) => b.patient),
          ).size,
          "Dengan booking aktif": new Set(
            data.bookings
              .filter((b) => b.status === "confirmed")
              .map((b) => b.patient),
          ).size,
          "Total kunjungan": data.bookings.filter(
            (b) => b.status === "completed",
          ).length,
        }}
        data={rows}
        toolbar={
          <>
            <Input
              className="sm:max-w-xs"
              aria-label="Cari pasien"
              placeholder="Cari nama atau NIK…"
              value={query}
              onChange={(e) => search(e.target.value)}
            />
            <Pick
              label="Filter jenis kelamin"
              value={gender}
              onChange={(e) => filter(e.target.value)}
            >
              <option value="">Semua pasien</option>
              <option>Laki-laki</option>
              <option>Perempuan</option>
            </Pick>
          </>
        }
        columns={[
          {
            id: "nama",
            accessorKey: "name",
            header: ({ column }) => (
              <SortableHeader column={column} title="Nama" />
            ),
          },
          {
            id: "NIK",
            header: "NIK",
            accessorFn: (x) => "•••• •••• •••• " + x.nik.slice(-4),
          },
          {
            id: "jenis kelamin",
            accessorKey: "gender",
            header: "Jenis kelamin",
          },
          {
            id: "tanggal lahir",
            accessorKey: "birth_date",
            header: ({ column }) => (
              <SortableHeader column={column} title="Tanggal lahir" />
            ),
            cell: ({ row }) => dateLabel(row.original.birth_date),
          },
          {
            id: "kunjungan",
            header: "Kunjungan",
            accessorFn: (x) =>
              data.bookings.filter(
                (b) => b.patient === x.id && b.status === "completed",
              ).length,
          },
          {
            id: "aksi",
            enableHiding: false,
            cell: ({ row }) => (
              <Button
                size="sm"
                variant="outline"
                onClick={() => set(row.original)}
              >
                Detail
              </Button>
            ),
          },
        ]}
      />
      {p && (
        <Modal
          title={current ? "Detail pasien" : "Tambah Pasien"}
          close={close}
        >
          <form
            className="grid gap-4"
            onSubmit={(e) => {
              e.preventDefault();
              const error = patientError(p, data.patients);
              if (error) return toast.error(error);
              if (current && current.version !== p.version) {
                set(current);
                confirm(false);
                return toast.error("Data berubah. Tinjau ulang.");
              }
              if (current && !review) return confirm(true);
              const patients = data.patients.slice();
              patients[p.id] = {
                ...p,
                name: p.name.trim(),
                address: p.address.trim(),
                version: current ? p.version + 1 : 1,
              };
              save(
                { patients },
                current ? "Memperbarui data pasien" : "Menambahkan pasien",
                "#" + (p.id + 1),
              );
              close();
            }}
          >
            <PatientFields
              value={p}
              onChange={(value) => {
                set(value);
                confirm(false);
              }}
            />
            {review && (
              <p className="text-sm">
                Pastikan data koreksi sudah benar sebelum disimpan.
              </p>
            )}
            <Button>{review ? "Konfirmasi perubahan" : "Simpan"}</Button>
          </form>
          {current && (
            <>
              <h3 className="font-medium">Riwayat booking</h3>
              {!history.length && <p>Belum ada booking.</p>}
              {history.map((b) => (
                <Link
                  key={b.code}
                  className="flex items-center justify-between gap-2 text-sm hover:underline"
                  href={"/bookings?code=" + b.code}
                >
                  {b.code} · {dateLabel(b.day)}
                  <StatusBadge status={b.status} />
                </Link>
              ))}
            </>
          )}
        </Modal>
      )}
    </div>
  );
}
