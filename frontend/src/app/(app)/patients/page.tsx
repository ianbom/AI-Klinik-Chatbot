"use client";
import { useState } from "react";
import { toast } from "sonner";
import { IconPlus } from "@tabler/icons-react";
import { Button } from "@/components/ui/button";
import { DataTable, SortableHeader } from "@/components/data-table";
import { PageHeader } from "@/components/page-header";
import { useMutation, useList, Loading, request } from "@/clinic/store";
import {
  dateLabel,
  patientError,
  type Patient,
  type PatientRow,
  type Booking,
} from "@/clinic/model";
import { blank, Pick, Modal, PatientFields, StatusBadge } from "@/clinic/ui";
import { Input } from "@/components/ui/input";
import Link from "next/link";
export default function Patients() {
  const { save, busy } = useMutation();
  const [p, set] = useState<Patient>();
  const [review, confirm] = useState(false);
  const [query, search] = useState("");
  const [gender, filter] = useState("");
  const list = useList<PatientRow>("patients", { gender }, query);
  const [history, setHistory] = useState<Booking[]>([]);
  const current = p?.id;
  async function detail(id: string) {
    try {
      const result = await request<{ patient: Patient; history: Booking[] }>(
        "patients/" + id,
      );
      set(result.patient);
      setHistory(result.history);
    } catch {
      toast.error("Gagal memuat data pasien. Coba lagi.");
    }
  }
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
        <Button onClick={() => set(blank(""))}>
          <IconPlus />
          Tambah Pasien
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
            accessorKey: "visits",
          },
          {
            id: "aksi",
            enableHiding: false,
            cell: ({ row }) => (
              <Button
                size="sm"
                variant="outline"
                onClick={() => detail(row.original.id)}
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
            onSubmit={async (e) => {
              e.preventDefault();
              const error = patientError(p);
              if (error) return toast.error(error);
              if (current && !review) return confirm(true);
              const { name, nik, address, gender, birth_date, version } = p;
              if (
                !(await save(
                  current ? "patients/" + current : "patients",
                  current ? "PATCH" : "POST",
                  {
                    name,
                    nik,
                    address,
                    gender,
                    birth_date,
                    ...(current ? { version } : {}),
                  },
                  "Data pasien disimpan",
                ))
              )
                return;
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
            <Button disabled={busy}>
              {review ? "Konfirmasi perubahan" : "Simpan"}
            </Button>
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
