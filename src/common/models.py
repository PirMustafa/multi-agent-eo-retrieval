"""Shared Pydantic models for the entire pipeline."""

from __future__ import annotations

import enum
from datetime import date
from typing import Any

from pydantic import BaseModel, Field


# ── Enumerations ─────────────────────────────────────────────────────────────

class SubTaskType(str, enum.Enum):
    """Categories of work a sub-task can represent."""
    TEMPORAL_RETRIEVAL = "temporal_retrieval"
    URBAN_GROWTH = "urban_growth"
    VEGETATION_ANALYSIS = "vegetation_analysis"
    CHANGE_DETECTION = "change_detection"
    CBIR = "content_based_image_retrieval"
    MULTI_MODAL_RETRIEVAL = "multi_modal_retrieval"
    SYNTHESIS = "synthesis"


class SubTaskStatus(str, enum.Enum):
    """Lifecycle states for a sub-task."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


# ── Spatial / Temporal primitives ────────────────────────────────────────────

class BoundingBox(BaseModel):
    """WGS-84 bounding box (lon/lat)."""
    min_lon: float = Field(..., ge=-180, le=180)
    min_lat: float = Field(..., ge=-90, le=90)
    max_lon: float = Field(..., ge=-180, le=180)
    max_lat: float = Field(..., ge=-90, le=90)


class SpatialConstraint(BaseModel):
    """Human-readable region name plus its resolved bounding box."""
    region_name: str = Field(..., description="E.g. 'Po Valley'")
    bounding_box: BoundingBox | None = Field(
        default=None,
        description="Resolved after geocoding; may be None before resolution.",
    )


class TemporalRange(BaseModel):
    """Inclusive date range for a temporal slice."""
    start: date
    end: date


# ── Sub-task & Task Plan ─────────────────────────────────────────────────────

class SubTask(BaseModel):
    """A single unit of work produced by the Planning Agent."""
    id: str = Field(..., description="Unique identifier, e.g. 'retrieve_2015_2017'")
    type: SubTaskType
    description: str = Field(..., description="Human-readable explanation")
    spatial_constraint: SpatialConstraint | None = None
    temporal_range: TemporalRange | None = None
    operation: str = Field(
        default="",
        description="Specific operation name, e.g. 'compute_ndbi', 'fetch_sentinel2'",
    )
    dependencies: list[str] = Field(
        default_factory=list,
        description="IDs of sub-tasks that must complete before this one.",
    )
    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="Extra key-value params forwarded to the handler.",
    )


class TaskPlan(BaseModel):
    """Output of the Planning Agent: an ordered list of sub-tasks."""
    query: str = Field(..., description="Original user query")
    spatial_constraint: SpatialConstraint = Field(
        ..., description="Top-level spatial constraint extracted from the query"
    )
    temporal_range: TemporalRange = Field(
        ..., description="Overall temporal range extracted from the query"
    )
    sub_tasks: list[SubTask] = Field(
        ..., min_length=1, description="Decomposed sub-tasks"
    )


# ── Execution results ────────────────────────────────────────────────────────

class SubTaskResult(BaseModel):
    """Result produced by executing a single sub-task."""
    task_id: str
    status: SubTaskStatus = SubTaskStatus.PENDING
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class PipelineResult(BaseModel):
    """Aggregated output of the full pipeline."""
    query: str
    plan: TaskPlan
    results: list[SubTaskResult] = Field(default_factory=list)
    summary: str = ""
