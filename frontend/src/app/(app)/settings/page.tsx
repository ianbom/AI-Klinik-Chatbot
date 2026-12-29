"use client";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardHeader,
  CardTitle,
  CardContent,
  CardDescription,
} from "@/components/ui/card";
import { useThemeConfig } from "@/components/theme-customizer";
import { PageHeader } from "@/components/page-header";
import { Field } from "@/clinic/ui";
import type { Settings as ClinicSettings } from "@/clinic/model";
import { useClinic, useMutation, useResource } from "@/clinic/store";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { IconBuildingHospital, IconPalette } from "@tabler/icons-react";
export default function Settings() {
  const { data } = useClinic();
  const { save, busy } = useMutation();
  const { value: connection } = useResource<ClinicSettings>(
    "settings",
    "",
    15000,
  );
  const [tab, set] = useState("Klinik");
  const { setOpen } = useThemeConfig();
  return (
    <div className="space-y-6">
      <PageHeader
        title="Pengaturan"
        description="Informasi klinik, chatbot dan tampilan dashboard."
      />
      <Tabs value={tab} onValueChange={set} className="gap-6">
        <div className="overflow-x-auto">
          <TabsList>
            <TabsTrigger value="Klinik">
              <IconBuildingHospital />
              Klinik
            </TabsTrigger>
            <TabsTrigger value="Tampilan">
              <IconPalette />
              Tampilan
            </TabsTrigger>
          </TabsList>
        </div>
        <TabsContent value={tab}>
          <Card>
            <CardHeader>
              <CardTitle>{tab}</CardTitle>
              <CardDescription>
                {
                  {
                    Klinik: "Informasi publik yang digunakan chatbot.",
                    Tampilan: "Warna, tema dan tata letak sidebar.",
                  }[tab]
                }
              </CardDescription>
            </CardHeader>
            <CardContent>
              {tab === "Klinik" ? (
                <form
                  className="grid gap-4"
                  onSubmit={(e) => {
                    e.preventDefault();
                    const fields = new FormData(e.currentTarget);
                    const settings = {
                      name: String(fields.get("name")).trim(),
                      enabled: fields.has("enabled"),
                      info: String(fields.get("info")).trim(),
                      greeting: String(fields.get("greeting")).trim(),
                    };
                    if (
                      [settings.name, settings.greeting, settings.info].some(
                        (s) => !s,
                      )
                    )
                      return toast.error("Semua bidang wajib diisi.");
                    void save(
                      "settings",
                      "PUT",
                      settings,
                      "Pengaturan disimpan",
                    );
                  }}
                >
                  <Field
                    label="Nama klinik"
                    name="name"
                    defaultValue={data.settings.name}
                  />
                  <Field
                    label="Informasi publik"
                    name="info"
                    defaultValue={data.settings.info}
                  />
                  <Field
                    label="Salam chatbot"
                    name="greeting"
                    defaultValue={data.settings.greeting}
                  />
                  <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border p-4 text-sm">
                    <label className="flex items-center gap-2 font-medium">
                      <input
                        type="checkbox"
                        name="enabled"
                        defaultChecked={data.settings.enabled}
                      />{" "}
                      Chatbot WhatsApp aktif
                    </label>
                    <span role="status" className="text-muted-foreground">
                      {!connection
                        ? "Memeriksa koneksi…"
                        : !connection.worker
                          ? "Worker tidak aktif"
                          : connection.connected
                            ? "Fonnte terhubung"
                            : "Fonnte tidak terhubung"}
                    </span>
                  </div>
                  <Button disabled={busy} className="justify-self-end">
                    Simpan perubahan
                  </Button>
                </form>
              ) : (
                <Button onClick={() => setOpen(true)}>Atur tampilan</Button>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
