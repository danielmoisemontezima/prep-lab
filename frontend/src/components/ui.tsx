import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import type { BadgeInfo, Difficulty } from "../types";

/* ------------------------------------------------------------ formatting */
export function timeAgo(iso: string | null | undefined): string {
  if (!iso) return "never";
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)} min ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)} h ago`;
  if (diff < 86400 * 7) return `${Math.floor(diff / 86400)} d ago`;
  return new Date(iso).toLocaleDateString();
}

export const formatDate = (iso: string | null | undefined) => (iso ? new Date(iso).toLocaleString() : "-");
export const initials = (name: string) =>
  name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0]!.toUpperCase())
    .join("");

const STATUS_LABELS: Record<string, string> = {
  accepted: "Accepted",
  passed: "Passed",
  ok: "Success",
  compiled: "Compiled",
  partial: "Partial",
  wrong_answer: "Wrong answer",
  compile_error: "Compile error",
  runtime_error: "Runtime error",
  timeout: "Time limit",
  memory_limit: "Memory limit",
  output_limit: "Output limit",
  policy_violation: "Blocked call",
  no_tests: "No tests",
  internal_error: "Internal error",
};
export const statusLabel = (s: string) => STATUS_LABELS[s] ?? s.replace(/_/g, " ");

/* ------------------------------------------------------------ primitives */
export const Spinner = ({ large }: { large?: boolean }) => <span className={`spinner${large ? " lg" : ""}`} role="status" aria-label="Loading" />;

export const PageLoader = () => (
  <div className="center-load">
    <Spinner large />
  </div>
);

export const DifficultyPill = ({ d }: { d: Difficulty }) => <span className={`pill ${d}`}>{d}</span>;

export function StatusBadge({ status }: { status: string }) {
  return <span className={`status ${status}`}>{statusLabel(status)}</span>;
}

export function ProgressBar({ value, success, large, label }: { value: number; success?: boolean; large?: boolean; label?: string }) {
  const v = Math.max(0, Math.min(100, value));
  return (
    <div className={`progress${success ? " success" : ""}${large ? " lg" : ""}`} role="progressbar" aria-valuenow={Math.round(v)} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
      <span style={{ width: `${v}%` }} />
    </div>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="empty">
      <h3>{title}</h3>
      {children}
    </div>
  );
}

export function ErrorBox({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <div className="alert error" role="alert">
      {error instanceof Error ? error.message : String(error)}
    </div>
  );
}

const TIER_CLASS: Record<string, string> = { gold: "medium", silver: "info", bronze: "neutral" };

export function BadgeTile({ b }: { b: BadgeInfo }) {
  const earned = !!b.awarded_at;
  return (
    <div className={`badge-tile ${b.tier}${earned ? "" : " locked"}`} title={`${b.name}: ${b.description}${earned ? "" : " (locked)"}`}>
      <span className="name">{b.name}</span>
      <span className="desc">{b.description}</span>
      <span className={`pill ${earned ? TIER_CLASS[b.tier] ?? "neutral" : "neutral"}`}>{earned ? b.tier : "locked"}</span>
    </div>
  );
}

/* ------------------------------------------------------------ modal */
export function Modal({ title, onClose, children, footer, wide }: { title: string; onClose: () => void; children: ReactNode; footer?: ReactNode; wide?: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const prev = document.activeElement as HTMLElement | null;
    ref.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      prev?.focus?.();
    };
  }, [onClose]);
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className={`modal${wide ? " wide" : ""}`} role="dialog" aria-modal="true" aria-label={title} tabIndex={-1} ref={ref}>
        <div className="modal-head">
          <h2>{title}</h2>
          {!footer && (
            <button className="btn sm" onClick={onClose}>
              Close
            </button>
          )}
        </div>
        <div className="modal-body">{children}</div>
        {footer && <div className="modal-foot">{footer}</div>}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------ toasts */
type ToastKind = "info" | "success" | "error" | "xp";
interface Toast {
  id: number;
  kind: ToastKind;
  text: ReactNode;
}
const ToastCtx = createContext<(text: ReactNode, kind?: ToastKind) => void>(() => undefined);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const push = useCallback((text: ReactNode, kind: ToastKind = "info") => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t, { id, kind, text }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), kind === "error" ? 6000 : 4000);
  }, []);
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toasts" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={`toast ${t.kind}`}>
            {t.text}
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}
export const useToast = () => useContext(ToastCtx);

/* ------------------------------------------------------------ hooks */
export function useAsync<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let alive = true;
    setLoading(true);
    setError(null);
    fn()
      .then((d) => alive && setData(d))
      .catch((e) => alive && setError(e))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);
  return { data, error, loading, reload: () => setTick((t) => t + 1), setData };
}

export function useSort<T>(rows: T[], initial: keyof T, desc = true) {
  const [key, setKey] = useState<keyof T>(initial);
  const [isDesc, setDesc] = useState(desc);
  const sorted = [...rows].sort((a, b) => {
    const x = a[key] as unknown as number | string;
    const y = b[key] as unknown as number | string;
    const cmp = typeof x === "number" && typeof y === "number" ? x - y : String(x ?? "").localeCompare(String(y ?? ""));
    return isDesc ? -cmp : cmp;
  });
  const header = (k: keyof T, label: string, className = "") => (
    <th
      className={`sortable ${className}`}
      onClick={() => {
        if (k === key) setDesc(!isDesc);
        else {
          setKey(k);
          setDesc(true);
        }
      }}
      aria-sort={k === key ? (isDesc ? "descending" : "ascending") : "none"}
    >
      {label} {k === key ? (isDesc ? "▾" : "▴") : ""}
    </th>
  );
  return { sorted, header };
}

export function downloadJson(filename: string, data: unknown) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
