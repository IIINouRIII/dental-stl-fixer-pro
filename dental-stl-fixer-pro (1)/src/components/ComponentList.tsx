import { colorForIndex } from "../lib/colors";
import { formatCount, formatVolume } from "../lib/format";
import type { AnalysisResponse, ComponentInfo } from "../types";

interface ComponentListProps {
  analysis: AnalysisResponse;
  selectedMerge: Set<number>;
  visibility: Record<number, boolean>;
  selectedIndex: number | null;
  onToggleMerge: (index: number) => void;
  onToggleVisibility: (index: number) => void;
  onSelect: (index: number) => void;
}

function EyeIcon({ open }: { open: boolean }) {
  return open ? (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="h-3.5 w-3.5" aria-hidden="true">
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7z" />
      <circle cx="12" cy="12" r="3" />
    </svg>
  ) : (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="h-3.5 w-3.5" aria-hidden="true">
      <path d="M17.9 17.9A10.5 10.5 0 0 1 12 19c-6.5 0-10-7-10-7a18.6 18.6 0 0 1 5.1-5.9M9.9 4.2A9.6 9.6 0 0 1 12 4c6.5 0 10 7 10 7a18.6 18.6 0 0 1-2.2 3.2M14.1 14.1a3 3 0 1 1-4.2-4.2" />
      <path d="M3 3l18 18" />
    </svg>
  );
}

export default function ComponentList({
  analysis,
  selectedMerge,
  visibility,
  selectedIndex,
  onToggleMerge,
  onToggleVisibility,
  onSelect,
}: ComponentListProps) {
  const allSelected =
    analysis.components.length > 0 &&
    analysis.components.every((c) => selectedMerge.has(c.index));

  return (
    <section className="panel p-4">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="panel-title">Components</h2>
        <button
          onClick={() =>
            analysis.components.forEach((c) => onToggleMerge(c.index))
          }
          className="text-[10px] font-medium text-cyan-400 hover:text-cyan-300"
          disabled={allSelected}
        >
          {allSelected ? "all selected" : "select all"}
        </button>
      </div>

      <div className="space-y-1.5">
        {analysis.components.map((c: ComponentInfo) => {
          const color = colorForIndex(c.index);
          const visible = visibility[c.index] !== false;
          const selected = selectedIndex === c.index;
          const inMerge = selectedMerge.has(c.index);
          return (
            <div
              key={c.index}
              onClick={() => onSelect(c.index)}
              className={`group cursor-pointer rounded-lg border px-3 py-2 transition-all ${
                selected
                  ? "border-cyan-500/50 bg-cyan-500/10"
                  : "border-slate-800/70 bg-slate-950/40 hover:border-slate-700"
              } ${visible ? "" : "opacity-45"}`}
            >
              <div className="flex items-center gap-2">
                <span
                  className="h-2.5 w-2.5 shrink-0 rounded-full ring-2 ring-white/5"
                  style={{ background: color }}
                />
                <span className="text-xs font-semibold text-slate-200">
                  {c.label}
                </span>
                <span className="ml-auto flex items-center gap-1">
                  <button
                    aria-label={visible ? "Hide component" : "Show component"}
                    onClick={(e) => {
                      e.stopPropagation();
                      onToggleVisibility(c.index);
                    }}
                    className={`rounded p-1 transition-colors ${
                      visible
                        ? "text-slate-500 hover:text-cyan-300"
                        : "text-slate-600 hover:text-cyan-300"
                    }`}
                  >
                    <EyeIcon open={visible} />
                  </button>
                  <button
                    aria-label={`${inMerge ? "Remove from" : "Add to"} merge selection`}
                    onClick={(e) => {
                      e.stopPropagation();
                      onToggleMerge(c.index);
                    }}
                    className={`flex h-5 w-5 items-center justify-center rounded border transition-colors ${
                      inMerge
                        ? "border-cyan-400 bg-cyan-400 text-slate-950"
                        : "border-slate-600 hover:border-cyan-400/70"
                    }`}
                  >
                    {inMerge && (
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" className="h-3 w-3">
                        <path d="M4 12.5l5 5L20 6.5" />
                      </svg>
                    )}
                  </button>
                </span>
              </div>
              <div className="mt-1.5 flex items-center gap-3 pl-5 text-[10px] text-slate-500">
                <span>{formatCount(c.triangle_count)} tris</span>
                <span>{formatVolume(c.volume)}</span>
                <span className="ml-auto font-mono">
                  [{c.centroid[0].toFixed(1)}, {c.centroid[1].toFixed(1)}, {c.centroid[2].toFixed(1)}]
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
