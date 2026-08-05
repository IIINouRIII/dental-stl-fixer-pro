export function formatBytes(bytes: number): string {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.min(
    units.length - 1,
    Math.floor(Math.log(bytes) / Math.log(1024))
  );
  const v = bytes / 1024 ** i;
  return `${v >= 100 ? v.toFixed(0) : v.toFixed(1)} ${units[i]}`;
}

export function formatCount(n: number): string {
  return n.toLocaleString("en-US");
}

export function formatVolume(v: number): string {
  if (Math.abs(v) < 0.001) return `${v.toFixed(4)} mm³`;
  if (Math.abs(v) < 1) return `${v.toFixed(3)} mm³`;
  return `${v.toFixed(1)} mm³`;
}

export function formatGap(g: number | null): string {
  if (g === null) return "—";
  return `${g.toFixed(3)} mm`;
}

export function formatTime(iso: string): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
