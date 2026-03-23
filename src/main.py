"""CLI entrypoint — run the full planning + orchestration pipeline."""

from __future__ import annotations

import asyncio
import json
import logging
import sys

from src.common.models import PipelineResult
from src.planning_agent.planner import PlanningAgent
from src.tool_invocation.defaults import build_default_registry
from src.tool_invocation.orchestrator import Orchestrator


def _setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
        datefmt="%H:%M:%S",
    )


def _pretty_print(result: PipelineResult) -> None:
    """Print the pipeline result as indented JSON."""
    print("\n" + "=" * 72)
    print("PIPELINE RESULT")
    print("=" * 72)
    print(result.model_dump_json(indent=2))


async def run_pipeline(query: str) -> PipelineResult:
    """Full Phase 1 → Phase 2 pipeline."""
    # Phase 1 — Planning
    planner = PlanningAgent()
    plan = planner.decompose(query)

    logging.getLogger(__name__).info(
        "Task plan created: %d sub-tasks", len(plan.sub_tasks)
    )

    # Phase 2 — Orchestration
    registry = build_default_registry()
    orchestrator = Orchestrator(registry)
    result = await orchestrator.run(plan)

    return result


def main() -> None:
    _setup_logging(verbose="--verbose" in sys.argv or "-v" in sys.argv)

    # Accept query from CLI args or use a default demo query
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    query = " ".join(args) if args else (
        "Track urban growth in the Po Valley over 10 years"
    )

    logging.getLogger(__name__).info("Query: %s", query)
    result = asyncio.run(run_pipeline(query))
    _pretty_print(result)


if __name__ == "__main__":
    main()
