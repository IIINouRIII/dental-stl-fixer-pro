import { useEffect, useState } from "react";
import * as api from "../lib/api";
import { formatBytes, formatCount, formatTime } from "../lib/format";
import type { FileSummary, HistoryItem, StatsResponse } from "../types";

function StatCard({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone: "cyan" | "emerald" | "rose" | "slate";
}) {
  const tones = {
    cyan: "text-cyan-300 ring-cyan-500/25",
    emerald: "text-emerald-300 ring-emerald-500/25",
    rose: "text-rose-300 ring-rose-500/25",
    slate: "text-slate-200 ring-slate-500/25",
  };
  return (
    <div className={`panel p-4 ring-1 ${tones[tone]}`}>
      <p className="stat-label">{label}</p>
      <p className={`mt-1 font-mono text-2xl font-semibold ${tones[tone].split(" ")[0]}`}>
        {value}
      </p>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    uploaded: "bg-slate-500/10 text-slate-300 ring-slate-500/30",
    processed: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/30",
    exported: "bg-cyan-500/10 text-cyan-300 ring-cyan-500/30",
    warning: "bg-amber-500/10 text-amber-300 ring-amber-500/30",
    failed: "bg-rose-500/10 text-rose-300 ring-rose-500/30",
  };
  return (
    <span className={`rounded-md px-1.5 py-0.5 text-[10px] font-semibold ring-1 ${map[status] ?? map.uploaded}`}>
      {status}
    </span>
  );
}

export default function HistoryView() {
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [files, setFiles] = useState<FileSummary[]>([]);
  const [logs, setLogs] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let alive = true;
    Promise.all([api.getStats(), api.getHistory(), api.getLogs()])
      .then(([s, f, l]) => {
        if (!alive) return;
        setStats(s);
        setFiles(f);
        setLogs(l);
      })
      .catch(() => undefined)
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, []);

  return (
    <div className="flex-1 overflow-y-auto">
      <div className="mx-auto max-w-5xl space-y-6 p-6">
        <div>
          <h2 className="text-lg font-bold text-slate-100">Dashboard</h2>
          <p className="text-sm text-slate-500">
            Processing history, statistics and logs — stored locally.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          <StatCard label="Processed files" value={loading ? "…" : formatCount(stats?.processed ?? 0)} tone="cyan" />
          <StatCard label="Successful repairs" value={loading ? "…" : formatCount(stats?.succeeded ?? 0)} tone="emerald" />
          <StatCard label="Failed" value={loading ? "…" : formatCount(stats?.failed ?? 0)} tone="rose" />
          <StatCard label="Storage (session)" value={loading ? "…" : formatBytes(stats?.total_bytes ?? 0)} tone="slate" />
        </div>

        <section className="panel overflow-hidden">
          <h3 className="panel-title border-b border-slate-800/70 px-4 py-3">
            Recent files
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800/70 text-[10px] uppercase tracking-wider text-slate-500">
                  <th className="px-4 py-2 font-medium">File</th>
                  <th className="px-4 py-2 font-medium">Type</th>
                  <th className="px-4 py-2 font-medium">Format</th>
                  <th className="px-4 py-2 font-medium">Triangles</th>
                  <th className="px-4 py-2 font-medium">Components</th>
                  <th className="px-4 py-2 font-medium">Status</th>
                  <th className="px-4 py-2 font-medium">When</th>
                </tr>
              </thead>
              <tbody>
                {files.length === 0 && (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-slate-600">
                      {loading ? "Loading…" : "No files processed yet."}
                    </td>
                  </tr>
                )}
                {files.map((f) => (
                  <tr key={f.id} className="border-b border-slate-800/40 text-slate-300 hover:bg-slate-800/20">
                    <td className="max-w-[220px] truncate px-4 py-2 font-mono">
                      {f.filename}
                    </td>
                    <td className="px-4 py-2 capitalize text-slate-500">{f.kind}</td>
                    <td className="px-4 py-2 uppercase text-slate-500">{f.file_format}</td>
                    <td className="px-4 py-2 font-mono">{formatCount(f.triangle_count)}</td>
                    <td className="px-4 py-2 font-mono">{f.component_count}</td>
                    <td className="px-4 py-2">
                      <StatusBadge status={f.status} />
                    </td>
                    <td className="px-4 py-2 text-slate-500">{formatTime(f.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel overflow-hidden">
          <h3 className="panel-title border-b border-slate-800/70 px-4 py-3">
            Processing logs
          </h3>
          <ul className="divide-y divide-slate-800/40">
            {logs.length === 0 && (
              <li className="px-4 py-6 text-center text-xs text-slate-600">
                No operations logged yet.
              </li>
            )}
            {logs.map((l) => (
              <li key={l.id} className="flex items-start gap-3 px-4 py-2.5">
                <span
                  className={`mt-0.5 rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ring-1 ${
                    l.result === "ok"
                      ? "bg-emerald-500/10 text-emerald-300 ring-emerald-500/30"
                      : "bg-amber-500/10 text-amber-300 ring-amber-500/30"
                  }`}
                >
                  {l.operation}
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-mono text-[11px] text-slate-300">{l.filename}</p>
                  <p className="truncate text-[10px] text-slate-500">{l.message || "—"}</p>
                </div>
                <span className="shrink-0 text-[10px] text-slate-600">{formatTime(l.timestamp)}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
