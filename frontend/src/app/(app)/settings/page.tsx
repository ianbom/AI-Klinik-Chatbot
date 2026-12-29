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
import { Field, Confirm } from "@/clinic/ui";
import { useClinic } from "@/clinic/store";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import {
  IconBuildingHospital,
  IconPalette,
  IconDatabase,
} from "@tabler/icons-react";
export default function Settings() {
  const { data, save, reset } = useClinic();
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
            <TabsTrigger value="Data demo">
              <IconDatabase />
              Data demo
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
                    "Data demo":
                      "Semua perubahan pada data sintetis di tab ini akan dikembalikan ke kondisi awal.",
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
                      info: String(fields.get("info")).trim(),
                      greeting: String(fields.get("greeting")).trim(),
                    };
                    if (Object.values(settings).some((s) => !s))
                      return toast.error("Semua bidang wajib diisi.");
                    save({ settings }, "Menyimpan pengaturan klinik");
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
                  <Button className="justify-self-end">Simpan perubahan</Button>
                </form>
              ) : tab === "Tampilan" ? (
                <Button onClick={() => setOpen(true)}>Atur tampilan</Button>
              ) : (
                <Confirm
                  label="Reset data demo"
                  onConfirm={() => {
                    reset();
                    set("Klinik");
                  }}
                />
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
