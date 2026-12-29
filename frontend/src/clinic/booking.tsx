"use client";
import { useState } from "react";
import { IconPlus } from "@tabler/icons-react";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { useClinic, useResource, useMutation, Loading } from "./store";
import {
  type PatientRow,
  type Page,
  dateLabel,
  labels,
  patientError,
  shift,
  today,
  type Booking,
  type Status,
} from "./model";
import { blank, Field, Modal, PatientFields, Pick, StatusBadge } from "./ui";

export function NewBooking() {
  const [open, set] = useState(false);
  return (
    <>
      <Button onClick={() => set(true)}>
        <IconPlus />
        Buat Booking
      </Button>
      {open && <BookingForm close={() => set(false)} />}
    </>
  );
}
export function BookingForm({
  existing,
  close,
}: {
  existing?: Booking;
  close: () => void;
}) {
  const { data } = useClinic();
  const { save, busy } = useMutation();
  const [doctor, choose] = useState(
    existing?.doctor ?? data.doctors.find((d) => d.active)?.id ?? "",
  );
  const [day, setDay] = useState(
    existing && existing.day >= today() ? existing.day : today(),
  );
  const [hour, setHour] = useState("");
  const [phone, setPhone] = useState(existing?.phone ?? "");
  const [pid, setId] = useState(existing?.patient.toString() ?? "");
  const [draft, setDraft] = useState(blank(""));
  const [review, setReview] = useState(false);
  const [result, setResult] = useState("");
  const [q, search] = useState("");
  const [requestId] = useState(() => crypto.randomUUID());
  const patients = useResource<Page<PatientRow>>(
    existing ? "" : "patients?limit=100",
    q,
  );
  const list = patients.value?.items ?? [];
  const doc = data.doctors.find((d) => d.id === doctor);
  const options = useResource<string[]>(
    doctor && day
      ? "doctors/" +
          doctor +
          "/availability?day=" +
          day +
          (existing ? "&ignore=" + existing.id : "")
      : "",
  );
  const slots = (options.value ?? []).filter(
    (h) =>
      !(
        existing &&
        day === existing.day &&
        doctor === existing.doctor &&
        h === existing.hour
      ),
  );
  const patient = pid === "new" ? draft : list.find((p) => p.id === pid);
  if (!doc)
    return (
      <Modal
        title="Buat Booking"
        close={close}
        description="Aktifkan dokter dan atur jadwal terlebih dahulu."
      >
        <Button onClick={close}>Kembali</Button>
      </Modal>
    );
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    const number = phone.trim().replace(/^\+?62|^0/, "62");
    if (!/^628\d{7,12}$/.test(number))
      return toast.error("Masukkan nomor WhatsApp Indonesia yang valid.");
    if (!existing && !patient) return toast.error("Pilih pasien.");
    const error = pid === "new" && patientError(draft);
    if (error) return toast.error(error);
    if (!slots.includes(hour)) return toast.error("Pilih slot yang tersedia.");
    if (!review) return setReview(true);
    const { name, nik, birth_date, gender, address } = draft;
    const choice = { doctor, day, hour };
    const body = existing
      ? choice
      : {
          ...choice,
          request_id: requestId,
          phone: number,
          ...(pid === "new"
            ? { new_patient: { name, nik, birth_date, gender, address } }
            : { patient: pid }),
        };
    const booked = await save<{ code: string }>(
      existing ? "bookings/" + existing.id : "bookings",
      existing ? "PATCH" : "POST",
      body,
      existing ? "Jadwal dipindahkan" : "Booking dibuat",
      () => {
        setReview(false);
        setHour("");
        options.retry();
      },
    );
    if (booked) setResult(booked.code);
  }
  if (result)
    return (
      <Modal
        title="Booking berhasil"
        close={close}
        description="Notifikasi tersimpan dan belum dikirim."
      >
        <strong className="text-xl">{result}</strong>
        <p>
          {doc.name} · {dateLabel(day)}, {hour} WIB
        </p>
        <Button onClick={close}>Selesai</Button>
      </Modal>
    );
  return (
    <Modal
      title={
        review
          ? "Konfirmasi booking"
          : existing
            ? "Pindah jadwal"
            : "Buat Booking"
      }
      close={close}
    >
      <form className="grid gap-4" onSubmit={submit}>
        {review ? (
          <>
            <div className="space-y-2 rounded-lg border p-4 text-sm">
              <strong>{existing?.customer ?? patient?.name}</strong>
              {patient && <p>NIK •••• {patient.nik.slice(-4)}</p>}
              <p>{phone}</p>
              <p>
                {doc.name} · {doc.specialty}
              </p>
              <p>
                {dateLabel(day)} · {hour} WIB
              </p>
            </div>
            <Button
              type="button"
              variant="outline"
              onClick={() => setReview(false)}
            >
              Kembali
            </Button>
          </>
        ) : (
          <>
            <label className="grid gap-2 text-sm font-medium">
              Dokter
              <Pick
                label="Dokter"
                value={doctor}
                onChange={(e) => {
                  choose(e.target.value);
                  setHour("");
                }}
              >
                {data.doctors.map((d) => (
                  <option key={d.id} disabled={!d.active} value={d.id}>
                    {d.name} · {d.specialty}
                  </option>
                ))}
              </Pick>
            </label>
            <Field
              label="Tanggal konsultasi"
              type="date"
              min={today()}
              max={shift(today(), 14)}
              value={day}
              onChange={(e) => {
                setDay(e.target.value);
                setHour("");
              }}
            />
            <fieldset>
              <legend className="mb-2 text-sm font-medium">
                Jam praktik (WIB)
              </legend>
              <div className="flex flex-wrap gap-2">
                {(options.loading || options.error) && <Loading {...options} />}
                {slots.map((h) => (
                  <Button
                    type="button"
                    size="sm"
                    aria-pressed={hour === h}
                    variant={hour === h ? "default" : "outline"}
                    key={h}
                    onClick={() => setHour(h)}
                  >
                    {h}
                  </Button>
                ))}
                {!options.loading && !options.error && !slots.length && (
                  <p className="text-sm text-muted-foreground">
                    Tidak ada slot tersedia. Pilih tanggal atau dokter lain.
                  </p>
                )}
              </div>
            </fieldset>
            {!existing && (
              <>
                <Field
                  type="tel"
                  label="WhatsApp pemesan"
                  value={phone}
                  placeholder="08…"
                  onChange={(e) => setPhone(e.target.value)}
                />
                <Field
                  label="Cari pasien"
                  required={false}
                  placeholder="Nama atau NIK"
                  value={q}
                  onChange={(e) => {
                    search(e.target.value);
                    setId("");
                  }}
                />
                {patients.error && <Loading {...patients} />}
                {(patients.value?.total ?? 0) > 100 && (
                  <p className="text-sm">
                    Menampilkan 100 pasien pertama. Persempit pencarian.
                  </p>
                )}
                <label className="grid gap-2 text-sm font-medium">
                  Pasien
                  <Pick
                    label="Pasien"
                    required
                    value={pid}
                    onChange={(e) => setId(e.target.value)}
                  >
                    <option value="">Pilih pasien</option>
                    <option value="new">+ Pasien baru</option>
                    {list.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name} · ••••{p.nik.slice(-4)}
                      </option>
                    ))}
                  </Pick>
                </label>
                {pid === "new" && (
                  <PatientFields value={draft} onChange={setDraft} />
                )}
              </>
            )}
          </>
        )}
        <Button type="submit" disabled={busy || !hour}>
          {review ? "Konfirmasi" : "Tinjau booking"}
        </Button>
      </form>
    </Modal>
  );
}

export function Details({
  booking: b,
  close,
}: {
  booking: Booking;
  close: () => void;
}) {
  const { save, busy } = useMutation();
  const [move, setMove] = useState(false);
  const [status, setStatus] = useState<Status>("confirmed");
  if (move) return <BookingForm existing={b} close={close} />;
  return (
    <Modal
      title={b.code}
      close={close}
      description={b.customer + " · " + b.phone}
    >
      <div className="space-y-2 text-sm">
        <p>{b.doctor_name}</p>
        <p>
          {dateLabel(b.day)}, {b.hour} WIB
        </p>
        <StatusBadge status={b.status} />
        {b.affected && (
          <p className="text-destructive">
            Jadwal berubah. Pindahkan atau batalkan booking ini.
          </p>
        )}
      </div>
      {b.status === "confirmed" && (
        <>
          <Button variant="outline" onClick={() => setMove(true)}>
            Pindah jadwal
          </Button>
          <Pick
            label="Status baru"
            value={status}
            onChange={(e) => setStatus(e.target.value as Status)}
          >
            {Object.entries(labels).map(([key, label]) => (
              <option key={key} value={key}>
                {label}
              </option>
            ))}
          </Pick>
          <Button
            disabled={busy || status === "confirmed"}
            onClick={async () => {
              if (
                !(await save(
                  "bookings/" + b.id,
                  "PATCH",
                  { status },
                  "Status diperbarui",
                ))
              )
                return;
              close();
            }}
          >
            {status === "confirmed"
              ? "Simpan status"
              : "Konfirmasi · " + labels[status]}
          </Button>
        </>
      )}
    </Modal>
  );
}
