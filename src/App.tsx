import { useCallback, useEffect, useRef, useState } from "react";
import AnalysisPanel from "./components/AnalysisPanel";
import ComponentList from "./components/ComponentList";
import ExportBar from "./components/ExportBar";
import HistoryView from "./components/HistoryView";
import MergePanel from "./components/MergePanel";
import SettingsView from "./components/SettingsView";
import TopBar, { type View } from "./components/TopBar";
import UploadDropzone from "./components/UploadDropzone";
import Viewer3D, { type ViewerApi } from "./components/Viewer3D";
import * as api from "./lib/api";
import type {
  AnalysisResponse,
  SettingsResponse,
  ValidationReport,
} from "./types";

const DEFAULT_SETTINGS: SettingsResponse = {
  max_gap: 0.1,
  repair_level: "Medium",
  voxel_resolution: 0.02,
};

export default function App() {
  const [view, setView] = useState<View>("workspace");
  const [file, setFile] = useState<File | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedMerge, setSelectedMerge] = useState<Set<number>>(new Set());
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null);
  const [visibility, setVisibility] = useState<Record<number, boolean>>({});
  const [settings, setSettings] = useState<SettingsResponse>(DEFAULT_SETTINGS);
  const [report, setReport] = useState<ValidationReport | null>(null);
  const [wireframe, setWireframe] = useState(false);
  const [transparency, setTransparency] = useState(false);
  const [savedFlash, setSavedFlash] = useState(false);
  const viewerRef = useRef<ViewerApi>(null);

  useEffect(() => {
    api
      .getSettings()
      .then(setSettings)
      .catch(() => undefined);
  }, []);

  const resultStlUrl = report
    ? api.exportUrl(report.result_file_id, "binary")
    : null;

  const handleFile = useCallback(async (f: File) => {
    setBusy(true);
    setError(null);
    setReport(null);
    setSelectedIndex(null);
    setFile(f);
    try {
      const a = await api.uploadStl(f);
      setAnalysis(a);
      setSelectedMerge(new Set(a.components.map((c) => c.index)));
      setVisibility(
        Object.fromEntries(a.components.map((c) => [c.index, true]))
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
      setFile(null);
      setAnalysis(null);
    } finally {
      setBusy(false);
    }
  }, []);

  const handleMerge = useCallback(async () => {
    if (!analysis || selectedMerge.size === 0) return;
    setBusy(true);
    setError(null);
    try {
      const rep = await api.mergeFile(analysis.file_id, {
        component_indices: [...selectedMerge].sort((a, b) => a - b),
        max_gap: settings.max_gap,
        repair_level: settings.repair_level,
        voxel_resolution: settings.voxel_resolution,
      });
      setReport(rep);
      setSelectedIndex(null);
      viewerRef.current?.selectComponent(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Fusion failed");
    } finally {
      setBusy(false);
    }
  }, [analysis, selectedMerge, settings]);

  const handleRepair = useCallback(async () => {
    if (!analysis) return;
    setBusy(true);
    setError(null);
    try {
      const rep = await api.repairFile(analysis.file_id, settings.repair_level);
      setReport(rep);
      setSelectedIndex(null);
      viewerRef.current?.selectComponent(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Repair failed");
    } finally {
      setBusy(false);
    }
  }, [analysis, settings]);

  const handleExport = useCallback(
    async (format: "binary" | "ascii") => {
      if (!analysis) return;
      setBusy(true);
      setError(null);
      try {
        const id = report ? report.result_file_id : analysis.file_id;
        await api.downloadExport(id, format, `fixed_${analysis.filename}`);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Export failed");
      } finally {
        setBusy(false);
      }
    },
    [analysis, report]
  );

  const toggleMerge = useCallback((index: number) => {
    setSelectedMerge((prev) => {
      const next = new Set(prev);
      if (next.has(index)) next.delete(index);
      else next.add(index);
      return next;
    });
  }, []);

  const toggleVisibility = useCallback((index: number) => {
    setVisibility((prev) => ({ ...prev, [index]: prev[index] === false }));
  }, []);

  const handleSelect = useCallback((index: number | null) => {
    setSelectedIndex(index);
    viewerRef.current?.selectComponent(index);
  }, []);

  const handleSettingsChange = useCallback((patch: Partial<SettingsResponse>) => {
    setSettings((prev) => ({ ...prev, ...patch }));
  }, []);

  const handleSaveSettings = useCallback(async () => {
    setBusy(true);
    setError(null);
    try {
      const s = await api.saveSettings(settings);
      setSettings(s);
      setSavedFlash(true);
      window.setTimeout(() => setSavedFlash(false), 2500);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save settings");
    } finally {
      setBusy(false);
    }
  }, [settings]);

  return (
    <div className="flex h-full flex-col">
      <TopBar view={view} onViewChange={setView} />

      {error && (
        <div className="flex items-center gap-3 border-b border-rose-500/25 bg-rose-500/10 px-4 py-2 text-xs text-rose-200">
          <span className="flex-1">{error}</span>
          <button
            onClick={() => setError(null)}
            className="rounded px-2 py-0.5 font-medium text-rose-300 hover:bg-rose-500/20"
          >
            Dismiss
          </button>
        </div>
      )}

      {view === "workspace" && (
        <div className="flex flex-1 overflow-hidden">
          {analysis ? (
            <aside className="flex w-[340px] shrink-0 flex-col gap-4 overflow-y-auto border-r border-slate-800/70 p-4">
              <AnalysisPanel analysis={analysis} />
              <ComponentList
                analysis={analysis}
                selectedMerge={selectedMerge}
                visibility={visibility}
                selectedIndex={selectedIndex}
                onToggleMerge={toggleMerge}
                onToggleVisibility={toggleVisibility}
                onSelect={handleSelect}
              />
              <MergePanel
                componentCount={analysis.component_count}
                selectedCount={selectedMerge.size}
                minGap={analysis.min_gap}
                settings={settings}
                onSettingsChange={handleSettingsChange}
                onMerge={handleMerge}
                onRepair={handleRepair}
                busy={busy}
                report={report}
                hasResult={!!report}
              />
              <ExportBar
                disabled={!analysis}
                filename={`fixed_${analysis.filename}`}
                onExport={handleExport}
                busy={busy}
              />
            </aside>
          ) : (
            <aside className="hidden w-72 shrink-0 flex-col gap-4 border-r border-slate-800/70 p-4 lg:flex">
              <section className="panel p-4">
                <h2 className="panel-title mb-2">Workflow</h2>
                <ol className="space-y-2 text-[11px] leading-relaxed text-slate-400">
                  <li>
                    <span className="text-cyan-400">1 ·</span> Drop a dental
                    STL (binary or ASCII).
                  </li>
                  <li>
                    <span className="text-cyan-400">2 ·</span> Inspect every
                    disconnected shell in 3D.
                  </li>
                  <li>
                    <span className="text-cyan-400">3 ·</span> Fuse shells with
                    a boolean union and repair the mesh.
                  </li>
                  <li>
                    <span className="text-cyan-400">4 ·</span> Export one clean,
                    CAD-ready STL.
                  </li>
                </ol>
              </section>
              <section className="panel p-4">
                <h2 className="panel-title mb-2">Dental Safe Mode</h2>
                <p className="text-[11px] leading-relaxed text-slate-500">
                  Topology repair only. Crown anatomy, margins, contact points
                  and implant connection geometry are preserved — the engine
                  never smooths or redesigns the mesh.
                </p>
              </section>
            </aside>
          )}

          <main className="relative min-w-0 flex-1">
            {analysis ? (
              <>
                <div className="absolute inset-x-0 top-0 z-10 flex items-center gap-2 p-3">
                  <button
                    className={`btn-ghost !px-2.5 !py-1.5 text-xs ${
                      wireframe ? "!border-cyan-500/60 !text-cyan-300" : ""
                    }`}
                    onClick={() => {
                      const next = !wireframe;
                      setWireframe(next);
                      viewerRef.current?.setWireframe(next);
                    }}
                  >
                    Wireframe
                  </button>
                  <button
                    className={`btn-ghost !px-2.5 !py-1.5 text-xs ${
                      transparency ? "!border-cyan-500/60 !text-cyan-300" : ""
                    }`}
                    onClick={() => {
                      const next = !transparency;
                      setTransparency(next);
                      viewerRef.current?.setTransparency(next);
                    }}
                  >
                    X-ray
                  </button>
                  <button
                    className="btn-ghost !px-2.5 !py-1.5 text-xs"
                    onClick={() => viewerRef.current?.resetCamera()}
                  >
                    Reset view
                  </button>
                  <div className="ml-auto flex items-center gap-2">
                    {selectedIndex !== null && analysis.components[selectedIndex] && (
                      <span className="rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 text-[10px] font-medium text-cyan-300">
                        {analysis.components[selectedIndex].label} selected
                      </span>
                    )}
                    <span className="rounded-full border border-slate-700/70 bg-slate-900/60 px-2.5 py-1 text-[10px] font-medium text-slate-400">
                      {analysis.component_count} shell
                      {analysis.component_count === 1 ? "" : "s"} · drag to
                      orbit · scroll to zoom
                    </span>
                  </div>
                </div>
                <Viewer3D
                  ref={viewerRef}
                  stlFile={file}
                  resultStlUrl={resultStlUrl}
                  analysis={analysis}
                  selectedIndex={selectedIndex}
                  onSelectComponent={handleSelect}
                />
              </>
            ) : (
              <UploadDropzone busy={busy} onFile={handleFile} />
            )}
          </main>
        </div>
      )}

      {view === "history" && <HistoryView />}
      {view === "settings" && (
        <SettingsView
          settings={settings}
          onChange={handleSettingsChange}
          onSave={handleSaveSettings}
          saving={busy}
          saved={savedFlash}
        />
      )}
    </div>
  );
}
