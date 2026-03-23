<p align="center">
  <h1 align="center">🌍 Multi-Agent Earth Observation Retrieval</h1>
  <p align="center">
    <strong>Agentic Query Decomposition for Spatio-Temporal Information Retrieval</strong>
  </p>
  <p align="center">
    <a href="#quick-start">Quick Start</a> •
    <a href="#architecture">Architecture</a> •
    <a href="#how-it-works">How It Works</a> •
    <a href="#project-structure">Project Structure</a> •
    <a href="#configuration">Configuration</a> •
    <a href="#roadmap">Roadmap</a>
  </p>
</p>

---

## Overview

A **multi-agent system** that takes complex natural-language queries about Earth Observation (EO) data — such as *"Track urban growth in the Po Valley over 10 years"* — and automatically:

1. **Decomposes** the query into structured sub-tasks using an LLM (Planning Agent)
2. **Routes** each sub-task to the appropriate handler via a dependency-aware orchestrator
3. **Executes** retrieval and analysis tasks in parallel where possible
4. **Synthesises** the results into a unified response

The system is designed for spatio-temporal information retrieval over satellite imagery archives, supporting operations like urban growth detection, vegetation analysis (NDVI), change detection, and content-based image retrieval (CBIR).

## Key Features

- 🧠 **LLM-Powered Task Decomposition** — Automatically breaks complex queries into dependency-ordered sub-tasks with spatial and temporal constraints
- 🗺️ **Automatic Geocoding** — Resolves place names (e.g. "Po Valley") to bounding boxes via Nominatim/OpenStreetMap
- ⚡ **Parallel Execution** — Topological sorting groups independent tasks into waves that run concurrently via `asyncio`
- 🔌 **Pluggable Handlers** — A registry-based design lets you swap stub handlers for real EO connectors without changing the core pipeline
- 🏠 **Local-First LLM** — Defaults to [Ollama](https://ollama.com/) for fully local inference; also supports OpenAI API
- ✅ **Fully Tested** — 20 unit tests covering models, planning agent (mocked LLM), registry, and orchestrator

---

## Architecture

```
       "Track urban growth in the Po Valley over 10 years"
                            │
                            ▼
┌───────────────────────────────────────────────────────────────┐
│                    1. Planning Agent (LLM)                    │
│              Hierarchical Task Decomposition                  │
│  • Extracts spatial constraints (Po Valley → bbox)            │
│  • Slices temporal range (2015-2024 → year windows)           │
│  • Identifies operations (urban growth, change detection)     │
└───────────────────────────┬───────────────────────────────────┘
                            │  TaskPlan (JSON)
                            ▼
┌───────────────────────────────────────────────────────────────┐
│              2. Tool-Invocation Manager                       │
│              (Orchestrator + Registry)                        │
│  • Topological sort → parallel execution waves                │
│  • Routes sub-tasks to registered handlers                    │
│  • Collects results into PipelineResult                       │
└──────────┬────────────────┬────────────────┬──────────────────┘
           │                │                │
           ▼                ▼                ▼
  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
  │  Temporal    │  │  Temporal    │  │  Temporal    │
  │  Retrieval   │  │  Retrieval   │  │  Retrieval   │
  │  (2015-2017) │  │  (2018-2020) │  │  (2021-2024) │
  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
         │                │                │
         └────────────────┼────────────────┘
                          ▼
  ┌─────────────────────────────────────────────────────────────┐
  │              3. Execution Sub-Agents                        │
  │  Urban Growth (NDBI) · Vegetation (NDVI) · Change Detection │
  │  Content-Based Image Retrieval · Multi-Modal Retrieval       │
  └─────────────────────────┬───────────────────────────────────┘
                            ▼
                   [ Final Synthesis ]
              Aggregated Data & Insights → User
```

---

## How It Works

### Phase 1 — Planning Agent

The **Planning Agent** receives a natural-language query and calls an LLM with a carefully crafted system prompt. The LLM returns a structured JSON `TaskPlan` containing:

- **Spatial constraint** — region name resolved to a WGS-84 bounding box
- **Temporal range** — overall date range extracted from the query
- **Sub-tasks** — each with a type, description, temporal slice, operation, and dependency list

```json
{
  "query": "Track urban growth in the Po Valley over 10 years",
  "spatial_constraint": {
    "region_name": "Po Valley",
    "bounding_box": {"min_lon": 7.29, "min_lat": 44.04, "max_lon": 12.56, "max_lat": 45.85}
  },
  "temporal_range": {"start": "2015-01-01", "end": "2024-12-31"},
  "sub_tasks": [
    {"id": "retrieval_2015_2017", "type": "temporal_retrieval", "dependencies": []},
    {"id": "retrieval_2018_2020", "type": "temporal_retrieval", "dependencies": []},
    {"id": "urban_growth_analysis", "type": "urban_growth", "dependencies": ["retrieval_2015_2017", "retrieval_2018_2020"]},
    {"id": "final_synthesis", "type": "synthesis", "dependencies": ["urban_growth_analysis"]}
  ]
}
```

### Phase 2 — Tool-Invocation Manager

The **Orchestrator** reads the task plan, performs a topological sort to identify parallel execution waves, and dispatches each sub-task to the appropriate handler from the **Tool Registry**:

| Wave | Tasks | Parallelism |
|------|-------|-------------|
| 0 | `retrieval_2015_2017`, `retrieval_2018_2020` | ✅ Parallel |
| 1 | `urban_growth_analysis` | Sequential (depends on wave 0) |
| 2 | `final_synthesis` | Sequential (depends on wave 1) |

Handlers are pluggable — currently using stubs that return mock data, ready to be replaced with real EO API connectors and analysis modules.

---

## Quick Start

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com/) running locally (or an OpenAI API key)

### Setup

```bash
# Clone the repository
git clone https://github.com/PirMustafa/multi-agent-eo-retrieval.git
cd multi-agent-eo-retrieval

# Create and activate virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env if needed (defaults to Ollama with llama3.1)
```

### Pull an Ollama model (if using Ollama)

```bash
ollama pull llama3.1
ollama serve   # if not already running
```

### Run

```bash
# Default demo query
python -m src

# Custom query
python -m src "Track urban growth in the Po Valley over 10 years"

# Verbose logging
python -m src -v "Monitor deforestation in the Amazon over 5 years"
```

### Run Tests

```bash
python -m pytest tests/ -v
```

---

## Project Structure

```
multi-agent-eo-retrieval/
├── .env.example                 # Environment config template
├── .gitignore
├── README.md
├── requirements.txt
│
├── src/
│   ├── __init__.py
│   ├── __main__.py              # python -m src entrypoint
│   ├── main.py                  # CLI + async pipeline runner
│   │
│   ├── common/                  # Shared infrastructure
│   │   ├── config.py            # Settings from .env (Ollama/OpenAI)
│   │   ├── geocoding.py         # Place name → bounding box (Nominatim)
│   │   └── models.py            # All Pydantic schemas:
│   │                            #   SubTask, TaskPlan, SubTaskResult,
│   │                            #   PipelineResult, BoundingBox, etc.
│   │
│   ├── planning_agent/          # PHASE 1 — The Brain
│   │   ├── planner.py           # PlanningAgent: query → TaskPlan
│   │   └── prompts.py           # System/user prompt templates
│   │
│   ├── tool_invocation/         # PHASE 2 — The Router
│   │   ├── base_handler.py      # Abstract BaseHandler interface
│   │   ├── registry.py          # ToolRegistry: type → handler mapping
│   │   ├── orchestrator.py      # Orchestrator: topo-sort + parallel dispatch
│   │   ├── stub_handlers.py     # Mock handlers (temporal, urban, vegetation,
│   │   │                        #   change detection, synthesis)
│   │   └── defaults.py          # Factory: build pre-loaded registry
│   │
│   ├── temporal_retrieval/      # PHASE 3 — placeholder for EO API connectors
│   ├── execution_agents/        # PHASE 4 — placeholder for analysis agents
│   └── synthesis/               # PHASE 5 — placeholder for report generation
│
└── tests/
    ├── test_models.py           # 7 tests — Pydantic schema validation
    ├── test_planning_agent.py   # 6 tests — LLM decomposition (mocked)
    └── test_tool_invocation.py  # 7 tests — registry + orchestrator
```

---

## Configuration

All configuration is via environment variables (`.env` file):

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `ollama` | `"ollama"` for local or `"openai"` for cloud |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434/v1` | Ollama API endpoint |
| `OLLAMA_MODEL` | `llama3.1` | Model name in Ollama |
| `OPENAI_API_KEY` | *(empty)* | Required when `LLM_PROVIDER=openai` |
| `OPENAI_MODEL` | `gpt-4o` | OpenAI model name |
| `GEOCODING_USER_AGENT` | `agentic-query-decomposition-ir` | User-agent for Nominatim |

---

## Supported Sub-Task Types

| Type | Description | Status |
|------|-------------|--------|
| `temporal_retrieval` | Fetch satellite imagery for a region + time window | 🔶 Stub |
| `urban_growth` | Compute NDBI / classify urban expansion | 🔶 Stub |
| `vegetation_analysis` | Compute NDVI across time slices | 🔶 Stub |
| `change_detection` | Image differencing / land-use change | 🔶 Stub |
| `content_based_image_retrieval` | Find visually similar patches | 📋 Planned |
| `multi_modal_retrieval` | Text-to-image EO retrieval (CLIP) | 📋 Planned |
| `synthesis` | Aggregate results into summary report | 🔶 Stub |

---

## Roadmap

- [x] **Phase 1** — Planning Agent (LLM-based query decomposition)
- [x] **Phase 2** — Tool-Invocation Manager (registry + orchestrator)
- [ ] **Phase 3** — Temporal Retrieval Modules (Sentinel Hub / Google Earth Engine / NASA Earthdata)
- [ ] **Phase 4** — Execution Sub-Agents (NDBI, NDVI, change detection, CBIR)
- [ ] **Phase 5** — Synthesis & Visualization (maps, time-series, LLM narrative)
- [ ] **Phase 6** — Evaluation & Documentation

---

## License

This project is part of academic research. See [LICENSE](LICENSE) for details.

---

<p align="center">
  Built with 🐍 Python · 🦙 Ollama · 🌍 OpenStreetMap
</p>
