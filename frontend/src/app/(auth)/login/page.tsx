"use client";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/clinic/ui";
import { ApiError, request } from "@/clinic/store";
export default function Login() {
  const [busy, pending] = useState(false);
  const [wrong, set] = useState("");
  return (
    <div className="space-y-6">
      <div className="space-y-1.5">
        <h1 className="text-2xl font-semibold tracking-tight">
          Selamat datang kembali
        </h1>
        <p className="text-sm text-muted-foreground">
          Masuk untuk mengelola klinik.
        </p>
      </div>
      <form
        method="post"
        className="space-y-4"
        onSubmit={async (e) => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          pending(true);
          try {
            await request("session", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                login: form.get("email"),
                password: form.get("password"),
              }),
            });
            location.replace("/dashboard");
          } catch (e) {
            set(e instanceof ApiError ? e.message : "Server tidak tersedia.");
            pending(false);
          }
        }}
      >
        <Field
          label="Email"
          name="email"
          autoComplete="username"
          type="email"
          required
        />
        <Field
          label="Kata sandi"
          name="password"
          autoComplete="current-password"
          type="password"
        />
        {wrong && (
          <p className="text-sm text-destructive" role="alert">
            {wrong}
          </p>
        )}
        <Button disabled={busy} className="w-full">
          Masuk
        </Button>
      </form>
    </div>
  );
}
