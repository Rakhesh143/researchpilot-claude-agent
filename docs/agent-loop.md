# Gather → Action → Verify

1. Validate the topic. If requested, compute sample data aggregates locally.
2. Load research skill guidance; execute a bounded real Claude Agent SDK query with structured output. Web research requires observed WebSearch use.
3. Create a fresh verification session using its own skill and no tools. Review the draft, evidence and limitations, detect inconsistencies, and validate citation URL syntax.
4. Reconcile deterministic SQLite metrics where present. Assemble the report and expose per-stage turns, usage cost metadata, and tool names.
5. Flag failed verification explicitly; missing credentials or failed SDK execution return an error rather than invented results.
