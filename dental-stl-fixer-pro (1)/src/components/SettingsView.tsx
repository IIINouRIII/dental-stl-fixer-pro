import type { SettingsResponse } from "../types";

interface SettingsViewProps {
  settings: SettingsResponse;
  onChange: (patch: Partial<SettingsResponse>) => void;
  onSave: () => void;
  saving: boolean;
  saved: boolean;
}

export default function SettingsView({
  settings,
  onChange,
  onSave,
  saving,
  saved,
}: SettingsViewProps) {
  return (
    <div className="flex-1 overflow-y-auto">
      <div className="mx-auto max-w-2xl space-y-6 p-6">
        <div>
          <h2 className="text-lg font-bold text-slate-100">Settings</h2>
          <p className="text-sm text-slate-500">
            Fusion and repair defaults for the processing engine.
          </p>
        </div>

        <section className="panel space-y-4 p-5">
          <div>
            <label className="stat-label block" htmlFor="set-gap">
              Maximum fusion gap (mm)
            </label>
            <input
              id="set-gap"
              type="number"
              step="0.01"
              min="0"
              className="input mt-1"
              value={settings.max_gap}
              onChange={(e) =>
                onChange({ max_gap: parseFloat(e.target.value) || 0 })
              }
            />
            <p className="mt-1 text-[11px] text-slate-500">
              Shells closer than this distance are candidates for fusion.
            </p>
          </div>

          <div>
            <label className="stat-label block" htmlFor="set-repair">
              Repair level
            </label>
            <select
              id="set-repair"
              className="input mt-1"
              value={settings.repair_level}
              onChange={(e) => onChange({ repair_level: e.target.value })}
            >
              <option value="Low">Low — normals &amp; duplicates only</option>
              <option value="Medium">Medium — + small-hole fill</option>
              <option value="High">High — + larger hole fill</option>
            </select>
            <p className="mt-1 text-[11px] text-slate-500">
              Topology repair only — anatomy, margins and occlusal surfaces are
              never smoothed or reshaped.
            </p>
          </div>

          <div>
            <label className="stat-label block" htmlFor="set-voxel">
              Voxel resolution (mm)
            </label>
            <input
              id="set-voxel"
              type="number"
              step="0.001"
              min="0.001"
              className="input mt-1"
              value={settings.voxel_resolution}
              onChange={(e) =>
                onChange({ voxel_resolution: parseFloat(e.target.value) || 0.001 })
              }
            />
          </div>

          <div className="flex items-center gap-3 pt-2">
            <button className="btn-primary" disabled={saving} onClick={onSave}>
              {saving ? "Saving…" : "Save settings"}
            </button>
            {saved && (
              <span className="text-xs font-medium text-emerald-300">
                ✓ Saved locally
              </span>
            )}
          </div>
        </section>

        <section className="panel p-5">
          <h3 className="panel-title mb-2">Privacy &amp; data</h3>
          <ul className="space-y-1.5 text-xs leading-relaxed text-slate-400">
            <li>• Local-first: files are processed in this workspace only.</li>
            <li>• Nothing is uploaded to external cloud services.</li>
            <li>• STL data is cleared after the session ends.</li>
            <li>• History and settings live in a local SQLite database.</li>
          </ul>
        </section>
      </div>
    </div>
  );
}
