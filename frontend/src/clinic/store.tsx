"use client";
import {
  createContext,
  useSyncExternalStore,
  useContext,
  useEffect,
  useReducer,
  useState,
} from "react";
import { usePathname, useRouter } from "next/navigation";
import { toast } from "sonner";
import { seed, now, type Data } from "./model";
export const currentUser = {
  name: "Admin Klinik",
  email: "admin@klinik.demo",
  avatar: "/admin.svg",
};
const key = "clinic-demo-v1";
type Store = {
  data: Data;
  save: (patch: Partial<Data>, action: string, target?: string) => void;
  login: () => void;
  logout: () => void;
  reset: () => void;
};
const Context = createContext<Store | null>(null);
export function useClinic() {
  const context = useContext(Context);
  if (!context) throw Error("ClinicProvider belum dimuat");
  return context;
}
export function ClinicProvider({ children }: { children: React.ReactNode }) {
  const mounted = useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
  return mounted ? (
    <Session>{children}</Session>
  ) : (
    <div
      role="status"
      className="h-screen animate-pulse bg-muted"
      aria-label="Memuat klinik"
    />
  );
}
const subscribe = () => () => {};
function Session({ children }: { children: React.ReactNode }) {
  const router = useRouter(),
    path = usePathname();
  const [data, dispatch] = useReducer(
    (_: Data, value: Data) => value,
    undefined,
    () => {
      try {
        const raw = sessionStorage.getItem(key);
        if (raw) return JSON.parse(raw) as Data;
      } catch {
        return seed();
      }
      return seed();
    },
  );
  const [signed, setSigned] = useState(
    () => sessionStorage.getItem("logged-out") !== "1",
  );
  useEffect(() => {
    if (!signed && path !== "/login") router.replace("/login");
  }, [path, signed, router]);
  if (!signed && path !== "/login") return null;
  function update(value: Data) {
    try {
      sessionStorage.setItem(key, JSON.stringify(value));
    } catch {
      toast.error("Penyimpanan penuh. Perubahan hanya berlaku sampai refresh.");
    }
    dispatch(value);
  }
  const save: Store["save"] = (patch, action, target = "") => {
    const entry = {
      id: data.activity.length,
      action,
      target,
      time: now().replace("T", " ") + " WIB",
    };
    update({ ...data, ...patch, activity: [entry, ...data.activity] });
    toast.success(action + " " + target);
  };
  return (
    <Context.Provider
      value={{
        data,
        save,
        reset: () => {
          update(seed());
          toast.success("Data demo dipulihkan");
        },
        login: () => {
          sessionStorage.removeItem("logged-out");
          setSigned(true);
          router.replace("/dashboard");
        },
        logout: () => {
          sessionStorage.setItem("logged-out", "1");
          setSigned(false);
          router.replace("/login");
        },
      }}
    >
      {children}
    </Context.Provider>
  );
}
