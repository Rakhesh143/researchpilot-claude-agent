# The Gather → Action → Verify Loop

ResearchPilot implements an explicit conceptual loop to ensure reliable, high-confidence agent execution.

## 1. GATHER
- **Input Parsing**: Deconstructs user intent, RBAC role parameters, and prompt specifications.
- **Context Collection**: Inspects workspace files, available datasets (`data/sample_sales.csv`), and environment capabilities.

## 2. ACTION
- **Progressive Skill Loading**: Fetches domain-specific instructions (`skills/research/SKILL.md`, `skills/data_analysis/SKILL.md`) dynamically.
- **Sub-Agent Delegation**: Launches specialized agents (Research Agent, Data Analyst Agent) to gather domain evidence and run SQLite queries without polluting the main harness context.
- **Tool Invocation**: Invokes path-validated tools (`read_file`, `analyze_csv`, `query_sqlite`).

## 3. VERIFY
- **Structural Integrity**: Confirms findings are non-empty and formatted correctly.
- **Numerical Sanity**: Validates SQL aggregates (`SUM`, `AVG`) against expected non-negative constraints.
- **Contradiction Detection**: Checks for logical discrepancies before finalizing the report.
