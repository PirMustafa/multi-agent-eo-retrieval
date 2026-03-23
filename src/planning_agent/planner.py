"""Planning Agent — decomposes a user query into a structured TaskPlan."""

from __future__ import annotations

import json
import logging
from typing import Any

from openai import OpenAI

from src.common.config import get_settings
from src.common.geocoding import geocode_region
from src.common.models import TaskPlan
from src.planning_agent.prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE

logger = logging.getLogger(__name__)


class PlanningAgent:
    """LLM-powered hierarchical task decomposer.

    Takes a user's natural-language query and produces a validated TaskPlan
    containing sub-tasks with spatial/temporal constraints.
    """

    def __init__(self, settings=None):
        self._settings = settings or get_settings()
        self._client = OpenAI(
            api_key=self._settings.llm_api_key,
            base_url=self._settings.llm_base_url,
        )

    # ── public API ───────────────────────────────────────────────────────

    def decompose(self, query: str) -> TaskPlan:
        """Decompose *query* into a TaskPlan.

        Steps:
        1. Call the LLM to produce a JSON task plan.
        2. Parse & validate through Pydantic.
        3. Resolve spatial constraints via geocoding.
        """
        raw_json = self._call_llm(query)
        plan = self._parse_plan(raw_json)
        plan = self._resolve_spatial(plan)
        return plan

    # ── internals ────────────────────────────────────────────────────────

    def _call_llm(self, query: str) -> dict[str, Any]:
        """Send the decomposition request to the LLM and return parsed JSON."""
        user_message = USER_PROMPT_TEMPLATE.format(query=query)

        # Build request kwargs — Ollama supports json format but
        # some models may not, so we make response_format optional.
        kwargs: dict[str, Any] = dict(
            model=self._settings.llm_model,
            temperature=0.0,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
        )
        # response_format works with OpenAI and Ollama (>=0.5)
        kwargs["response_format"] = {"type": "json_object"}

        response = self._client.chat.completions.create(**kwargs)

        content = response.choices[0].message.content
        logger.debug("LLM raw response:\n%s", content)
        return json.loads(content)

    @staticmethod
    def _parse_plan(raw: dict[str, Any]) -> TaskPlan:
        """Validate the raw LLM JSON against the TaskPlan schema."""
        return TaskPlan.model_validate(raw)

    @staticmethod
    def _resolve_spatial(plan: TaskPlan) -> TaskPlan:
        """Geocode the top-level spatial constraint and propagate the bbox."""
        resolved = geocode_region(plan.spatial_constraint.region_name)
        plan.spatial_constraint = resolved

        # Propagate to sub-tasks that share the same region name
        for sub in plan.sub_tasks:
            if sub.spatial_constraint and sub.spatial_constraint.region_name:
                if sub.spatial_constraint.region_name == resolved.region_name:
                    sub.spatial_constraint = resolved

        return plan
