# ResearchPilot — Autonomous AI Research Agent

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136%2B-009688.svg)](https://fastapi.tiangolo.com)
[![Claude Agent SDK](https://img.shields.io/badge/Claude%20Agent%20SDK-Enabled-violet.svg)](https://anthropic.com)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

## 1. Project Overview
**ResearchPilot** is an autonomous AI Research Agent built using the **Claude Agent SDK** architecture. It demonstrates how modern agentic systems can independently gather research context, analyze structured datasets via SQLite, delegate specialized tasks to sub-agents, enforce strict security permissions (RBAC), and safely edit project code with Git reversibility.

---

## 2. Why This Project Exists
Rather than relying on basic single-prompt LLM wrappers or fake simulations, ResearchPilot demonstrates the full suite of production agentic engineering concepts taught in advanced agent workshops:
- Multi-agent context isolation (preventing context pollution).
- Progressive skill disclosure (loading instructions on demand).
- Deterministic data analysis (using actual SQLite queries instead of LLM mental math).
- Security boundaries (RBAC filters blocking dangerous terminal operations).
- Git-based code modification reversibility with automated test verification.

---

## 3. Key Features
- **Claude Agent SDK Integration**: Real agent harness driving multi-agent delegation.
- **Gather → Action → Verify Loop**: Explicit three-stage execution pipeline.
- **Specialized Sub-Agents**: Research Agent, Data Analyst Agent, and Verification Agent.
- **SQLite Analytical Engine**: Automates CSV import and runs aggregate ANSI SQL (`SUM`, `AVG`, `COUNT`, `GROUP BY`).
- **Progressive Skill System**: On-demand context loading from `skills/<skill_name>/SKILL.md`.
- **RBAC Security Boundaries**: READER, BUILDER, ADMIN tiers with command regex sanitization.
- **Git Reversibility**: Automatic snapshot/stash creation before file editing with rollback on verification failure.
- **Modern Web UI**: Interactive dashboard with real-time agent progress stepper, report viewer, sub-agent tabs, and pre-built demo runners.

---

## 4. Architecture Diagram

```
User Query (UI / API)
        │
        ▼
   FastAPI Web Server (app/main.py & app/api/routes.py)
        │
        ▼
   Claude Agent Harness (app/agents/claude_harness.py)
        │
  ┌─────┴──────────────────────────┐
  │   Gather -> Action -> Verify   │
  └─────┬──────────────────────────┘
        │
  ┌─────┼──────────────────────────┬──────────────────────────┐
  ▼     ▼                          ▼                          ▼
Skills Registry           Sub-Agent Orchestrator       Agent Tools            RBAC & Security
(app/skills/)             (app/agents/sub_agents.py)   (app/tools/tools.py)   (app/security/rbac.py)
 ├── research/             ├── Research Agent           ├── read_file          ├── READER / BUILDER / ADMIN
 ├── data_analysis/        ├── Data Analyst Agent       ├── analyze_csv        ├── Command Sanitizer
 ├── verification/         └── Verification Agent       ├── query_sqlite       └── Git Reversibility
 └── reporting/                                         └── verify_output          (app/services/git_reversibility.py)
```

---

## 5. Claude Agent SDK Explanation
ResearchPilot uses the **Claude Agent SDK** to orchestrate tool selection, sub-agent spawning, and step-by-step execution. When an `ANTHROPIC_API_KEY` is provided, the harness connects directly to Claude models. If unconfigured, ResearchPilot seamlessly runs in an autonomous local driver mode so all features, tests, and UI demos remain fully functional.

---

## 6. The Agent Loop (Gather → Action → Verify)
- **Gather**: Collects user intent, target file paths, and environment context.
- **Action**: Loads progressive skill guidelines, delegates to sub-agents, and runs SQL/tool commands.
- **Verify**: Audit findings, checks numerical constraints, and verifies logical consistency before compiling reports.

---

## 7. Sub-Agent Architecture
To prevent context pollution, raw search outputs and raw CSV data are processed by dedicated sub-agents:
1. **Research Agent**: Synthesizes technical domain findings.
2. **Data Analyst Agent**: Ingests CSV into SQLite and executes aggregate SQL queries.
3. **Verification Agent**: Validates logical integrity and numerical correctness.

---

## 8. Skills Architecture (Progressive Context Disclosure)
Instead of placing all domain rules into a single monolithic prompt, skills are modularly loaded from disk:
- `skills/research/SKILL.md`
- `skills/data_analysis/SKILL.md`
- `skills/verification/SKILL.md`
- `skills/reporting/SKILL.md`

---

## 9. SQLite Analytical Workflow
ResearchPilot converts structured CSV files into an in-memory SQLite table (`sales`). The Data Analyst Agent executes real SQL queries:
```sql
SELECT category, COUNT(order_id), SUM(total_revenue), AVG(total_revenue)
FROM sales
GROUP BY category
ORDER BY SUM(total_revenue) DESC;
```

---

## 10. Security Model (RBAC)
- **READER**: File read & dataset analysis only. Terminal execution blocked.
- **BUILDER**: Full read/analyze capabilities + checkpointed code editing and approved command execution.
- **ADMIN**: Administrative configuration operations.
- **Command Sanitizer**: Blocks `rm -rf`, disk format commands, and credential extraction.

---

## 11. Git Reversibility
Before modifying source code, ResearchPilot creates a Git checkpoint. If syntax checks or tests fail post-edit, `git checkout HEAD -- <file>` automatically restores the original file.

---

## 12. Installation
```bash
git clone https://github.com/your-username/researchpilot.git
cd researchpilot
python -m pip install -r requirements.txt
```

---

## 13. Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Edit `.env`:
```env
ANTHROPIC_API_KEY=your_key_here
PORT=8000
```

---

## 14. How to Run
Start the FastAPI server:
```bash
python -m uvicorn app.main:app --port 8000 --reload
```
Open your browser to: `http://localhost:8000`

---

## 15. How to Test
Run the automated test suite with pytest:
```bash
pytest -v
```

---

## 16. Demo Scenarios
1. **Demo 1 — RAG Architecture Research**: Compares Vector DBs, Hybrid Search, and Knowledge Graphs.
2. **Demo 2 — CSV/SQLite Analysis**: Auto-ingests `data/sample_sales.csv` into SQLite and calculates top category revenue and AOV.
3. **Demo 3 — Safe Code Modification**: Demonstrates Git checkpointing, code editing, and verification rollback protection.

---

## 17. Screenshots & UI Showcase

### 🎥 Live Dashboard Walkthrough
![ResearchPilot Live Demo](screenshots/researchpilot_demo.gif)

### 📸 Component Snapshots
| Dashboard Overview & Status | Autonomous Execution Stepper |
|:---:|:---:|
| ![Dashboard Overview](screenshots/01_dashboard_overview.png) | ![Execution Stepper](screenshots/02_execution_stepper.png) |

| Sub-Agent Findings (Research & SQLite) | Automated Verification Audit |
|:---:|:---:|
| ![Sub-Agents Findings](screenshots/04_subagents_findings.png) | ![Verification Audit](screenshots/05_verification_audit.png) |

| Executive Research Report | SQLite Aggregate Data Analysis |
|:---:|:---:|
| ![Executive Report](screenshots/03_executive_report.png) | ![SQLite Analysis](screenshots/06_sqlite_data_analysis.png) |

---

## 18. Known Limitations
- SQLite analysis currently supports single CSV table imports per run.
- Git reversibility requires `git` executable installed on the host system.

---

## 19. Future Improvements
- Multi-table SQL join capabilities for complex relational schemas.
- Streaming WebSockets UI updates for live token generation.

---

## 20. LinkedIn Showcase Description
**Headline**: Built ResearchPilot: Autonomous AI Research Agent with Claude Agent SDK & SQLite Analytics!
**Summary**: Excited to share ResearchPilot, an autonomous agentic framework demonstrating multi-agent delegation, progressive skill loading, SQLite aggregate data analysis, RBAC security, and Git code reversibility.
**Tech Stack**: Python 3.11+, Claude Agent SDK, FastAPI, SQLite, Pydantic, pytest, Git.
