import type { SettingsResponse, ValidationReport } from "../types";

interface MergePanelProps {
  componentCount: number;
  selectedCount: number;
  settings: SettingsResponse;
  onSettingsChange: (s: Partial<SettingsResponse>) => void;
  onMerge: () => void;
  onRepair: () => void;
  busy: boolean;
  report: ValidationReport | null;
  hasResult: boolean;
}

export default function MergePanel({
  componentCount,
  selectedCount,
  settings,
  onSettingsChange,
  onMerge,
  onRepair,
  busy,
  report,
  hasResult,
}: MergePanelProps) {
  return (
    <section className="panel p-4">
      <h2 className="panel-title mb-3">Smart Fusion Engine</h2>

      <div className="space-y-3">
        <div>
          <label className="stat-label block" htmlFor="max-gap">
            Maximum fusion gap (mm)
          </label>
          <input
            id="max-gap"
            type="number"
            step="0.01"
            min="0"
            className="input mt-1"
            value={settings.max_gap}
            onChange={(e) =>
              onSettingsChange({ max_gap: parseFloat(e.target.value) || 0 })
            }
          />
        </div>

        <div>
          <label className="stat-label block" htmlFor="repair-level">
            Repair level
          </label>
          <select
            id="repair-level"
            className="input mt-1"
            value={settings.repair_level}
            onChange={(e) => onSettingsChange({ repair_level: e.target.value })}
          >
            <option value="Low">Low — normals &amp; duplicates only</option>
            <option value="Medium">Medium — + small-hole fill</option>
            <option value="High">High — + larger hole fill</option>
          </select>
        </div>

        <div>
          <label className="stat-label block" htmlFor="voxel-res">
            Voxel resolution (mm)
          </label>
          <input
            id="voxel-res"
            type="number"
            step="0.001"
            min="0.001"
            className="input mt-1"
            value={settings.voxel_resolution}
            onChange={(e) =>
              onSettingsChange({
                voxel_resolution: parseFloat(e.target.value) || 0.001,
              })
            }
          />
        </div>
      </div>

      <div className="mt-4 flex flex-col gap-2">
        <button
          className="btn-primary"
          disabled={busy || selectedCount === 0}
          onClick={onMerge}
        >
          {busy ? "Processing…" : "Fuse & Repair"}
        </button>
        <button
          className="btn-ghost"
          disabled={busy}
          onClick={onRepair}
          title="Repair the whole mesh without fusing components"
        >
          Repair STL (no fusion)
        </button>
      </div>

      <p className="mt-3 text-[11px] leading-relaxed text-slate-500">
        {selectedCount === 0
          ? "Select at least one component above."
          : componentCount > 1 && selectedCount < componentCount
            ? `${selectedCount} of ${componentCount} shells selected for union.`
            : "All shells selected — Boolean union (Mesh Union method)."}
      </p>

      {report && (
        <div
          className={`mt-4 rounded-lg border p-3 text-[11px] leading-relaxed ${
            report.fused
              ? "border-emerald-500/25 bg-emerald-500/5 text-emerald-200/90"
              : "border-amber-500/25 bg-amber-500/5 text-amber-200/90"
          }`}
        >
          <p className="font-semibold">{report.message}</p>
          <ul className="mt-1.5 space-y-0.5 text-[10px] opacity-90">
            <li>
              Shells after fusion: {report.component_count} · Watertight:{" "}
              {report.watertight ? "yes" : "no"}
            </li>
            <li>
              {report.triangle_count.toLocaleString()} triangles ·{" "}
              {report.vertex_count.toLocaleString()} vertices
            </li>
          </ul>
          {report.warnings.length > 0 && (
            <ul className="mt-2 space-y-1 text-amber-300/90">
              {report.warnings.map((w, i) => (
                <li key={i}>⚠ {w}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      {hasResult && report && (
        <p className="mt-3 text-[10px] text-slate-500">
          Viewer now shows the processed result. Export it below.
        </p>
      )}
    </section>
  );
}
