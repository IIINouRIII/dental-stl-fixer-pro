export type View = "workspace" | "history" | "settings";

interface TopBarProps {
  view: View;
  onViewChange: (v: View) => void;
}

function ToothIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      className="h-6 w-6"
      fill="currentColor"
      aria-hidden="true"
    >
      <path d="M12 2C8.2 2 6 4 6 7c0 2 .5 3.6 1 5.2.5 1.7 1 3.6 1 5.8 0 2 1 4 2 4s2-2 2-4c0-.9.2-1.4.5-1.4s.5.5.5 1.4c0 2 1 4 2 4s2-2 2-4c0-2.2.5-4.1 1-5.8.5-1.6 1-3.2 1-5.2 0-3-2.2-5-6-5z" />
    </svg>
  );
}

const TABS: { key: View; label: string }[] = [
  { key: "workspace", label: "Workspace" },
  { key: "history", label: "History" },
  { key: "settings", label: "Settings" },
];

export default function TopBar({ view, onViewChange }: TopBarProps) {
  return (
    <header className="flex h-14 shrink-0 items-center gap-4 border-b border-slate-800/80 bg-slate-950/70 px-4 backdrop-blur">
      <div className="flex items-center gap-2.5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/15 text-cyan-400 ring-1 ring-cyan-500/30">
          <ToothIcon />
        </div>
        <div className="leading-tight">
          <h1 className="text-sm font-bold tracking-tight text-slate-100">
            Dental STL Fixer<span className="text-cyan-400"> Pro</span>
          </h1>
          <p className="text-[10px] text-slate-500">
            STL repair &amp; fusion for laboratories
          </p>
        </div>
      </div>

      <nav className="ml-6 flex items-center gap-1 rounded-lg border border-slate-800/70 bg-slate-900/50 p-1">
        {TABS.map((t) => (
          <button
            key={t.key}
            onClick={() => onViewChange(t.key)}
            className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
              view === t.key
                ? "bg-cyan-500/15 text-cyan-300 ring-1 ring-cyan-500/30"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            {t.label}
          </button>
        ))}
      </nav>

      <div className="ml-auto flex items-center gap-2">
        <span className="hidden items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-1 text-[10px] font-medium text-emerald-300 sm:flex">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
          Local-first · offline capable
        </span>
        <span className="hidden items-center gap-1.5 rounded-full border border-slate-700/70 bg-slate-800/40 px-2.5 py-1 text-[10px] font-medium text-slate-400 md:flex">
          Dental Safe Mode
        </span>
      </div>
    </header>
  );
}
