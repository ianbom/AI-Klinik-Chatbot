import { IconSparkles, IconSelector } from "@tabler/icons-react";
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar,
} from "@/components/ui/sidebar";
import { useClinic } from "@/clinic/store";
import Link from "next/link";
export function TeamSwitcher() {
  const { data } = useClinic(),
    { setOpenMobile } = useSidebar();
  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <SidebarMenuButton asChild size="lg">
          <Link href="/settings" onClick={() => setOpenMobile(false)}>
            <div className="flex aspect-square size-9 items-center justify-center rounded-lg bg-primary text-primary-foreground">
              <IconSparkles className="size-5" />
            </div>
            <div className="grid flex-1 text-left leading-tight">
              <span className="truncate font-semibold tracking-tight">
                {data.settings.name}
              </span>
              <span className="truncate text-xs text-muted-foreground">
                Administrasi
              </span>
            </div>
            <IconSelector className="ml-auto size-4 text-muted-foreground" />
          </Link>
        </SidebarMenuButton>
      </SidebarMenuItem>
    </SidebarMenu>
  );
}
