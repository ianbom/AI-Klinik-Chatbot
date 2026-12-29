"use client";
import { useState, useCallback } from "react";
import { IconArrowLeft, IconMessageCircle } from "@tabler/icons-react";
import { Input } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { useResource, Loading } from "@/clinic/store";
import { cn } from "@/lib/utils";
import { dateLabel, type Page, type Chat, type Message } from "@/clinic/model";
export default function Conversations() {
  const [phone, select] = useState("");
  const [query, search] = useState("");
  const [page, setPage] = useState(1);
  const [messagesPage, older] = useState(1);
  const chats = useResource<Page<Chat>>(
    "conversations?page=" + page,
    query,
    5000,
  );
  const list = chats.value?.items ?? [];
  const current = list.find((c) => c.id === phone) ?? list[0];
  const thread = useResource<Page<Message>>(
    current
      ? "conversations/" + current.id + "/messages?page=" + messagesPage
      : "",
    "",
    5000,
  );
  const messages = thread.value?.items ?? [];
  const scroll = useCallback(
    (el: HTMLDivElement | null) => {
      if (el && messagesPage === 1 && messages.length)
        el.scrollTop = el.scrollHeight;
    },
    [messagesPage, messages.length],
  );
  return (
    <Card className="grid h-[calc(100dvh-9rem)] grid-cols-1 grid-rows-1 overflow-hidden p-0 md:grid-cols-[320px_minmax(0,1fr)]">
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
              setPage(1);
              older(1);
              select("");
            }}
          />
        </div>
        <div className="overflow-y-auto p-2">
          {!list.length && !chats.loading && !chats.error && (
            <p className="p-3 text-sm">Belum ada percakapan.</p>
          )}
          {(chats.error || chats.loading) && <Loading {...chats} />}
          {list.map((c) => (
            <button
              key={c.id}
              className={cn(
                "flex w-full items-center gap-3 rounded-lg p-3 text-left hover:bg-muted",
                current === c && "bg-muted",
              )}
              onClick={() => {
                select(c.id);
                older(1);
              }}
            >
              <Avatar>
                <AvatarFallback>
                  <IconMessageCircle size={18} />
                </AvatarFallback>
              </Avatar>
              <span className="grid min-w-0 flex-1 gap-1">
                <span className="flex justify-between text-sm font-medium">
                  {c.phone}
                  <small>{c.time}</small>
                </span>
                <span className="line-clamp-2 text-xs whitespace-pre-wrap text-muted-foreground [overflow-wrap:anywhere]">
                  {c.text}
                </span>
              </span>
            </button>
          ))}
          {page > 1 && (
            <Button
              onClick={() => {
                setPage(page - 1);
                older(1);
              }}
            >
              Sebelumnya
            </Button>
          )}
          {page * 30 < (chats.value?.total ?? 0) && (
            <Button
              onClick={() => {
                setPage(page + 1);
                older(1);
              }}
            >
              Berikutnya
            </Button>
          )}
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
              <h2 className="text-sm font-semibold">{current.phone}</h2>
              <p className="text-xs text-muted-foreground">
                WhatsApp · Hanya baca
              </p>
            </div>
          </div>
          {(thread.error || thread.loading) && <Loading {...thread} />}
          <div>
            {messagesPage > 1 && (
              <Button onClick={() => older(messagesPage - 1)}>
                Lebih baru
              </Button>
            )}
            {messagesPage * 50 < (thread.value?.total ?? 0) && (
              <Button onClick={() => older(messagesPage + 1)}>
                Lebih lama
              </Button>
            )}
          </div>
          <div
            className="flex-1 space-y-3 overflow-y-auto p-4"
            key={current.id}
            ref={scroll}
          >
            {messages.map((m, i) => (
              <div key={i}>
                {m.time.slice(0, 10) !== messages[i - 1]?.time.slice(0, 10) && (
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
                  <div className="whitespace-pre-wrap [overflow-wrap:anywhere]">
                    {m.text}
                  </div>
                  <p className="mt-1 text-right text-[11px] opacity-80">
                    {m.time.slice(11)} WIB {m.delivery && "· " + m.delivery}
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
