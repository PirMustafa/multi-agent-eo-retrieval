"""Factory that creates a ToolRegistry pre-loaded with all known handlers."""

from __future__ import annotations

from src.common.models import SubTaskType
from src.tool_invocation.registry import ToolRegistry
from src.tool_invocation.stub_handlers import (
    ChangeDetectionStub,
    SynthesisStub,
    TemporalRetrievalStub,
    UrbanGrowthStub,
    VegetationAnalysisStub,
)


def build_default_registry() -> ToolRegistry:
    """Return a registry with stub handlers for every known task type.

    As real handlers are implemented (Phases 3-5), swap stubs for
    production classes here.
    """
    registry = ToolRegistry()

    registry.register(SubTaskType.TEMPORAL_RETRIEVAL, TemporalRetrievalStub)
    registry.register(SubTaskType.URBAN_GROWTH, UrbanGrowthStub)
    registry.register(SubTaskType.VEGETATION_ANALYSIS, VegetationAnalysisStub)
    registry.register(SubTaskType.CHANGE_DETECTION, ChangeDetectionStub)
    registry.register(SubTaskType.SYNTHESIS, SynthesisStub)

    return registry
