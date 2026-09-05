# ResearchPilot Demo Guide

Follow these steps to demonstrate the 3 core features of ResearchPilot.

## Demo 1: Autonomous RAG Architecture Research
1. Open the UI at `http://localhost:8000`.
2. Click **DEMO 1 — RAG Architecture Research** (or type "Explain the main differences between vector databases, hybrid search, and knowledge graphs for RAG systems").
3. Click **Run Research Pilot**.
4. Observe real-time execution steps, Sub-Agent Delegation, Verification checks, and the synthesized Markdown Executive Report.

## Demo 2: CSV Upload & SQLite Data Analysis
1. Click **DEMO 2 — CSV & SQLite Data Analysis**.
2. Click **Run Research Pilot**.
3. Observe how the Data Analyst Agent auto-imports `data/sample_sales.csv` into SQLite memory, executes `SUM`, `AVG`, `GROUP BY` SQL queries, and answers which product category generated the highest revenue and its Average Order Value (AOV).

## Demo 3: Safe Code Modification with Git Rollback
1. Click **DEMO 3 — Safe Code Modification**.
2. Observe the automated creation of a Git checkpoint, file modification attempt, verification execution, and automatic rollback protection.
