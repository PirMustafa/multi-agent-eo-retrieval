"""Orchestrator — routes sub-tasks to handlers, respects dependencies,
and supports parallel execution of independent tasks."""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict

from src.common.models import (
    PipelineResult,
    SubTask,
    SubTaskResult,
    SubTaskStatus,
    TaskPlan,
)
from src.tool_invocation.registry import ToolRegistry

logger = logging.getLogger(__name__)


class Orchestrator:
    """Reads a TaskPlan, topologically sorts sub-tasks, and dispatches them
    to registered handlers — running independent tasks in parallel."""

    def __init__(self, registry: ToolRegistry) -> None:
        self._registry = registry

    # ── public API ───────────────────────────────────────────────────────

    async def run(self, plan: TaskPlan) -> PipelineResult:
        """Execute every sub-task in *plan* and return the pipeline result."""
        context: dict[str, SubTaskResult] = {}
        execution_order = self._topological_batches(plan.sub_tasks)

        logger.info(
            "Orchestrator: %d sub-tasks in %d execution waves",
            len(plan.sub_tasks),
            len(execution_order),
        )

        all_results: list[SubTaskResult] = []

        for wave_idx, batch in enumerate(execution_order):
            logger.info(
                "Wave %d: executing %s",
                wave_idx,
                [t.id for t in batch],
            )
            wave_results = await asyncio.gather(
                *(self._execute_one(task, context) for task in batch),
                return_exceptions=False,
            )
            for result in wave_results:
                context[result.task_id] = result
                all_results.append(result)

        return PipelineResult(
            query=plan.query,
            plan=plan,
            results=all_results,
        )

    # ── internals ────────────────────────────────────────────────────────

    async def _execute_one(
        self, task: SubTask, context: dict[str, SubTaskResult]
    ) -> SubTaskResult:
        """Instantiate the right handler and execute a single sub-task."""
        try:
            handler_cls = self._registry.get(task.type)
        except KeyError as exc:
            logger.error("No handler for task %s: %s", task.id, exc)
            return SubTaskResult(
                task_id=task.id,
                status=SubTaskStatus.SKIPPED,
                error=str(exc),
            )

        handler = handler_cls()
        logger.info("Running handler %s for task %s", handler_cls.__name__, task.id)

        try:
            result = await handler.execute(task, context)
        except Exception as exc:
            logger.exception("Handler crashed for task %s", task.id)
            result = SubTaskResult(
                task_id=task.id,
                status=SubTaskStatus.FAILED,
                error=str(exc),
            )

        logger.info("Task %s finished with status %s", task.id, result.status.value)
        return result

    # ── dependency resolution ────────────────────────────────────────────

    @staticmethod
    def _topological_batches(tasks: list[SubTask]) -> list[list[SubTask]]:
        """Group sub-tasks into waves where each wave's tasks can run in
        parallel (all their dependencies are satisfied by earlier waves).

        Returns a list of batches (each batch is a list of SubTask).
        """
        task_map: dict[str, SubTask] = {t.id: t for t in tasks}
        in_degree: dict[str, int] = {t.id: 0 for t in tasks}
        dependents: dict[str, list[str]] = defaultdict(list)

        for t in tasks:
            for dep in t.dependencies:
                if dep in task_map:
                    in_degree[t.id] += 1
                    dependents[dep].append(t.id)

        batches: list[list[SubTask]] = []
        ready = [tid for tid, deg in in_degree.items() if deg == 0]

        while ready:
            batch = [task_map[tid] for tid in ready]
            batches.append(batch)

            next_ready: list[str] = []
            for tid in ready:
                for dep_tid in dependents[tid]:
                    in_degree[dep_tid] -= 1
                    if in_degree[dep_tid] == 0:
                        next_ready.append(dep_tid)
            ready = next_ready

        # Detect cycles
        scheduled = sum(len(b) for b in batches)
        if scheduled < len(tasks):
            unscheduled = [t.id for t in tasks if t.id not in
                           {t2.id for b in batches for t2 in b}]
            logger.error(
                "Dependency cycle detected! Unscheduled tasks: %s", unscheduled
            )
            # Force-append remaining tasks as a final wave
            batches.append([task_map[tid] for tid in unscheduled])

        return batches
