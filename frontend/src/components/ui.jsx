import { useEffect, useState } from "react";

export function PageHeader({ title, subtitle, children }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-semibold">{title}</h1>
        {subtitle && <p className="mt-1 max-w-2xl text-sm text-ink-soft">{subtitle}</p>}
      </div>
      <div className="flex flex-wrap gap-2">{children}</div>
    </div>
  );
}

export function Panel({ title, action, children, className = "" }) {
  return (
    <section className={`rounded-lg border border-line bg-white ${className}`}>
      {(title || action) && (
        <div className="flex items-center justify-between border-b border-line px-5 py-3">
          <h2 className="font-medium">{title}</h2>
          {action}
        </div>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}

const btn = {
  primary: "bg-accent text-white hover:bg-accent-dark disabled:opacity-50",
  secondary: "border border-line bg-white text-ink hover:bg-canvas disabled:opacity-50",
  danger: "bg-danger text-white hover:opacity-90 disabled:opacity-50",
  ghost: "text-accent hover:bg-accent-soft disabled:opacity-50",
};
export function Button({ variant = "primary", className = "", ...props }) {
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-md px-3.5 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed ${btn[variant]} ${className}`}
      {...props}
    />
  );
}

export const inputCls =
  "w-full rounded-md border border-line bg-white px-3 py-2 text-sm placeholder:text-ink-mute focus:border-accent";

export function Field({ label, hint, children }) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-ink-mute">{hint}</span>}
    </label>
  );
}

export function Spinner({ label = "Loading" }) {
  return (
    <div role="status" className="flex items-center gap-2 py-8 text-sm text-ink-mute">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-line border-t-accent" />
      {label}…
    </div>
  );
}

export function ErrorNote({ children }) {
  if (!children) return null;
  return (
    <div role="alert" className="rounded-md border border-danger/30 bg-danger-soft px-3 py-2 text-sm text-danger">
      {children}
    </div>
  );
}

export function Notice({ tone = "info", children }) {
  const tones = { info: "bg-accent-soft text-accent-dark border-accent/20", warn: "bg-amber-soft text-amber border-amber/30" };
  return <div className={`rounded-md border px-3 py-2 text-sm ${tones[tone]}`}>{children}</div>;
}

export function Empty({ title, children }) {
  return (
    <div className="rounded-lg border border-dashed border-line bg-white px-6 py-12 text-center">
      <p className="font-medium">{title}</p>
      <div className="mt-2 text-sm text-ink-soft">{children}</div>
    </div>
  );
}

export function Chip({ children, tone = "plain", title }) {
  const tones = { plain: "bg-canvas text-ink-soft", good: "bg-accent-soft text-accent-dark", warn: "bg-amber-soft text-amber", bad: "bg-danger-soft text-danger" };
  return <span title={title} className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${tones[tone]}`}>{children}</span>;
}

export const STAGES = ["Received", "Under Review", "Interview", "Selected", "Rejected", "On Hold"];
const stageTone = { Received: "plain", "Under Review": "plain", Interview: "good", Selected: "good", Rejected: "bad", "On Hold": "warn" };
export const StageChip = ({ stage }) => <Chip tone={stageTone[stage]}>{stage}</Chip>;

/** Loads data on mount. Returns { data, loading, error, reload, setData }. */
export function useLoad(fetcher, deps = []) {
  const [state, setState] = useState({ data: null, loading: true, error: null });
  const load = () => {
    setState((s) => ({ ...s, loading: true, error: null }));
    fetcher().then((data) => setState({ data, loading: false, error: null })).catch((e) => setState({ data: null, loading: false, error: e }));
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(load, deps);
  return { ...state, reload: load, setData: (data) => setState((s) => ({ ...s, data })) };
}
