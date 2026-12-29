"use client";
import { useState } from "react";
import { IconArrowLeft, IconMessageCircle } from "@tabler/icons-react";
import { Input } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { useClinic } from "@/clinic/store";
import { cn } from "@/lib/utils";
import { dateLabel } from "@/clinic/model";
const mask = (phone: string) =>
  "+" + phone.slice(0, 4) + " •••• " + phone.slice(-4);
export default function Conversations() {
  const { data } = useClinic();
  const [phone, select] = useState("");
  const [query, search] = useState("");
  const list = data.chats.filter((c) =>
    c.phone.includes(query.replace(/\D/g, "").replace(/^0/, "62")),
  );
  const current = list.find((c) => c.phone === phone) ?? list[0];
  return (
    <Card className="grid h-[calc(100dvh-9rem)] grid-cols-1 grid-rows-1 overflow-hidden p-0 md:grid-cols-[320px_1fr]">
      <div
        className={cn(
          "min-h-0 flex-col border-r md:flex",
          phone ? "hidden" : "flex",
        )}
      >
        <div className="space-y-3 border-b p-4">
          <h1 className="text-lg font-semibold">Percakapan</h1>
          <Input
            type="tel"
            placeholder="Cari nomor WhatsApp…"
            aria-label="Cari nomor WhatsApp"
            value={query}
            onChange={(e) => {
              search(e.target.value);
              select("");
            }}
          />
        </div>
        <div className="overflow-y-auto p-2">
          {!list.length && (
            <p className="p-3 text-sm">Nomor tidak ditemukan.</p>
          )}
          {list.map((c) => (
            <button
              key={c.phone}
              className={cn(
                "flex w-full items-center gap-3 rounded-lg p-3 text-left hover:bg-muted",
                current === c && "bg-muted",
              )}
              onClick={() => select(c.phone)}
            >
              <Avatar>
                <AvatarFallback>
                  <IconMessageCircle size={18} />
                </AvatarFallback>
              </Avatar>
              <span className="grid min-w-0 flex-1 gap-1">
                <span className="flex justify-between text-sm font-medium">
                  {mask(c.phone)}
                  <small>{c.messages.at(-1)?.time.slice(11)}</small>
                </span>
                <span className="truncate text-xs text-muted-foreground">
                  {c.messages.at(-1)?.text}
                </span>
              </span>
            </button>
          ))}
        </div>
      </div>
      {current && (
        <div
          className={cn(
            "min-h-0 min-w-0 flex-col md:flex",
            phone ? "flex" : "hidden",
          )}
        >
          <div className="flex items-center gap-3 border-b p-4">
            <Button
              aria-label="Kembali"
              className="md:hidden"
              size="icon"
              variant="ghost"
              onClick={() => select("")}
            >
              <IconArrowLeft />
            </Button>
            <div>
              <h2 className="text-sm font-semibold">{mask(current.phone)}</h2>
              <p className="text-xs text-muted-foreground">
                WhatsApp · Hanya baca
              </p>
            </div>
          </div>
          <div
            className="flex-1 space-y-3 overflow-y-auto p-4"
            key={current.phone}
            ref={(el) => {
              if (el) el.scrollTop = el.scrollHeight;
            }}
          >
            {current.messages.map((m, i) => (
              <div key={i}>
                {m.time.slice(0, 10) !==
                  current.messages[i - 1]?.time.slice(0, 10) && (
                  <p className="my-4 text-center text-xs text-muted-foreground">
                    {dateLabel(m.time.slice(0, 10))}
                  </p>
                )}
                <div
                  className={cn(
                    "w-fit max-w-[75%] rounded-2xl px-3.5 py-2 text-sm shadow-sm",
                    m.incoming
                      ? "rounded-bl-sm bg-muted"
                      : "ml-auto rounded-br-sm bg-primary text-primary-foreground",
                  )}
                >
                  {m.text}
                  <p className="mt-1 text-right text-[11px] opacity-80">
                    {m.time.slice(11)} WIB{" "}
                    {m.delivery && "· " + m.delivery + " (simulasi)"}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  );
}
