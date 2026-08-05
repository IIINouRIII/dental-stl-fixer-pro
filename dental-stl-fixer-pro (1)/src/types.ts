export interface ComponentInfo {
  index: number;
  label: string;
  triangle_start: number;
  triangle_count: number;
  vertex_count: number;
  volume: number;
  centroid: number[];
  bounds: number[][];
}

export interface PairDistance {
  a: number;
  b: number;
  distance: number;
}

export interface AnalysisResponse {
  file_id: string;
  filename: string;
  file_size: number;
  file_format: "binary" | "ascii";
  triangle_count: number;
  vertex_count: number;
  component_count: number;
  watertight: boolean;
  winding_consistent: boolean;
  bounds: number[][];
  mesh_status: "Connected" | "Disconnected";
  min_gap: number | null;
  components: ComponentInfo[];
  distances: PairDistance[];
}

export interface MergeRequest {
  component_indices: number[];
  max_gap: number;
  repair_level: string;
  voxel_resolution: number;
}

export interface ValidationReport {
  result_file_id: string;
  fused: boolean;
  watertight: boolean;
  winding_consistent: boolean;
  component_count: number;
  triangle_count: number;
  vertex_count: number;
  warnings: string[];
  notes: string[];
  message: string;
}

export interface FileSummary {
  id: string;
  filename: string;
  status: string;
  kind: string;
  file_format: string;
  file_size: number;
  triangle_count: number;
  vertex_count: number;
  component_count: number;
  watertight: boolean;
  mesh_status: string;
  created_at: string;
}

export interface HistoryItem {
  id: string;
  file_id: string;
  filename: string;
  operation: string;
  result: string;
  message: string;
  timestamp: string;
}

export interface StatsResponse {
  processed: number;
  succeeded: number;
  failed: number;
  total_bytes: number;
}

export interface SettingsResponse {
  max_gap: number;
  repair_level: string;
  voxel_resolution: number;
}
