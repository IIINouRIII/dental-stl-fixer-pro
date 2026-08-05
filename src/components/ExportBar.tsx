import { useState } from "react";

interface ExportBarProps {
  disabled: boolean;
  filename: string;
  onExport: (format: "binary" | "ascii") => void;
  busy: boolean;
}

export default function ExportBar({ disabled, filename, onExport, busy }: ExportBarProps) {
  const [format, setFormat] = useState<"binary" | "ascii">("binary");

  return (
    <section className="panel p-4">
      <h2 className="panel-title mb-3">Export</h2>
      <div className="flex items-center gap-2">
        <div className="flex rounded-lg border border-slate-700/80 bg-slate-950/50 p-0.5">
          {(["binary", "ascii"] as const).map((f) => (
            <button
              key={f}
              onClick={() => setFormat(f)}
              className={`rounded-md px-2.5 py-1 text-[11px] font-medium capitalize transition-colors ${
                format === f
                  ? "bg-cyan-500/15 text-cyan-300 ring-1 ring-cyan-500/30"
                  : "text-slate-500 hover:text-slate-300"
              }`}
            >
              {f}
            </button>
          ))}
        </div>
        <button
          className="btn-primary flex-1"
          disabled={disabled || busy}
          onClick={() => onExport(format)}
        >
          {busy ? "Exporting…" : "Download STL"}
        </button>
      </div>
      <p className="mt-2 truncate font-mono text-[10px] text-slate-500">
        {disabled ? "No processed file yet" : filename}
      </p>
    </section>
  );
}
