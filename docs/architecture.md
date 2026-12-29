# Architecture

FastAPI validates the request and invokes the harness. The live research stage and verification stage use separate, bounded Gemini Gen AI SDK calls or optional Claude Agent SDK sessions. The first uses a restricted local reference/SQLite tool for Gemini, or WebSearch for Claude; the second receives only the structured draft/optional sample metrics and cannot use tools. The local sample route calculates SQL aggregates in a request-local database, then reconciles counts and totals without an LLM.

The API returns structured findings, limitations, verification verdict, actual stage traces and a plaintext Markdown report. Offline sample results are clearly labeled. An SDK failure never generates a synthetic success report.
