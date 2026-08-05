import type {
  AnalysisResponse,
  HistoryItem,
  MergeRequest,
  SettingsResponse,
  StatsResponse,
  ValidationReport,
} from "../types";

const API = "/api";

async function jsonOrThrow(res: Response): Promise<any> {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else if (body?.message) detail = body.message;
    } catch {
      /* keep default */
    }
    throw new Error(detail);
  }
  return res.json();
}

export async function uploadStl(file: File): Promise<AnalysisResponse> {
  const fd = new FormData();
  fd.append("file", file);
  const res = await fetch(`${API}/files`, { method: "POST", body: fd });
  return jsonOrThrow(res) as Promise<AnalysisResponse>;
}

export async function getFile(id: string): Promise<AnalysisResponse> {
  const res = await fetch(`${API}/files/${id}`);
  return jsonOrThrow(res) as Promise<AnalysisResponse>;
}

export async function mergeFile(
  id: string,
  req: MergeRequest
): Promise<ValidationReport> {
  const res = await fetch(`${API}/files/${id}/merge`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  return jsonOrThrow(res) as Promise<ValidationReport>;
}

export async function repairFile(
  id: string,
  repairLevel: string
): Promise<ValidationReport> {
  const res = await fetch(`${API}/files/${id}/repair`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repair_level: repairLevel }),
  });
  return jsonOrThrow(res) as Promise<ValidationReport>;
}

export function exportUrl(id: string, format: "binary" | "ascii"): string {
  return `${API}/files/${id}/export?format=${format}`;
}

export async function downloadExport(
  id: string,
  format: "binary" | "ascii",
  filename: string
): Promise<void> {
  const res = await fetch(exportUrl(id, format));
  if (!res.ok) {
    let detail = `Export failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      /* keep default */
    }
    throw new Error(detail);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export async function getHistory(): Promise<any[]> {
  const res = await fetch(`${API}/history`);
  return jsonOrThrow(res) as Promise<any[]>;
}

export async function getStats(): Promise<StatsResponse> {
  const res = await fetch(`${API}/stats`);
  return jsonOrThrow(res) as Promise<StatsResponse>;
}

export async function getLogs(): Promise<HistoryItem[]> {
  const res = await fetch(`${API}/logs`);
  return jsonOrThrow(res) as Promise<HistoryItem[]>;
}

export async function getSettings(): Promise<SettingsResponse> {
  const res = await fetch(`${API}/settings`);
  return jsonOrThrow(res) as Promise<SettingsResponse>;
}

export async function saveSettings(
  patch: Partial<SettingsResponse>
): Promise<SettingsResponse> {
  const res = await fetch(`${API}/settings`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch),
  });
  return jsonOrThrow(res) as Promise<SettingsResponse>;
}
