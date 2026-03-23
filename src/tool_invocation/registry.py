"""Tool Registry — maps SubTaskType → handler class."""

from __future__ import annotations

import logging
from typing import Type

from src.common.models import SubTaskType
from src.tool_invocation.base_handler import BaseHandler

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Central registry that maps sub-task types to their handler classes.

    Usage::

        registry = ToolRegistry()
        registry.register(SubTaskType.TEMPORAL_RETRIEVAL, TemporalRetrievalHandler)
        handler = registry.get(SubTaskType.TEMPORAL_RETRIEVAL)
    """

    def __init__(self) -> None:
        self._handlers: dict[SubTaskType, Type[BaseHandler]] = {}

    def register(
        self, task_type: SubTaskType, handler_cls: Type[BaseHandler]
    ) -> None:
        """Register a handler class for a given sub-task type."""
        if task_type in self._handlers:
            logger.warning(
                "Overwriting handler for %s: %s → %s",
                task_type,
                self._handlers[task_type].__name__,
                handler_cls.__name__,
            )
        self._handlers[task_type] = handler_cls
        logger.info("Registered handler %s for %s", handler_cls.__name__, task_type)

    def get(self, task_type: SubTaskType) -> Type[BaseHandler]:
        """Return the handler class for *task_type*, or raise KeyError."""
        try:
            return self._handlers[task_type]
        except KeyError:
            raise KeyError(
                f"No handler registered for task type '{task_type.value}'. "
                f"Available: {[t.value for t in self._handlers]}"
            )

    def has(self, task_type: SubTaskType) -> bool:
        return task_type in self._handlers

    @property
    def registered_types(self) -> list[SubTaskType]:
        return list(self._handlers.keys())
