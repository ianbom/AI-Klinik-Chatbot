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
import { Input } from "@/components/ui/input";
import { useClinic, useMutation, useList, Loading } from "@/clinic/store";
import { days, type Doctor } from "@/clinic/model";
export default function Doctors() {
  const { data } = useClinic();
  const { save, busy } = useMutation();
  const [doc, set] = useState<Doctor>();
  const [specialty, filter] = useState("");
  const current = doc?.id;
  const [q, search] = useState("");
  const list = useList<Doctor>("doctors", { q, specialty });
  return (
    <div className="space-y-6">
      <PageHeader
        title="Dokter"
        description="Kelola profil, spesialisasi dan ketersediaan dokter."
      >
        <Button
          onClick={() =>
            set({
              id: "",
              version: 1,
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
      {list.error && <Loading {...list} />}
      <DataTable
        remote={list.remote}
        summary={list.value?.summary ?? {}}
        data={list.value?.items ?? []}
        toolbar={
          <>
            <Input
              className="sm:max-w-xs"
              placeholder="Cari dokter…"
              value={q}
              aria-label="Cari dokter"
              onChange={(e) => search(e.target.value)}
            />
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
            onSubmit={async (e) => {
              e.preventDefault();
              if (
                !doc.name.trim() ||
                !doc.profile.trim() ||
                !doc.specialty.trim()
              )
                return toast.error("Lengkapi profil dokter.");
              const { name, specialty, profile, active, version } = doc;
              if (
                !(await save(
                  current ? "doctors/" + current : "doctors",
                  current ? "PATCH" : "POST",
                  {
                    name,
                    specialty,
                    profile,
                    active,
                    ...(current ? { version } : {}),
                  },
                  "Profil dokter disimpan",
                ))
              )
                return;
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
            <Button disabled={busy}>Simpan</Button>
          </form>
        </Modal>
      )}
    </div>
  );
}
