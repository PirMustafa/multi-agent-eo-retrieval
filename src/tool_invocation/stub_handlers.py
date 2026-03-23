"""Stub handlers — placeholder implementations that return mock data.

These allow the full pipeline to run end-to-end while the real
temporal retrieval and execution agents are built in later phases.
"""

from __future__ import annotations

import logging

from src.common.models import SubTask, SubTaskResult
from src.tool_invocation.base_handler import BaseHandler

logger = logging.getLogger(__name__)


class TemporalRetrievalStub(BaseHandler):
    """Mock data fetcher — simulates querying an EO archive."""

    async def execute(self, task: SubTask, context: dict) -> SubTaskResult:
        logger.info("[STUB] Fetching data for %s", task.id)
        tr = task.temporal_range
        return self.success(task, {
            "source": "sentinel-2 (stub)",
            "region": task.spatial_constraint.region_name if task.spatial_constraint else "unknown",
            "date_range": f"{tr.start} → {tr.end}" if tr else "N/A",
            "images_found": 42,
            "note": "Stub — replace with real EO API connector.",
        })


class UrbanGrowthStub(BaseHandler):
    """Mock urban growth analyser."""

    async def execute(self, task: SubTask, context: dict) -> SubTaskResult:
        logger.info("[STUB] Analysing urban growth for %s", task.id)
        return self.success(task, {
            "metric": "NDBI",
            "built_up_area_km2": 1234.5,
            "change_pct": 12.3,
            "note": "Stub — replace with real NDBI / classifier.",
        })


class VegetationAnalysisStub(BaseHandler):
    """Mock vegetation analyser."""

    async def execute(self, task: SubTask, context: dict) -> SubTaskResult:
        logger.info("[STUB] Analysing vegetation for %s", task.id)
        return self.success(task, {
            "metric": "NDVI",
            "mean_ndvi": 0.45,
            "note": "Stub — replace with real NDVI computation.",
        })


class ChangeDetectionStub(BaseHandler):
    """Mock change detection agent."""

    async def execute(self, task: SubTask, context: dict) -> SubTaskResult:
        logger.info("[STUB] Running change detection for %s", task.id)
        return self.success(task, {
            "method": "image_differencing",
            "changed_pixels_pct": 8.7,
            "note": "Stub — replace with real change detection.",
        })


class SynthesisStub(BaseHandler):
    """Mock synthesis agent — aggregates results from earlier tasks."""

    async def execute(self, task: SubTask, context: dict) -> SubTaskResult:
        logger.info("[STUB] Synthesising results for %s", task.id)
        dep_summaries = []
        for dep_id in task.dependencies:
            dep_result = context.get(dep_id)
            if dep_result:
                dep_summaries.append({dep_id: dep_result.data})
        return self.success(task, {
            "aggregated_from": [d for d in task.dependencies],
            "dep_summaries": dep_summaries,
            "summary_text": "Stub synthesis — urban area grew ~12% over the period.",
            "note": "Stub — replace with LLM-powered narrative generator.",
        })
