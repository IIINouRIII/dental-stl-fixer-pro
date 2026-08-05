import type { ReactNode } from "react";

import { formatBytes, formatCount, formatGap } from "../lib/format";
import type { AnalysisResponse } from "../types";

function Row({
  label,
  value,
  accent,
}: {
  label: string;
  value: ReactNode;
  accent?: boolean;
}) {
  return (
    <div className="flex items-center justify-between gap-3 py-1.5">
      <span className="stat-label">{label}</span>
      <span className={`stat-value ${accent ? "text-cyan-300" : ""}`}>{value}</span>
    </div>
  );
}

function Badge({ ok, text }: { ok: boolean; text: string }) {
  return (
    <span
      className={`rounded-md px-1.5 py-0.5 text-[10px] font-semibold ${
        ok
          ? "bg-emerald-500/10 text-emerald-300 ring-1 ring-emerald-500/30"
          : "bg-amber-500/10 text-amber-300 ring-1 ring-amber-500/30"
      }`}
    >
      {text}
    </span>
  );
}

export default function AnalysisPanel({ analysis }: { analysis: AnalysisResponse }) {
  return (
    <section className="panel p-4">
      <h2 className="panel-title mb-2">STL Analysis</h2>
      <div className="divide-y divide-slate-800/60">
        <Row label="File" value={analysis.filename} />
        <Row label="Format" value={analysis.file_format.toUpperCase()} />
        <Row label="Size" value={formatBytes(analysis.file_size)} />
        <Row label="Triangles" value={formatCount(analysis.triangle_count)} />
        <Row label="Vertices" value={formatCount(analysis.vertex_count)} />
        <Row
          label="Components"
          value={formatCount(analysis.component_count)}
          accent={analysis.component_count > 1}
        />
        <Row
          label="Mesh status"
          value={
            <Badge ok={analysis.mesh_status === "Connected"} text={analysis.mesh_status} />
          }
        />
        <Row
          label="Watertight"
          value={<Badge ok={analysis.watertight} text={analysis.watertight ? "Yes" : "No"} />}
        />
        <Row
          label="Min gap"
          value={formatGap(analysis.min_gap)}
          accent={analysis.min_gap !== null && analysis.min_gap > 0}
        />
      </div>
      {analysis.component_count > 1 && analysis.min_gap !== null && (
        <p className="mt-3 rounded-lg border border-amber-500/20 bg-amber-500/5 px-3 py-2 text-[11px] leading-relaxed text-amber-200/90">
          {analysis.component_count} disconnected shells detected — the closest
          shells are {formatGap(analysis.min_gap)} apart. Fuse them below to
          export a single CAD-ready body.
        </p>
      )}
    </section>
  );
}
