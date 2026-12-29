"use client";
import { useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { toast } from "sonner";
import { IconChevronLeft, IconChevronRight, IconX } from "@tabler/icons-react";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { useClinic, useMutation, useResource, Loading } from "@/clinic/store";
import {
  dateLabel,
  days,
  hours,
  type Booking,
  minutes,
  now,
  overlaps,
  shift,
  today,
  weekday,
  type Doctor,
} from "@/clinic/model";
import { Modal, Pick, Field } from "@/clinic/ui";
import { cn } from "@/lib/utils";

export default function Schedule() {
  const { data } = useClinic();
  const params = useSearchParams();
  const [id, setId] = useState(params.get("doctor") ?? "");
  const selected = data.doctors.find((d) => d.id === id) ?? data.doctors[0];
  const schedule = useResource<
    Pick<Doctor, "week" | "exceptions" | "version"> & { bookings: Booking[] }
  >(selected ? "doctors/" + selected.id + "/schedule" : "");
  const [day, select] = useState(today);
  const [mode, setMode] = useState("");
  const first = day.slice(0, 7) + "-01";
  const last = shift(first, 32).slice(0, 7) + "-01";
  const start = shift(first, -weekday(first));
  const dates = Array.from({ length: 42 }, (_, i) => shift(start, i));
  if (!selected) return <p>Tambahkan dokter terlebih dahulu.</p>;
  if (!schedule.value) return <Loading {...schedule} />;
  const doc = { ...selected, ...schedule.value };
  const list = schedule.value.bookings;
  const affected = list.filter((b) => b.affected);
  const month = new Date(first).toLocaleDateString("id-ID", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
  return (
    <div className="space-y-6">
      <PageHeader
        title="Jadwal"
        description="Pilih tanggal untuk melihat slot praktik dalam WIB."
      >
        <Pick
          label="Dokter"
          value={doc.id}
          onChange={(e) => setId(e.target.value)}
        >
          {data.doctors.map((d) => (
            <option value={d.id} key={d.id}>
              {d.name}
              {!d.active && " (nonaktif)"}
            </option>
          ))}
        </Pick>
      </PageHeader>
      <div className="flex flex-wrap items-center gap-2">
        <Button
          size="icon"
          variant="outline"
          aria-label="Bulan sebelumnya"
          onClick={() => select(shift(first, -1))}
        >
          <IconChevronLeft />
        </Button>
        <Button variant="outline" onClick={() => select(today())}>
          Hari ini
        </Button>
        <Button
          size="icon"
          variant="outline"
          aria-label="Bulan berikutnya"
          onClick={() => select(last)}
        >
          <IconChevronRight />
        </Button>
        <span className="font-medium">{month}</span>
        <Button
          className="sm:ml-auto"
          disabled={!doc.active}
          variant="outline"
          onClick={() => setMode("week")}
        >
          Pola mingguan
        </Button>
        <Button
          disabled={!doc.active || day < today()}
          onClick={() => setMode("day")}
        >
          Ubah tanggal ini
        </Button>
      </div>
      <div className="grid gap-4 lg:grid-cols-[1fr_300px]">
        <Card className="block min-w-0 overflow-hidden p-0">
          <div className="grid grid-cols-7 border-b bg-muted/30">
            {days.map((d) => (
              <div
                className="py-3 text-center text-xs text-muted-foreground"
                key={d}
              >
                {d.slice(0, 3)}
              </div>
            ))}
          </div>
          <div className="grid grid-cols-7">
            {dates.map((d) => {
              const slots = hours(doc, d);
              const count = list.filter(
                (b) => b.day === d && !b.affected,
              ).length;
              return (
                <button
                  key={d}
                  aria-label={dateLabel(d)}
                  aria-pressed={d === day}
                  className={cn(
                    "flex min-h-20 min-w-0 flex-col items-start gap-2 border-r border-b p-1 text-xs hover:bg-muted sm:min-h-24 sm:p-2",
                    d.slice(0, 7) !== day.slice(0, 7) &&
                      "text-muted-foreground opacity-50",
                    d === day && "bg-primary/10 ring-1 ring-primary ring-inset",
                  )}
                  onClick={() => select(d)}
                >
                  <span
                    className={cn(
                      "grid size-6 place-items-center rounded-full",
                      d === today() && "bg-primary text-primary-foreground",
                    )}
                  >
                    {+d.slice(-2)}
                  </span>
                  <span
                    className={cn(
                      "w-full truncate rounded px-0.5 py-1 sm:px-1.5",
                      !slots.length
                        ? "bg-rose-500/10 text-rose-600"
                        : count
                          ? "bg-blue-500/10 text-blue-600"
                          : "bg-emerald-500/10 text-emerald-700 dark:text-emerald-400",
                    )}
                  >
                    {slots.length ? (
                      <>
                        {count}/{slots.length}
                        <span className="hidden xl:inline"> terisi</span>
                      </>
                    ) : (
                      "Libur"
                    )}
                  </span>
                  {doc.exceptions[d] && (
                    <span className="text-[10px]">Khusus</span>
                  )}
                </button>
              );
            })}
          </div>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>{dateLabel(day)}</CardTitle>
            <p className="text-sm text-muted-foreground">
              {days[weekday(day)]} ·{" "}
              {doc.exceptions[day] ? "Jadwal khusus" : "Pola mingguan"}
            </p>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            {!hours(doc, day).length && <p>Tidak ada jam praktik.</p>}
            {hours(doc, day).map((h) => {
              const booked = list.find((b) => b.day === day && b.hour === h);
              return (
                <div key={h} className="flex justify-between border-b pb-2">
                  <span>{h} WIB</span>
                  {booked ? (
                    <Link
                      className="underline"
                      href={"/bookings?code=" + booked.code}
                    >
                      {booked.code}
                    </Link>
                  ) : (
                    <span className="text-muted-foreground">
                      {day + "T" + h <= now() ? "Berlalu" : "Tersedia"}
                    </span>
                  )}
                </div>
              );
            })}
            {!!affected.length && (
              <h3 className="font-medium text-destructive">
                Perlu tindak lanjut
              </h3>
            )}
            {affected.map((b) => (
              <Link
                key={b.code}
                className="block underline"
                href={"/bookings?code=" + b.code}
              >
                {b.code} · {dateLabel(b.day)}
              </Link>
            ))}
            <Link className="block underline" href="/conversations">
              Riwayat notifikasi
            </Link>
          </CardContent>
        </Card>
      </div>
      {mode && (
        <Editor
          doc={doc}
          day={day}
          weekly={mode === "week"}
          close={() => setMode("")}
        />
      )}
    </div>
  );
}
function Editor({
  doc,
  day,
  weekly,
  close,
}: {
  doc: Doctor;
  day: string;
  weekly: boolean;
  close: () => void;
}) {
  const { save, busy } = useMutation();
  const [added, setAdded] = useState<Booking[]>([]);
  const [index, setIndex] = useState(weekday(day));
  const [slots, setSlots] = useState(
    weekly ? doc.week[index] : hours(doc, day),
  );
  const [time, setTime] = useState("08:00");
  const [restore, setRestore] = useState(false);
  const [preview, setPreview] = useState(false);
  async function submit(preview: boolean) {
    const payload = {
      ...(weekly ? { weekday: index || 7 } : { day }),
      version: doc.version,
      slots,
      restore,
      preview,
      affected: added.map((b) => b.id),
    };
    const result = await save<{ affected: Booking[] }>(
      "doctors/" + doc.id + "/schedule",
      "PUT",
      payload,
      preview ? "" : "Jadwal disimpan",
      () => setPreview(false),
    );
    if (!result) return;
    if (preview) {
      setAdded(result.affected);
      setPreview(true);
      return;
    }
    if (result.affected.length)
      toast.info(result.affected.length + " notifikasi belum dikirim");
    close();
  }
  return (
    <Modal
      title={
        preview
          ? "Tinjau perubahan"
          : weekly
            ? "Pola mingguan"
            : "Jadwal khusus"
      }
      description={
        doc.name +
        " · " +
        (weekly ? "Berlaku setiap " + days[index] : dateLabel(day))
      }
      close={close}
    >
      {preview ? (
        <>
          <p className="text-sm">
            {restore
              ? "Kembali ke pola mingguan"
              : slots.length
                ? slots.join(", ") + " WIB"
                : "Libur"}
          </p>
          <p className="text-sm">
            {added.length} booking baru terdampak. Notifikasi akan disimpan
            sebagai belum dikirim. Status tetap terkonfirmasi sampai admin
            menindaklanjuti.
          </p>
          {added.map((b) => (
            <p key={b.code}>
              {b.code} · {dateLabel(b.day)} · {b.hour}
            </p>
          ))}
          <Button variant="outline" onClick={() => setPreview(false)}>
            Kembali
          </Button>
          <Button disabled={busy} onClick={() => submit(false)}>
            Simpan jadwal
          </Button>
        </>
      ) : (
        <>
          {weekly && (
            <Pick
              label="Hari praktik"
              value={index}
              onChange={(e) => {
                setIndex(+e.target.value);
                setSlots(doc.week[+e.target.value]);
              }}
            >
              {days.map((d, i) => (
                <option value={i} key={d}>
                  {d}
                </option>
              ))}
            </Pick>
          )}
          <div className="flex flex-wrap gap-2">
            {slots.map((h) => (
              <Button
                key={h}
                variant="outline"
                aria-label={"Hapus " + h}
                onClick={() => {
                  setRestore(false);
                  setSlots(slots.filter((x) => x !== h));
                }}
              >
                {h}
                <IconX />
              </Button>
            ))}
            {!slots.length && <p>Libur</p>}
          </div>
          <div className="flex items-end gap-2">
            <Field
              type="time"
              label="Jam mulai (60 menit)"
              value={time}
              onChange={(e) => setTime(e.target.value)}
            />
            <Button
              variant="outline"
              onClick={() => {
                if (
                  !time ||
                  minutes(time) > 1380 ||
                  slots.some((h) => overlaps(h, time))
                )
                  return toast.error("Jam tidak valid atau bertabrakan.");
                setSlots([...slots, time].sort());
                setRestore(false);
              }}
            >
              Tambah slot
            </Button>
          </div>
          <Button
            variant="outline"
            onClick={() => {
              setSlots([]);
              setRestore(false);
            }}
          >
            Tandai libur
          </Button>
          {!weekly && (
            <Button
              variant="outline"
              onClick={() => {
                setRestore(true);
                setSlots(doc.week[index]);
              }}
            >
              Gunakan pola mingguan
            </Button>
          )}
          <Button disabled={busy} onClick={() => submit(true)}>
            Tinjau dampak
          </Button>
        </>
      )}
    </Modal>
  );
}
