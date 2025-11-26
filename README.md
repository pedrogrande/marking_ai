# agno_assignment_marking

A lightweight Python workspace for running agent-driven marking and grading workflows. It includes standalone agents, multi-step workflows, and marking applications that generate feedback and reports.

## Overview
 
- Core entry points:
  - `marking_app/main.py`: Launches the marking app workflows and agents
  - `agno_assistant.py`: Single Agno agent with a local knowledge base
  - `sequence_of_functions_and_agents.py`: Multi-step workflow orchestrating helpers + agents
  - Other demos: `marking_app.py`, `marking_app-openai.py`, `assignment_review_workflow.py`, `moderated_grading_workflow.py`
- Data paths:
  - Vector knowledge: `tmp/lancedb/agno_assist_knowledge`
  - Agent/workflow state: `tmp/agents.db`, `tmp/workflow.db`

## Prerequisites
 
- macOS with `zsh` (default shell)
- Python 3.10+ recommended
- OpenAI API key for model access
  - Set `OPENAI_API_KEY` in your environment

## Installation
 
Use the project virtual environment under `.venvs/agno`.

```zsh
# From repo root
python3 -m venv .venvs/agno
source .venvs/agno/bin/activate

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt  # if present
# If requirements.txt is not present, install the core libs explicitly:
pip install agno duckduckgo-search lancedb sqlite-utils textwrap3
# For OpenAI-backed models
pip install openai
```

Notes:
 
- Keep the working directory at the repo root when running scripts so relative paths resolve correctly.
- If you add large downloads, they will be stored under `tmp/` and should remain untracked by git.

## Environment Setup
 
Export required credentials and optional settings.

```zsh
# Required
export OPENAI_API_KEY="<your_key>"

# Optional: customize data paths
export AGNO_LANCEDB_PATH="tmp/lancedb/agno_assist_knowledge"
export AGNO_AGENTS_DB="tmp/agents.db"
export AGNO_WORKFLOW_DB="tmp/workflow.db"
```

## Running Scripts
 
Activate the venv first.

```zsh
source .venvs/agno/bin/activate
```

### Marking App
 
Run the main marking application.
This will ingest context and student submissions, then generate marking reports.
python marking_app.py ["Assignment Name"] ["Course Code"] ["./path/to/context"] ["./path/to/student_submissions"] --strictness [undergrad|postgrad] --model_provider [openai|other]

```zsh
python main.py "Dapp Analysis" "BAFI3236" "./example/context" "./example/student_submissions" --strictness undergrad --model_provider openai

```

Summarizer agent:
This will summarize marking reports in a given directory and output to a markdown file.
python summarizer_app.py [./marking_reports] [./report.md]

```zsh
python summarizer_app.py ./marking_reports ./report.md
```

### Standalone Agent
 
Run the Agno-powered assistant with its knowledge base.

```zsh
python agno_assistant.py
```

### Workflow Demo (Functions + Agents)
 
Run the multi-step workflow combining helpers and a team of agents.

```zsh
python sequence_of_functions_and_agents.py
```

### Grading/Review Workflows
 
Run specific workflows:

```zsh
python assignment_review_workflow.py
python moderated_grading_workflow.py
```

## Data & Assignments
 
- Assignment assets live under `assignments/` and `marking_app/assignments/`.
- Treat assignment files as read-only unless you update scripts expecting those paths.

## Troubleshooting
 
- Missing API key: ensure `OPENAI_API_KEY` is set before running.
- DB/Vector store errors: verify `tmp/agents.db`, `tmp/workflow.db`, and `tmp/lancedb/` are writable.
- Repeated knowledge ingestion: keep ingestion calls inside `asyncio.run(...)` or guard with `if __name__ == "__main__"`.
- Virtual environment not active: check your shell prompt for `(.venvs/agno)` and rerun `source .venvs/agno/bin/activate`.

## Tips
 
- Agents should be constructed with explicit `name`, `model` IDs (e.g., `gpt-5-mini`), and optional `tools=[...]`.
- When expanding prompts, use `textwrap.dedent` and tag markers like `<topic>` for consistency.
- Add new tools by appending to an agent’s `tools=[...]` list; avoid mutating tools inside workflow steps.
- For tests, mock external HTTP calls and point LanceDB/SQLite to throwaway paths under `tmp/`.

## Quick Start
 
```zsh
# 1) Create venv and install deps
python3 -m venv .venvs/agno
source .venvs/agno/bin/activate
python -m pip install --upgrade pip

# Install from requirements
pip install -r requirements.txt

# 2) Export your API key
export OPENAI_API_KEY="<your_key>"

# 3) Check your setup
python scripts/check_setup.py

# 4) Run a script
python marking_app/main.py
```

## FAQ
 
- Q: Which model powers the agents?
  - A: The app references OpenAI chat and embedding models (e.g., `gpt-5-mini`, `text-embedding-3-small`). Ensure your API key has access.
- Q: Where does data persist?
  - A: Vector knowledge in `tmp/lancedb/agno_assist_knowledge`, agent/workflow state in `tmp/agents.db` and `tmp/workflow.db`.
- Q: Can I change paths?
  - A: Yes; thread new paths via constructor args or environment variables, keeping relative resolution consistent.
