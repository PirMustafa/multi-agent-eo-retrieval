"""Base class for all task handlers (sub-agents)."""

from __future__ import annotations

import abc
import logging

from src.common.models import SubTask, SubTaskResult, SubTaskStatus

logger = logging.getLogger(__name__)


class BaseHandler(abc.ABC):
    """Abstract base that every execution handler must implement."""

    @abc.abstractmethod
    async def execute(self, task: SubTask, context: dict) -> SubTaskResult:
        """Execute *task* and return a SubTaskResult.

        Parameters
        ----------
        task : SubTask
            The sub-task to execute.
        context : dict
            Shared context dict that earlier tasks may have written to.
            Keyed by sub-task id → SubTaskResult.
        """

    # Helper to build result objects quickly
    @staticmethod
    def success(task: SubTask, data: dict) -> SubTaskResult:
        return SubTaskResult(
            task_id=task.id, status=SubTaskStatus.COMPLETED, data=data
        )

    @staticmethod
    def failure(task: SubTask, error: str) -> SubTaskResult:
        return SubTaskResult(
            task_id=task.id, status=SubTaskStatus.FAILED, error=error
        )
