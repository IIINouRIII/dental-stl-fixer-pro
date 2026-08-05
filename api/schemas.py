"""Pydantic request/response schemas for the API."""
from typing import List, Optional

from pydantic import BaseModel, Field


class ComponentInfo(BaseModel):
    index: int
    label: str
    triangle_start: int
    triangle_count: int
    vertex_count: int
    volume: float
    centroid: List[float]
    bounds: List[List[float]]


class PairDistance(BaseModel):
    a: int
    b: int
    distance: float


class AnalysisResponse(BaseModel):
    file_id: str
    filename: str
    file_size: int
    file_format: str
    triangle_count: int
    vertex_count: int
    component_count: int
    watertight: bool
    winding_consistent: bool
    bounds: List[List[float]]
    mesh_status: str
    min_gap: Optional[float]
    components: List[ComponentInfo]
    distances: List[PairDistance]


class MergeRequest(BaseModel):
    component_indices: List[int] = Field(default_factory=list)
    max_gap: float = 0.10
    repair_level: str = "Medium"
    voxel_resolution: float = 0.02


class RepairRequest(BaseModel):
    repair_level: str = "Medium"


class ValidationReport(BaseModel):
    result_file_id: str
    fused: bool
    watertight: bool
    winding_consistent: bool
    component_count: int
    triangle_count: int
    vertex_count: int
    warnings: List[str] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)
    message: str


class FileSummary(BaseModel):
    id: str
    filename: str
    status: str
    kind: str
    file_format: str
    file_size: int
    triangle_count: int
    vertex_count: int
    component_count: int
    watertight: bool
    mesh_status: str
    created_at: str


class HistoryItem(BaseModel):
    id: str
    file_id: str
    filename: str
    operation: str
    result: str
    message: str
    timestamp: str


class StatsResponse(BaseModel):
    processed: int
    succeeded: int
    failed: int
    total_bytes: int


class SettingsResponse(BaseModel):
    max_gap: float
    repair_level: str
    voxel_resolution: float


class SettingsUpdate(BaseModel):
    max_gap: Optional[float] = None
    repair_level: Optional[str] = None
    voxel_resolution: Optional[float] = None
