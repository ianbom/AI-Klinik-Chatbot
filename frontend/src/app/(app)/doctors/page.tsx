"use client";
import Link from "next/link";
import { useState } from "react";
import { IconPlus } from "@tabler/icons-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { PageHeader } from "@/components/page-header";
import { DataTable, SortableHeader } from "@/components/data-table";
import { Field, Modal, Pick } from "@/clinic/ui";
import { useClinic } from "@/clinic/store";
import { days, type Doctor } from "@/clinic/model";
export default function Doctors() {
  const { data, save } = useClinic();
  const [doc, set] = useState<Doctor>();
  const [specialty, filter] = useState("");
  const current = doc && data.doctors[doc.id];
  return (
    <div className="space-y-6">
      <PageHeader
        title="Dokter"
        description="Kelola profil, spesialisasi dan ketersediaan dokter."
      >
        <Button
          onClick={() =>
            set({
              id: data.doctors.length,
              name: "",
              profile: "",
              specialty: "",
              active: true,
              week: days.map(() => []),
              exceptions: {},
            })
          }
        >
          <IconPlus />
          Tambah Dokter
        </Button>
      </PageHeader>
      <DataTable
        summary={{
          "Total dokter": data.doctors.length,
          Aktif: data.doctors.filter((d) => d.active).length,
          Nonaktif: data.doctors.filter((d) => !d.active).length,
          Spesialisasi: new Set(data.doctors.map((d) => d.specialty)).size,
        }}
        data={data.doctors.filter(
          (d) => !specialty || d.specialty === specialty,
        )}
        searchKey="nama"
        searchPlaceholder="Cari dokter…"
        toolbar={
          <Pick
            label="Filter spesialisasi"
            value={specialty}
            onChange={(e) => filter(e.target.value)}
          >
            <option value="">Semua spesialisasi</option>
            {[...new Set(data.doctors.map((d) => d.specialty))].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </Pick>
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
            id: "spesialisasi",
            accessorKey: "specialty",
            header: ({ column }) => (
              <SortableHeader column={column} title="Spesialisasi" />
            ),
          },
          {
            id: "status",
            header: "Status",
            cell: ({ row }) => (
              <Badge variant={row.original.active ? "default" : "secondary"}>
                {row.original.active ? "Aktif" : "Nonaktif"}
              </Badge>
            ),
          },
          {
            id: "jadwal",
            header: "Jadwal",
            cell: ({ row }) => (
              <Link
                className="underline"
                href={"/schedule?doctor=" + row.original.id}
              >
                Lihat jadwal
              </Link>
            ),
          },
          {
            id: "booking",
            header: "Booking",
            cell: ({ row }) => (
              <Link
                className="underline"
                href={"/bookings?doctor=" + row.original.id}
              >
                Riwayat
              </Link>
            ),
          },
          {
            id: "aksi",
            enableHiding: false,
            cell: ({ row }) => (
              <Button
                variant="outline"
                size="sm"
                onClick={() => set(row.original)}
              >
                Detail
              </Button>
            ),
          },
        ]}
      />
      {doc && (
        <Modal
          title={current ? "Detail dokter" : "Tambah Dokter"}
          close={() => set(undefined)}
        >
          <form
            className="grid gap-4"
            onSubmit={(e) => {
              e.preventDefault();
              if (
                !doc.name.trim() ||
                !doc.profile.trim() ||
                !doc.specialty.trim()
              )
                return toast.error("Lengkapi profil dokter.");
              if (
                !doc.active &&
                data.bookings.some(
                  (b) => b.doctor === doc.id && b.status === "confirmed",
                )
              )
                return toast.error(
                  "Pindahkan atau batalkan booking aktif sebelum menonaktifkan dokter.",
                );
              const doctors = data.doctors.slice();
              doctors[doc.id] = {
                ...doc,
                name: doc.name.trim(),
                profile: doc.profile.trim(),
                specialty: doc.specialty.trim(),
              };
              save(
                { doctors },
                current ? "Memperbarui profil" : "Menambahkan dokter",
                doc.name,
              );
              set(undefined);
            }}
          >
            <Field
              label="Nama dokter"
              value={doc.name}
              onChange={(e) => set({ ...doc, name: e.target.value })}
            />
            <Field
              label="Spesialisasi"
              value={doc.specialty}
              onChange={(e) => set({ ...doc, specialty: e.target.value })}
            />
            <Field
              label="Profil"
              value={doc.profile}
              onChange={(e) => set({ ...doc, profile: e.target.value })}
            />
            <label className="flex gap-2 text-sm">
              <input
                type="checkbox"
                checked={doc.active}
                onChange={(e) => set({ ...doc, active: e.target.checked })}
              />
              Aktif menerima booking
            </label>
            <Button>Simpan</Button>
          </form>
        </Modal>
      )}
    </div>
  );
}
