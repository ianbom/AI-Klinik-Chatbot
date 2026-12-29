"use client";
import {
  createContext,
  useContext,
  useEffect,
  useState,
  useCallback,
  useReducer,
  useRef,
} from "react";
import { usePathname, useRouter } from "next/navigation";
import { toast } from "sonner";
import type { SortingState } from "@tanstack/react-table";
import type { Activity, Settings, Page, Doctor } from "./model";
type Session = { email: string; csrf: string };
type Shared = { settings: Settings; doctors: Doctor[]; activity: Activity[] };
type Store = {
  data: Shared;
  user: Session;
  revision: number;
  refresh: () => void;
  logout: () => Promise<void>;
};
const Context = createContext<Store | null>(null);
export function useClinic() {
  const store = useContext(Context);
  if (!store) throw Error("Sesi belum dimuat");
  return store;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}
const message = (e: unknown) =>
  e instanceof ApiError ? e.message : "Server tidak dapat dihubungi.";
async function send(
  path: string,
  options: RequestInit = {},
): Promise<Response> {
  const res = await fetch("/api/" + path, { cache: "no-store", ...options });
  if (!res.ok) {
    if (res.status === 401 && location.pathname !== "/login")
      location.replace("/login");
    const body = await res.json().catch(() => null);
    throw new ApiError(
      res.status,
      body?.message ?? "Layanan klinik tidak tersedia.",
    );
  }
  return res;
}
export async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const res = await send(path, options);
  return res.status === 204 ? (undefined as T) : res.json();
}
export function useMutation() {
  const { user, refresh } = useClinic();
  const [busy, setBusy] = useState(false);
  const lock = useRef(false);
  async function save<T = unknown>(
    path: string,
    method: string,
    body: unknown,
    success: string,
    onError?: (e: unknown) => void,
  ) {
    if (lock.current) return;
    setBusy(true);
    lock.current = true;
    try {
      const value = await request<T>(path, {
        method,
        body: JSON.stringify(body),
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": user.csrf,
        },
      });
      if (success) {
        toast.success(success);
        refresh();
      }
      return value;
    } catch (e) {
      toast.error(message(e));
      onError?.(e);
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  return { save, busy };
}
export function Loading({
  error,
  retry,
}: {
  error?: string;
  retry?: () => void;
}) {
  return error ? (
    <div role="alert" className="space-y-2 p-6 text-sm">
      {error}{" "}
      <button type="button" className="underline" onClick={retry}>
        Coba lagi
      </button>
    </div>
  ) : (
    <div
      role="status"
      aria-label="Memuat"
      className="m-4 h-24 animate-pulse rounded-xl bg-muted"
    />
  );
}
export function useResource<T>(path: string, search = "", interval = 0) {
  const { revision } = useClinic();
  const [result, set] = useState<{ key: string; data?: T; error?: string }>();
  const [count, retry] = useReducer((x) => x + 1, 0);
  const key = path + "|" + search;
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    request<T>(path, {
      signal: controller.signal,
      headers: search ? { "X-Search": encodeURIComponent(search) } : {},
    })
      .then((data) => {
        if (!controller.signal.aborted) set({ key, data });
      })
      .catch((e) => {
        if (!controller.signal.aborted) set({ key, error: message(e) });
      });
    const timer = interval
      ? window.setTimeout(() => {
          if (!document.hidden) retry();
          else
            document.addEventListener("visibilitychange", retry, {
              once: true,
            });
        }, interval)
      : undefined;
    return () => {
      controller.abort();
      window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", retry);
    };
  }, [path, search, revision, key, count, interval]);
  const current = result?.key === key ? result : undefined;
  return {
    value: current?.data,
    loading: !current && !!path,
    error: current?.error,
    retry,
  };
}
export function useList<T>(
  endpoint: string,
  filter: Record<string, string>,
  search = "",
) {
  const [pagination, onPaginationChange] = useState({
    pageIndex: 0,
    pageSize: 8,
  });
  const [sorting, onSortingChange] = useState<SortingState>([]);
  const params = new URLSearchParams();
  for (const [k, v] of Object.entries(filter)) if (v) params.set(k, v);
  if (sorting[0]) {
    params.set("sort", sorting[0].id);
    params.set("desc", String(sorting[0].desc));
  }
  const signature = params.toString() + "|" + search;
  const [last, setLast] = useState(signature);
  if (last !== signature) {
    setLast(signature);
    onPaginationChange({ ...pagination, pageIndex: 0 });
  }
  const query = params.toString();
  params.set("page", String(pagination.pageIndex + 1));
  params.set("limit", String(pagination.pageSize));
  const result = useResource<Page<T>>(endpoint + "?" + params, search);
  return {
    ...result,
    query,
    remote: {
      pagination,
      onPaginationChange,
      sorting,
      onSortingChange,
      total: result.value?.total ?? 0,
      loading: result.loading,
    },
  };
}
async function catalog() {
  const first = await request<Page<Doctor>>("doctors?limit=100");
  for (let i = 2; first.items.length < first.total; i++) {
    const page = await request<Page<Doctor>>("doctors?limit=100&page=" + i);
    if (!page.items.length) break;
    first.items.push(...page.items);
  }
  return first.items;
}
export function ClinicProvider({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  return path === "/login" ? children : <Private>{children}</Private>;
}
function Private({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [state, set] = useState<{ user: Session; data: Shared }>();
  const [error, fail] = useState("");
  const [revision, refresh] = useReducer((x) => x + 1, 0);
  const retry = useCallback(() => {
    fail("");
    refresh();
  }, []);
  useEffect(() => {
    let active = true;
    async function load() {
      const user = await request<Session>("session");
      const [settings, doctors, activity] = await Promise.all([
        request<Settings>("settings"),
        catalog(),
        request<Activity[]>("activities"),
      ]);
      if (active) set({ user, data: { settings, doctors, activity } });
    }
    load().catch((e) => {
      if (active) fail(message(e));
    });
    return () => {
      active = false;
    };
  }, [revision]);
  if (!state || error) return <Loading error={error} retry={retry} />;
  const csrf = state.user.csrf;
  async function logout() {
    try {
      await request("session", {
        method: "DELETE",
        headers: { "X-CSRF-Token": csrf },
      });
      router.replace("/login");
    } catch (e) {
      toast.error(message(e));
    }
  }
  return (
    <Context.Provider value={{ ...state, logout, revision, refresh }}>
      {children}
    </Context.Provider>
  );
}

export async function exportBookings(query: string) {
  try {
    const res = await send("bookings/export" + query);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await res.blob());
    a.download = "booking.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  } catch (e) {
    toast.error(message(e));
  }
}
