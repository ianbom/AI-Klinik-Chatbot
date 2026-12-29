"use client";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
  DialogHeader,
} from "@/components/ui/dialog";
import { labels, today, type Patient, type Status } from "./model";

export function Modal({
  title,
  description = "Gunakan hanya data sintetis selama demo.",
  close,
  children,
}: {
  title: string;
  description?: string;
  close: () => void;
  children: React.ReactNode;
}) {
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open) close();
      }}
    >
      <DialogContent className="max-h-[90dvh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{description}</DialogDescription>
        </DialogHeader>
        {children}
      </DialogContent>
    </Dialog>
  );
}
export function Field({
  label,
  ...props
}: React.ComponentProps<typeof Input> & { label: string }) {
  return (
    <label className="grid min-w-0 gap-2 text-sm font-medium">
      {label}
      <Input required {...props} />
    </label>
  );
}
export function Pick({
  label,
  children,
  ...props
}: React.ComponentProps<"select"> & { label: string }) {
  return (
    <select
      aria-label={label}
      className="h-9 min-w-0 max-w-full truncate rounded-lg border border-input bg-background px-3 text-sm shadow-xs focus-visible:ring-2 focus-visible:ring-ring"
      {...props}
    >
      {children}
    </select>
  );
}
export function StatusBadge({ status }: { status: Status }) {
  return (
    <Badge
      variant="secondary"
      className={
        {
          confirmed: "bg-blue-500/10 text-blue-600 dark:text-blue-400",
          completed: "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
          cancelled: "bg-rose-500/10 text-rose-600 dark:text-rose-400",
          no_show: "bg-amber-500/10 text-amber-600 dark:text-amber-400",
        }[status]
      }
    >
      {labels[status]}
    </Badge>
  );
}
export function blank(id: number): Patient {
  return {
    id,
    name: "",
    gender: "",
    birth_date: "",
    nik: "",
    address: "",
    version: 1,
  };
}
export function PatientFields({
  value: p,
  onChange: set,
}: {
  value: Patient;
  onChange: (p: Patient) => void;
}) {
  return (
    <>
      <Field
        label="Nama lengkap"
        value={p.name}
        onChange={(e) => set({ ...p, name: e.target.value })}
      />
      <Field
        label="NIK"
        inputMode="numeric"
        maxLength={16}
        pattern="[0-9]{16}"
        placeholder="16 digit"
        value={p.nik}
        onChange={(e) => set({ ...p, nik: e.target.value })}
      />
      <div className="grid gap-3 sm:grid-cols-2">
        <Field
          label="Tanggal lahir"
          type="date"
          max={today()}
          value={p.birth_date}
          onChange={(e) => set({ ...p, birth_date: e.target.value })}
        />
        <label className="grid gap-2 text-sm font-medium">
          Jenis kelamin
          <Pick
            required
            label="Jenis kelamin"
            value={p.gender}
            onChange={(e) => set({ ...p, gender: e.target.value })}
          >
            <option value="">Pilih</option>
            <option>Laki-laki</option>
            <option>Perempuan</option>
          </Pick>
        </label>
      </div>
      <Field
        label="Alamat"
        value={p.address}
        onChange={(e) => set({ ...p, address: e.target.value })}
      />
    </>
  );
}
export function Confirm({
  label,
  onConfirm,
}: {
  label: string;
  onConfirm: () => void;
}) {
  const [open, set] = useState(false);
  return open ? (
    <div className="flex flex-wrap items-center gap-2">
      <span className="text-sm">{label}?</span>
      <Button type="button" variant="outline" onClick={() => set(false)}>
        Batal
      </Button>
      <Button
        type="button"
        onClick={() => {
          set(false);
          onConfirm();
        }}
      >
        Ya, lanjutkan
      </Button>
    </div>
  ) : (
    <Button type="button" variant="outline" onClick={() => set(true)}>
      {label}
    </Button>
  );
}
