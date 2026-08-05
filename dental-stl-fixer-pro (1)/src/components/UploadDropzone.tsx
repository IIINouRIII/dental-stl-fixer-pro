import { useRef, useState } from "react";

interface UploadDropzoneProps {
  busy: boolean;
  onFile: (file: File) => void;
}

const STEPS = ["Analyze", "Fuse", "Repair", "Export"];

export default function UploadDropzone({ busy, onFile }: UploadDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);

  const handleFiles = (files: FileList | null) => {
    const f = files?.[0];
    if (f && !busy) onFile(f);
  };

  return (
    <div className="flex h-full flex-col items-center justify-center gap-8 p-8">
      <div
        role="button"
        tabIndex={0}
        aria-label="Upload STL file"
        onClick={() => !busy && inputRef.current?.click()}
        onKeyDown={(e) => e.key === "Enter" && !busy && inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`group relative flex w-full max-w-2xl cursor-pointer flex-col items-center gap-4 rounded-2xl border-2 border-dashed px-8 py-14 text-center transition-all duration-200 ${
          dragOver
            ? "border-cyan-400 bg-cyan-500/10 shadow-[0_0_60px_-15px_rgba(34,211,238,0.45)]"
            : "border-slate-700 bg-slate-900/40 hover:border-cyan-500/60 hover:bg-slate-900/60"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".stl"
          className="hidden"
          onChange={(e) => {
            handleFiles(e.target.files);
            e.target.value = "";
          }}
        />
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-cyan-500/20 to-teal-500/10 text-cyan-300 ring-1 ring-cyan-500/30 transition-transform duration-200 group-hover:scale-105">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinecap="round"
            strokeLinejoin="round"
            className="h-8 w-8"
            aria-hidden="true"
          >
            <path d="M12 16V4m0 0l-4 4m4-4l4 4" />
            <path d="M4 16v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" />
          </svg>
        </div>
        <div>
          <p className="text-lg font-semibold text-slate-100">
            {busy ? "Analyzing STL…" : "Drop your STL file here"}
          </p>
          <p className="mt-1 text-sm text-slate-500">
            or click to browse · binary &amp; ASCII STL supported
          </p>
        </div>
        {busy && (
          <div className="flex items-center gap-2 text-xs text-cyan-300">
            <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-cyan-400/30 border-t-cyan-300" />
            parsing mesh, detecting components…
          </div>
        )}
      </div>

      <div className="flex items-center gap-2">
        {STEPS.map((s, i) => (
          <div key={s} className="flex items-center gap-2">
            {i > 0 && <span className="h-px w-6 bg-slate-700" />}
            <span className="flex items-center gap-1.5 rounded-full border border-slate-800 bg-slate-900/60 px-3 py-1 text-[11px] font-medium text-slate-400">
              <span className="text-cyan-400">{i + 1}</span>
              {s}
            </span>
          </div>
        ))}
      </div>

      <div className="max-w-md text-center text-xs leading-relaxed text-slate-600">
        A single STL can hide disconnected bodies — a crown and its abutment in
        one file. Dental STL Fixer Pro detects every shell, lets you fuse and
        repair them safely, and exports one clean, CAD-ready mesh.
      </div>
    </div>
  );
}
