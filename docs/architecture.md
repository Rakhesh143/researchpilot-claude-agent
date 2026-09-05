# ResearchPilot System Architecture

## Overview
ResearchPilot is designed around a modular, multi-tier agent architecture built on top of the **Claude Agent SDK**.

```
User Input (UI / API)
        │
        ▼
   FastAPI Server (app/main.py & app/api/routes.py)
        │
        ▼
   Claude Agent Harness (app/agents/claude_harness.py)
        │
   ┌────┴───────────────────────────┐
   │  Gather -> Action -> Verify     │
   └────┬───────────────────────────┘
        │
   ┌────┼───────────────────────────┬───────────────────────────┐
   ▼    ▼                           ▼                           ▼
Skills Registry            Sub-Agent Orchestrator        Agent Tools             RBAC & Security
(app/skills/)              (app/agents/sub_agents.py)    (app/tools/tools.py)    (app/security/rbac.py)
 ├── research/SKILL.md      ├── Research Agent            ├── read_file           ├── READER / BUILDER / ADMIN
 ├── data_analysis/         ├── Data Analyst Agent        ├── list_files          ├── Command Sanitizer
 ├── verification/          └── Verification Agent        ├── analyze_csv         └── Git Reversibility
 └── reporting/                                           ├── query_sqlite            (app/services/git_reversibility.py)
                                                          └── verify_output
```

## Key Components
1. **Agent Harness**: Manages state, prompt structure, and step execution.
2. **Sub-Agent Delegation**: Prevents context pollution by isolating raw research outputs and CSV queries inside dedicated sub-agent contexts.
3. **Progressive Context Disclosure**: Loads skill guidelines dynamically when required instead of crowding system prompts.
4. **SQLite Analytical Engine**: Imports CSV datasets on the fly and executes SQL queries (`SUM`, `AVG`, `COUNT`, `GROUP BY`).
5. **RBAC & Security Layer**: Restricts capabilities according to permission levels and blocks destructive command patterns.
6. **Git Reversibility**: Creates checkpoints prior to automated file modifications and rolls back if verification fails.
