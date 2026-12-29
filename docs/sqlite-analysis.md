# SQLite analysis

Each request imports the bundled sales CSV into a fresh in-memory SQLite database. Fixed aggregate queries compute category totals, order counts and average order value. A separate reconciliation compares category counts/revenue and weighted average with the overall query. The result is deterministic and independent of model inference.
