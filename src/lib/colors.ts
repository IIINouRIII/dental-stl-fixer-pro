/** Distinct component palette (visible on the dark viewer background). */
export const COMPONENT_COLORS = [
  "#22d3ee", // cyan
  "#f59e0b", // amber
  "#a78bfa", // violet
  "#fb7185", // rose
  "#34d399", // emerald
  "#facc15", // yellow
  "#60a5fa", // blue
  "#f472b6", // pink
  "#4ade80", // green
  "#fb923c", // orange
  "#e879f9", // fuchsia
  "#2dd4bf", // teal
];

export function colorForIndex(index: number): string {
  return COMPONENT_COLORS[index % COMPONENT_COLORS.length];
}
