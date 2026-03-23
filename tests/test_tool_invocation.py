"""Tests for the Tool-Invocation Manager (Phase 2) — registry + orchestrator."""

from datetime import date

import pytest
import pytest_asyncio

from src.common.models import (
    SpatialConstraint,
    SubTask,
    SubTaskResult,
    SubTaskStatus,
    SubTaskType,
    TaskPlan,
    TemporalRange,
)
from src.tool_invocation.base_handler import BaseHandler
from src.tool_invocation.defaults import build_default_registry
from src.tool_invocation.orchestrator import Orchestrator
from src.tool_invocation.registry import ToolRegistry


# ── Registry tests ───────────────────────────────────────────────────────────

def test_registry_register_and_get():
    reg = ToolRegistry()

    class DummyHandler(BaseHandler):
        async def execute(self, task, context):
            return self.success(task, {"ok": True})

    reg.register(SubTaskType.TEMPORAL_RETRIEVAL, DummyHandler)
    assert reg.get(SubTaskType.TEMPORAL_RETRIEVAL) is DummyHandler


def test_registry_missing_key_raises():
    reg = ToolRegistry()
    with pytest.raises(KeyError, match="No handler registered"):
        reg.get(SubTaskType.CBIR)


def test_default_registry_has_expected_types():
    reg = build_default_registry()
    assert reg.has(SubTaskType.TEMPORAL_RETRIEVAL)
    assert reg.has(SubTaskType.URBAN_GROWTH)
    assert reg.has(SubTaskType.CHANGE_DETECTION)
    assert reg.has(SubTaskType.SYNTHESIS)


# ── Orchestrator tests ───────────────────────────────────────────────────────

def _make_plan() -> TaskPlan:
    """Build a small plan for testing the orchestrator."""
    return TaskPlan(
        query="test query",
        spatial_constraint=SpatialConstraint(region_name="Test Region"),
        temporal_range=TemporalRange(
            start=date(2020, 1, 1), end=date(2022, 12, 31)
        ),
        sub_tasks=[
            SubTask(
                id="fetch_1",
                type=SubTaskType.TEMPORAL_RETRIEVAL,
                description="Fetch period 1",
                spatial_constraint=SpatialConstraint(region_name="Test Region"),
                temporal_range=TemporalRange(
                    start=date(2020, 1, 1), end=date(2020, 12, 31)
                ),
                operation="fetch",
                dependencies=[],
            ),
            SubTask(
                id="fetch_2",
                type=SubTaskType.TEMPORAL_RETRIEVAL,
                description="Fetch period 2",
                spatial_constraint=SpatialConstraint(region_name="Test Region"),
                temporal_range=TemporalRange(
                    start=date(2021, 1, 1), end=date(2022, 12, 31)
                ),
                operation="fetch",
                dependencies=[],
            ),
            SubTask(
                id="analyse",
                type=SubTaskType.URBAN_GROWTH,
                description="Analyse growth",
                dependencies=["fetch_1", "fetch_2"],
            ),
            SubTask(
                id="synth",
                type=SubTaskType.SYNTHESIS,
                description="Synthesise",
                dependencies=["analyse"],
            ),
        ],
    )


@pytest.mark.asyncio
async def test_orchestrator_runs_all_tasks():
    registry = build_default_registry()
    orchestrator = Orchestrator(registry)
    plan = _make_plan()
    result = await orchestrator.run(plan)

    assert len(result.results) == 4
    statuses = {r.status for r in result.results}
    assert statuses == {SubTaskStatus.COMPLETED}


@pytest.mark.asyncio
async def test_orchestrator_respects_dependency_order():
    registry = build_default_registry()
    orchestrator = Orchestrator(registry)
    plan = _make_plan()
    result = await orchestrator.run(plan)

    # Build order seen
    order = [r.task_id for r in result.results]
    # fetch_1 and fetch_2 should appear before analyse
    assert order.index("fetch_1") < order.index("analyse")
    assert order.index("fetch_2") < order.index("analyse")
    # analyse should appear before synth
    assert order.index("analyse") < order.index("synth")


@pytest.mark.asyncio
async def test_orchestrator_skips_unregistered_type():
    registry = ToolRegistry()  # empty registry
    orchestrator = Orchestrator(registry)
    plan = TaskPlan(
        query="test",
        spatial_constraint=SpatialConstraint(region_name="X"),
        temporal_range=TemporalRange(
            start=date(2020, 1, 1), end=date(2020, 12, 31)
        ),
        sub_tasks=[
            SubTask(
                id="t1",
                type=SubTaskType.CBIR,
                description="No handler for CBIR",
            )
        ],
    )
    result = await orchestrator.run(plan)
    assert result.results[0].status == SubTaskStatus.SKIPPED


def test_topological_batches_parallel_tasks():
    """Independent tasks should land in the same batch."""
    plan = _make_plan()
    batches = Orchestrator._topological_batches(plan.sub_tasks)

    # Batch 0 should contain the two independent fetch tasks
    batch_0_ids = {t.id for t in batches[0]}
    assert batch_0_ids == {"fetch_1", "fetch_2"}

    # Batch 1 should be analyse, Batch 2 should be synth
    assert batches[1][0].id == "analyse"
    assert batches[2][0].id == "synth"
