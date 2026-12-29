"use client";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/clinic/ui";
import { currentUser, useClinic } from "@/clinic/store";
export default function Login() {
  const { login } = useClinic();
  const [wrong, set] = useState(false);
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
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          if (
            form.get("email") === currentUser.email &&
            form.get("password") === "demo123"
          )
            login();
          else set(true);
        }}
      >
        <Field
          label="Email"
          name="email"
          autoComplete="username"
          type="email"
          defaultValue={currentUser.email}
        />
        <Field
          label="Kata sandi"
          name="password"
          autoComplete="current-password"
          type="password"
        />
        {wrong && (
          <p className="text-sm text-destructive" role="alert">
            Email atau kata sandi salah.
          </p>
        )}
        <Button className="w-full">Masuk</Button>
      </form>
      <p className="text-center text-sm text-muted-foreground">
        Akun demo · {currentUser.email} / demo123
      </p>
    </div>
  );
}
