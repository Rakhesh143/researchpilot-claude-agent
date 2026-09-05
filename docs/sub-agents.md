# Sub-Agent Architecture & Context Isolation

To prevent context pollution in the main agent harness, ResearchPilot employs 3 specialized sub-agents:

1. **Research Agent**:
   - Focus: Deep research, architectural comparison (e.g., Vector DB vs Hybrid Search vs Knowledge Graphs).
   - Output: Structured findings, evidence, limitations.

2. **Data Analyst Agent**:
   - Focus: Ingesting raw CSV data into SQLite, inspecting schemas, generating and executing SQL queries.
   - Output: Exact numerical metrics, category breakdowns, AOV calculations.

3. **Verification Agent**:
   - Focus: Logic verification, mathematical checks, contradiction detection.
   - Output: Verification pass/fail status and audit checklist.
