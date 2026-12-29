"use client";
import { useState } from "react";
import { IconPlus } from "@tabler/icons-react";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { useClinic } from "./store";
import {
  available,
  dateLabel,
  labels,
  notify,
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
  const { data, save } = useClinic();
  const [doctor, choose] = useState(
    existing?.doctor ?? data.doctors.find((d) => d.active)?.id ?? 0,
  );
  const [day, setDay] = useState(
    existing && existing.day >= today() ? existing.day : today(),
  );
  const [hour, setHour] = useState("");
  const [phone, setPhone] = useState(existing?.phone ?? "");
  const [pid, setId] = useState(existing?.patient.toString() ?? "");
  const [draft, setDraft] = useState(blank(data.patients.length));
  const [review, setReview] = useState(false);
  const [result, setResult] = useState("");
  const doc = data.doctors[doctor];
  const slots = available(doc, day, data.bookings, existing?.code).filter(
    (h) =>
      !(
        existing &&
        day === existing.day &&
        doctor === existing.doctor &&
        h === existing.hour
      ),
  );
  const patient = pid === "new" ? draft : data.patients[Number(pid)];
  function submit(e: React.FormEvent) {
    e.preventDefault();
    const number = phone.trim().replace(/^\+?62|^0/, "62");
    if (!/^628\d{7,12}$/.test(number))
      return toast.error("Masukkan nomor WhatsApp Indonesia yang valid.");
    const error = patientError(patient, data.patients);
    if (error) return toast.error(error);
    if (
      !hour ||
      !available(doc, day, data.bookings, existing?.code).includes(hour)
    ) {
      setReview(false);
      setHour("");
      return toast.error("Slot tidak tersedia. Pilih jam lain.");
    }
    if (!review) return setReview(true);
    const code = existing?.code ?? "BK-" + (10001 + data.bookings.length);
    const booking: Booking = {
      doctor,
      day,
      hour,
      patient: patient.id,
      phone: number,
      code,
      status: "confirmed",
      affected: false,
    };
    const notice = `Booking ${code} ${existing ? "dipindahkan" : "terkonfirmasi"} untuk ${doc.name}, ${dateLabel(day)} pukul ${hour} WIB.`;
    save(
      {
        bookings: existing
          ? data.bookings.map((b) => (b.code === code ? booking : b))
          : [booking, ...data.bookings],
        patients: pid === "new" ? [...data.patients, draft] : data.patients,
        chats: notify(data.chats, number, notice),
      },
      existing ? "Memindahkan booking" : "Membuat booking",
      code,
    );
    setResult(code);
  }
  if (result)
    return (
      <Modal
        title="Booking berhasil"
        close={close}
        description="Notifikasi WhatsApp disimulasikan."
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
              <strong>{patient.name}</strong>
              <p>NIK •••• {patient.nik.slice(-4)}</p>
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
                  choose(+e.target.value);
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
                {!slots.length && (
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
                    {data.patients.map((p) => (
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
        <Button type="submit" disabled={!hour}>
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
  const { data, save } = useClinic();
  const [move, setMove] = useState(false);
  const [status, setStatus] = useState<Status>("confirmed");
  if (move) return <BookingForm existing={b} close={close} />;
  return (
    <Modal
      title={b.code}
      close={close}
      description={data.patients[b.patient].name + " · " + b.phone}
    >
      <div className="space-y-2 text-sm">
        <p>{data.doctors[b.doctor].name}</p>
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
            disabled={status === "confirmed"}
            onClick={() => {
              save(
                {
                  bookings: data.bookings.map((row) =>
                    row.code === b.code
                      ? { ...b, status, affected: false }
                      : row,
                  ),
                  chats:
                    status === "cancelled"
                      ? notify(
                          data.chats,
                          b.phone,
                          `Booking ${b.code} dibatalkan oleh admin.`,
                        )
                      : data.chats,
                },
                "Mengubah status",
                b.code + " · " + labels[status],
              );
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
