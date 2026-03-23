"""Tests for shared Pydantic models."""

from datetime import date

from src.common.models import (
    BoundingBox,
    PipelineResult,
    SpatialConstraint,
    SubTask,
    SubTaskResult,
    SubTaskStatus,
    SubTaskType,
    TaskPlan,
    TemporalRange,
)


def test_bounding_box_creation():
    bb = BoundingBox(min_lon=7.0, min_lat=44.0, max_lon=12.5, max_lat=46.0)
    assert bb.min_lon == 7.0
    assert bb.max_lat == 46.0


def test_spatial_constraint_without_bbox():
    sc = SpatialConstraint(region_name="Po Valley")
    assert sc.bounding_box is None


def test_temporal_range():
    tr = TemporalRange(start=date(2015, 1, 1), end=date(2017, 12, 31))
    assert tr.start.year == 2015
    assert tr.end.year == 2017


def test_sub_task_defaults():
    st = SubTask(
        id="test_1",
        type=SubTaskType.TEMPORAL_RETRIEVAL,
        description="Fetch data",
    )
    assert st.dependencies == []
    assert st.parameters == {}
    assert st.operation == ""


def test_task_plan_min_one_subtask():
    plan = TaskPlan(
        query="test",
        spatial_constraint=SpatialConstraint(region_name="Test"),
        temporal_range=TemporalRange(start=date(2015, 1, 1), end=date(2024, 12, 31)),
        sub_tasks=[
            SubTask(
                id="t1",
                type=SubTaskType.TEMPORAL_RETRIEVAL,
                description="fetch",
            )
        ],
    )
    assert len(plan.sub_tasks) == 1


def test_subtask_result_defaults():
    r = SubTaskResult(task_id="t1")
    assert r.status == SubTaskStatus.PENDING
    assert r.data == {}
    assert r.error is None


def test_pipeline_result_serialisation():
    plan = TaskPlan(
        query="test",
        spatial_constraint=SpatialConstraint(region_name="Test"),
        temporal_range=TemporalRange(start=date(2020, 1, 1), end=date(2020, 12, 31)),
        sub_tasks=[
            SubTask(id="t1", type=SubTaskType.SYNTHESIS, description="synth")
        ],
    )
    pr = PipelineResult(query="test", plan=plan, results=[], summary="done")
    data = pr.model_dump()
    assert data["summary"] == "done"
    assert data["plan"]["query"] == "test"
