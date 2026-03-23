"""Tests for the Planning Agent (Phase 1).

Uses a mock LLM response so tests don't require an API key.
"""

from datetime import date
from unittest.mock import MagicMock, patch

import pytest

from src.common.models import SubTaskType, TaskPlan
from src.planning_agent.planner import PlanningAgent


# A realistic LLM response for "Track urban growth in the Po Valley over 10 years"
MOCK_LLM_RESPONSE = {
    "query": "Track urban growth in the Po Valley over 10 years",
    "spatial_constraint": {"region_name": "Po Valley"},
    "temporal_range": {"start": "2015-01-01", "end": "2024-12-31"},
    "sub_tasks": [
        {
            "id": "retrieve_2015_2017",
            "type": "temporal_retrieval",
            "description": "Fetch Sentinel-2 imagery for the Po Valley (2015-2017)",
            "spatial_constraint": {"region_name": "Po Valley"},
            "temporal_range": {"start": "2015-01-01", "end": "2017-12-31"},
            "operation": "fetch_sentinel2",
            "dependencies": [],
            "parameters": {"product": "L2A"},
        },
        {
            "id": "retrieve_2018_2020",
            "type": "temporal_retrieval",
            "description": "Fetch Sentinel-2 imagery for the Po Valley (2018-2020)",
            "spatial_constraint": {"region_name": "Po Valley"},
            "temporal_range": {"start": "2018-01-01", "end": "2020-12-31"},
            "operation": "fetch_sentinel2",
            "dependencies": [],
            "parameters": {"product": "L2A"},
        },
        {
            "id": "retrieve_2021_2024",
            "type": "temporal_retrieval",
            "description": "Fetch Sentinel-2 imagery for the Po Valley (2021-2024)",
            "spatial_constraint": {"region_name": "Po Valley"},
            "temporal_range": {"start": "2021-01-01", "end": "2024-12-31"},
            "operation": "fetch_sentinel2",
            "dependencies": [],
            "parameters": {"product": "L2A"},
        },
        {
            "id": "urban_growth_analysis",
            "type": "urban_growth",
            "description": "Compute NDBI and classify urban expansion across all periods",
            "spatial_constraint": {"region_name": "Po Valley"},
            "temporal_range": {"start": "2015-01-01", "end": "2024-12-31"},
            "operation": "compute_ndbi",
            "dependencies": [
                "retrieve_2015_2017",
                "retrieve_2018_2020",
                "retrieve_2021_2024",
            ],
            "parameters": {},
        },
        {
            "id": "change_detection",
            "type": "change_detection",
            "description": "Detect year-over-year land-use changes",
            "spatial_constraint": {"region_name": "Po Valley"},
            "temporal_range": {"start": "2015-01-01", "end": "2024-12-31"},
            "operation": "image_differencing",
            "dependencies": [
                "retrieve_2015_2017",
                "retrieve_2018_2020",
                "retrieve_2021_2024",
            ],
            "parameters": {},
        },
        {
            "id": "final_synthesis",
            "type": "synthesis",
            "description": "Aggregate results into a summary report",
            "spatial_constraint": {"region_name": "Po Valley"},
            "temporal_range": {"start": "2015-01-01", "end": "2024-12-31"},
            "operation": "aggregate_report",
            "dependencies": ["urban_growth_analysis", "change_detection"],
            "parameters": {},
        },
    ],
}


@pytest.fixture
def mock_planner():
    """Return a PlanningAgent with a mocked LLM client."""
    with patch("src.planning_agent.planner.OpenAI") as MockOpenAI:
        # Set up the mock chain: client.chat.completions.create(...)
        mock_client = MagicMock()
        MockOpenAI.return_value = mock_client

        import json
        mock_choice = MagicMock()
        mock_choice.message.content = json.dumps(MOCK_LLM_RESPONSE)
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        agent = PlanningAgent()
        yield agent


@pytest.fixture
def mock_planner_no_geocode(mock_planner):
    """Planner with geocoding also mocked (no network calls)."""
    with patch("src.planning_agent.planner.geocode_region") as mock_geo:
        from src.common.models import BoundingBox, SpatialConstraint
        mock_geo.return_value = SpatialConstraint(
            region_name="Po Valley",
            bounding_box=BoundingBox(
                min_lon=7.0, min_lat=44.0, max_lon=12.5, max_lat=46.0
            ),
        )
        yield mock_planner


def test_decompose_returns_task_plan(mock_planner_no_geocode):
    plan = mock_planner_no_geocode.decompose(
        "Track urban growth in the Po Valley over 10 years"
    )
    assert isinstance(plan, TaskPlan)


def test_decompose_has_correct_subtask_count(mock_planner_no_geocode):
    plan = mock_planner_no_geocode.decompose(
        "Track urban growth in the Po Valley over 10 years"
    )
    assert len(plan.sub_tasks) == 6


def test_decompose_subtask_types(mock_planner_no_geocode):
    plan = mock_planner_no_geocode.decompose(
        "Track urban growth in the Po Valley over 10 years"
    )
    types = {st.type for st in plan.sub_tasks}
    assert SubTaskType.TEMPORAL_RETRIEVAL in types
    assert SubTaskType.URBAN_GROWTH in types
    assert SubTaskType.SYNTHESIS in types


def test_decompose_dependencies(mock_planner_no_geocode):
    plan = mock_planner_no_geocode.decompose(
        "Track urban growth in the Po Valley over 10 years"
    )
    synth = next(st for st in plan.sub_tasks if st.type == SubTaskType.SYNTHESIS)
    assert len(synth.dependencies) == 2
    assert "urban_growth_analysis" in synth.dependencies


def test_decompose_spatial_resolved(mock_planner_no_geocode):
    plan = mock_planner_no_geocode.decompose(
        "Track urban growth in the Po Valley over 10 years"
    )
    assert plan.spatial_constraint.bounding_box is not None
    assert plan.spatial_constraint.bounding_box.min_lon == 7.0


def test_parse_plan_validates_schema():
    """Feeding the mock JSON directly into _parse_plan should work."""
    plan = PlanningAgent._parse_plan(MOCK_LLM_RESPONSE)
    assert plan.query == "Track urban growth in the Po Valley over 10 years"
    assert plan.temporal_range.start == date(2015, 1, 1)
