"use client";

import { useState } from "react";
import { format, parseISO } from "date-fns";
import { id } from "date-fns/locale";
import { useDayPicker, type DropdownProps } from "react-day-picker";
import { CalendarIcon } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Calendar } from "@/components/ui/calendar";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
  DialogHeader,
} from "@/components/ui/dialog";
import { dateLabel, labels, today, type Patient, type Status } from "./model";

export function Modal({
  title,
  description = "Periksa kembali data sebelum menyimpan.",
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
  value,
  onChange,
  options,
  all,
  placeholder,
  required,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: { value: string; label: string; disabled?: boolean }[];
  all?: string;
  placeholder?: string;
  required?: boolean;
}) {
  return (
    <Select
      required={required}
      value={value || (all ? "__all" : "")}
      onValueChange={(next) => onChange(next === "__all" ? "" : next)}
    >
      <SelectTrigger
        aria-label={label}
        className="min-w-0 max-w-full data-[size=default]:h-9 in-[label]:w-full [&_[data-slot=select-value]]:truncate"
      >
        <SelectValue placeholder={placeholder} />
      </SelectTrigger>
      <SelectContent
        position="popper"
        align="start"
        className="max-w-[calc(100vw-2rem)]"
      >
        {all && <SelectItem value="__all">{all}</SelectItem>}
        {options.map((item) => (
          <SelectItem
            key={item.value}
            value={item.value}
            disabled={item.disabled}
          >
            {item.label}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

export const genders = ["Laki-laki", "Perempuan"].map((value) => ({
  value,
  label: value,
}));

function CalendarDropdown({
  options = [],
  value,
  year = false,
}: DropdownProps & { year?: boolean }) {
  const { months, goToMonth } = useDayPicker();
  const month = months[0].date;
  return (
    <Pick
      label={year ? "Tahun" : "Bulan"}
      value={String(value)}
      options={options.map((o) => ({ ...o, value: String(o.value) }))}
      onChange={(v) =>
        goToMonth(
          new Date(
            year ? Number(v) : month.getFullYear(),
            year ? month.getMonth() : Number(v),
            1,
          ),
        )
      }
    />
  );
}

const calendarComponents = {
  MonthsDropdown: CalendarDropdown,
  YearsDropdown: (props: DropdownProps) => <CalendarDropdown {...props} year />,
};

export function DatePicker({
  label,
  value,
  onChange,
  min,
  max,
  filter = false,
}: {
  label: string;
  value: string;
  onChange: (day: string) => void;
  min?: string;
  max?: string;
  filter?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const now = parseISO(today());
  const selected = value ? parseISO(value) : undefined;
  const start = min
    ? parseISO(min)
    : new Date(Math.min(1900, selected?.getFullYear() ?? 1900), 0, 1);
  const end = max
    ? parseISO(max)
    : new Date(
        Math.max(now.getFullYear() + 10, selected?.getFullYear() ?? 0),
        11,
        31,
      );
  function select(day: string) {
    onChange(day);
    setOpen(false);
  }
  return (
    <div className="grid min-w-0 gap-2 text-sm font-medium">
      {!filter && <span>{label}</span>}
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <Button
            type="button"
            variant="outline"
            aria-label={label}
            className="justify-between font-normal"
          >
            {value
              ? dateLabel(value)
              : filter
                ? "Semua tanggal"
                : "Pilih tanggal"}
            <CalendarIcon className="text-muted-foreground" />
          </Button>
        </PopoverTrigger>
        <PopoverContent
          align="start"
          aria-label={label}
          className="w-auto max-h-(--radix-popover-content-available-height) overflow-y-auto p-0"
        >
          <Calendar
            mode="single"
            locale={id}
            labels={{
              labelNav: () => "Navigasi kalender",
              labelPrevious: () => "Bulan sebelumnya",
              labelNext: () => "Bulan berikutnya",
              labelDayButton: (date) =>
                format(date, "EEEE, d MMMM yyyy", { locale: id }),
            }}
            today={now}
            selected={selected}
            defaultMonth={selected ?? now}
            startMonth={start}
            endMonth={end}
            disabled={[{ before: start }, { after: end }]}
            captionLayout={min ? "label" : "dropdown"}
            components={calendarComponents}
            className="[--cell-size:--spacing(9)]"
            autoFocus
            required
            onSelect={(day) => select(format(day, "yyyy-MM-dd"))}
          />
          {filter && value && (
            <Button
              type="button"
              variant="ghost"
              className="mb-1"
              onClick={() => select("")}
            >
              Hapus filter tanggal
            </Button>
          )}
        </PopoverContent>
      </Popover>
    </div>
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
export function blank(id: string): Patient {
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
        <DatePicker
          label="Tanggal lahir"
          max={today()}
          value={p.birth_date}
          onChange={(birth_date) => set({ ...p, birth_date })}
        />
        <label className="grid gap-2 text-sm font-medium">
          Jenis kelamin
          <Pick
            required
            label="Jenis kelamin"
            placeholder="Pilih"
            value={p.gender}
            onChange={(gender) => set({ ...p, gender })}
            options={genders}
          />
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
