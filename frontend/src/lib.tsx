import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { QueryClient, useQuery } from "@tanstack/react-query";
import * as Dialog from "@radix-ui/react-dialog";
import { X } from "lucide-react";
export type Row = Record<string, any>;
export type Field = {
  name: string;
  type: string;
  required?: boolean;
  ref?: string;
  choices?: string[];
  default?: any;
};
export type Meta = {
  company: Row;
  profile: Row;
  admin: boolean;
  platform_admin?: boolean;
  role: string;
  models: Record<string, Field[]>;
  states: string[];
  reportNames: string[];
  readonly: string[];
  rights: Record<string, string[]>;
  reports: Record<string, string[]>;
};
export const client = new QueryClient({
  defaultOptions: {
    queries: { retry: false, staleTime: 30000, refetchOnWindowFocus: false },
  },
});
let csrf = "",
  hasSession = false;
export const init = async () => {
  const info = await (await fetch("/api/session/")).json();
  csrf = info.csrf;
  hasSession = info.session;
};
function flatten(obj: any): string {
  if (typeof obj !== "object" || !obj) return String(obj);
  return Object.entries(obj)
    .map(
      ([k, v]) =>
        (Array.isArray(obj) ||
        ["error", "detail", "non_field_errors"].includes(k)
          ? ""
          : k + ": ") + flatten(v),
    )
    .join(" · ");
}
let refreshing: Promise<any> | null = null;
export async function api(
  path: string,
  data?: any,
  method?: string,
  retry = true,
): Promise<any> {
  const file = data instanceof FormData;
  if (!csrf) await init();
  if (path === "meta/" && !data && !hasSession) throw Error("Sign in");
  const res = await fetch("/api/" + path, {
    method: method || (data ? "POST" : "GET"),
    headers: {
      "X-CSRFToken": csrf,
      ...(!file && data ? { "Content-Type": "application/json" } : {}),
    },
    body: file ? data : JSON.stringify(data),
  });
  if (res.status === 401 && path !== "session/" && retry) {
    try {
      refreshing ??= api("session/", { action: "refresh" });
      await refreshing;
      return api(path, data, method, false);
    } catch {
      if (client.getQueryData(["meta/"])) location.reload();
      throw Error("Session expired");
    } finally {
      refreshing = null;
    }
  }
  if (!res.ok)
    throw Error(flatten(await res.json().catch(() => res.statusText)));
  if (path === "session/" && data?.action === "login") hasSession = true;
  return res.headers.get("content-type")?.includes("json")
    ? res.json()
    : res.blob();
}
export async function download(path: string, fmt: string) {
  try {
    const blob = await api(
      path + (path.includes("?") ? "&" : "?") + "file=" + fmt,
    );
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    if (fmt === "pdf") a.target = "_blank";
    else a.download = "Platter.xlsx";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 60000);
  } catch (e) {
    notify(String(e), true);
  }
}
export const records = (key: string, params: Row = {}) =>
  "records/" +
  key +
  "/?" +
  new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== "" && v != null),
  );
export function useData(path: string, enabled = true) {
  return useQuery({ queryKey: [path], queryFn: () => api(path), enabled });
}
export function useRows(k: string, params: Row = {}) {
  const { meta } = useApp();
  const path = records(k, { ...params, limit: 500 });
  return (
    useQuery({
      queryKey: ["lookup", path],
      enabled: !!meta.models[k],
      queryFn: async () => {
        const rows: Row[] = [];
        const first = await api(path);
        rows.push(...first.results);
        while (rows.length < first.count) {
          const next = await api(path + "&offset=" + rows.length);
          if (!next.results.length) break;
          rows.push(...next.results);
        }
        return rows;
      },
    }).data || []
  );
}
export function notify(message: string, error = false) {
  window.dispatchEvent(
    new CustomEvent("notice", { detail: { message, error } }),
  );
}
export function Toast() {
  const [n, set] = useState<Row>();
  useEffect(() => {
    let t: number;
    function show(e: Event) {
      clearTimeout(t);
      set((e as CustomEvent).detail);
      t = window.setTimeout(() => set(undefined), 4500);
    }
    window.addEventListener("notice", show);
    return () => window.removeEventListener("notice", show);
  }, []);
  return n ? (
    <div role="status" className={"toast " + (n.error ? "bad" : "")}>
      {n.message}
    </div>
  ) : null;
}
export async function run(fn: () => Promise<any>, msg = "Saved") {
  try {
    const value = await fn();
    await client.invalidateQueries();
    notify(msg);
    return value;
  } catch (e) {
    notify((e as Error).message, true);
  }
}
export const action = (op: string, d: Row) => api("actions/" + op + "/", d);
export const inr = (v: any) =>
  "₹" + Number(v).toLocaleString("en-IN", { maximumFractionDigits: 2 });
export const date = (
  d: string,
  opts: Intl.DateTimeFormatOptions = {
    day: "numeric",
    month: "short",
    year: "numeric",
  },
) => new Date(d.slice(0, 10) + "T12:00:00").toLocaleDateString("en-GB", opts);
export const display = (r: Row, lang = "en") =>
  String(
    (lang === "gu" ? r.gujarati : lang === "hi" ? r.hindi : "") ||
      r.name ||
      r.handle ||
      r.number ||
      r.title ||
      "#" + r.id,
  );
export const AppContext = createContext<{
  meta: Meta;
  lang: string;
  t: (v: string) => string;
  can: (k: string, v?: string) => boolean;
  open: (k: string, row?: Row, initial?: Row) => void;
  book: (d?: Row) => void;
  order: (id: number) => void;
}>(null!);
export const useApp = () => useContext(AppContext);
export function Modal({
  title,
  close,
  children,
  wide = false,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
  wide?: boolean;
}) {
  return (
    <Dialog.Root open onOpenChange={(v) => !v && close()}>
      <Dialog.Portal>
        <Dialog.Overlay className="shade" />
        <Dialog.Content
          aria-describedby={undefined}
          className={"modal " + (wide ? "wide" : "")}
          onInteractOutside={(e) => e.preventDefault()}
        >
          <div className="section-head">
            <Dialog.Title>{title}</Dialog.Title>
            <button className="icon" aria-label="Close" onClick={close}>
              <X />
            </button>
          </div>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function State({ query }: { query: any }) {
  return query.isError ? (
    <div className="empty error">
      {query.error.message}{" "}
      <button onClick={() => query.refetch()}>Retry</button>
    </div>
  ) : (
    <div className="skeleton animate-pulse" />
  );
}
