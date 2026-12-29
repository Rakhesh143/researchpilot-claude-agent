# ResearchPilot — Gemini / Claude SDK Research Workbench

ResearchPilot is a Python/FastAPI portfolio project that combines real, isolated Gemini Gen AI SDK or Claude Agent SDK research and review sessions with deterministic SQLite analysis. The workbench is intentionally local, not a multi-tenant production service.

> **Verification status:** On 29 December 2026, all 19 automated tests and the actual Gemini public-reference workflow passed in [GitHub Actions](https://github.com/Rakhesh143/researchpilot-claude-agent/actions/runs/52492474986). The live smoke test verified model-driven tool selection, actual reference lookup, structured synthesis, and a separate verification call. Other automated tests mock network responses; a live Claude call has not been verified. The offline sample uses real SQL, not simulated LLM answers.

## Architecture

```text
Browser / FastAPI request
         |
    Validate input
         |
         +-- Explicit offline sample mode --> SQLite --> reconcile totals --> report
         |
         +-- Live mode
               |
               +-- Optional local sample analysis (real SQL aggregates)
               |
               +-- Research stage: isolated model SDK call
               |   Gemini: callable reference lookup or sample metrics
               |   Claude: WebSearch for public research
               |   Load research skill; return typed findings and cited evidence
               |
               +-- Verification stage: separate model SDK context
               |   Separate context, no tools; audit the findings and data
               |
               +-- Deterministic checks + report + stage trace
```

### What makes this agentic

- **Tool use:** Gemini calls a strict local reference lookup or SQLite sample-metrics tool, then gets its actual result for structured synthesis. The reference notes are intentionally limited to bundled technical sources, not live web search. Claude optionally uses WebSearch. The verification stage receives separate context with no tools.
- **Structured results:** Pydantic/JSON Schema defines research findings, sources, recommendations and verification issues. Invalid or missing SDK results fail clearly.
- **Context isolation:** Gemini stages send separate stateless SDK requests; Claude stages use fresh temporary working directories without inherited project settings, other sessions or local MCP servers. Only relevant skill guidance, topic and bounded aggregate context are passed.
- **Verification:** Numerical reconciliation checks group counts, revenue totals and weighted average against the SQLite overall result. A distinct model call flags unsupported claims and contradictions. Gemini citations must match returned references; URL syntax is checked for both providers. Source accuracy is **not** independently guaranteed.
- **Cost and reliability:** Gemini uses two model calls for research and one for verification, explicit output-token bounds and a 120-second stage timeout. On HTTP 429 it retries once on the same key, then returns a clear quota error. A backup key is used only for a key-specific credential failure, not for bypassing project quota. Claude: up to eight SDK turns for research, three for verification, 120-second timeout and a $0.25 SDK budget target per stage. A failed request does not silently fall back to fabricated output. Actual stage calls/turns, tokens or cost metadata and observed tools are exposed in the API trace.
- **Safe design:** No live agent shell, arbitrary file reads/edits or broad MCP configuration. A separate, explicitly requested disposable Git demo illustrates syntax validation and rollback without changing the original repository.

## Run locally

Python 3.11+ and Git are required. Install the packages:

```bash
git clone https://github.com/Rakhesh143/researchpilot-claude-agent.git
cd researchpilot-claude-agent
python -m venv .venv
# Activate .venv for your OS, then:
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then add your key(s) locally:

```env
GEMINI_API_KEY=
GEMINI_API_KEY_BACKUP=
GEMINI_MODEL=gemini-3.5-flash-lite
ANTHROPIC_API_KEY=
```

Gemini is the default provider. Google Search grounding is deliberately disabled on the Gemini path since the current free tier does not include it. No paid feature is enabled by the code. A model may still be unavailable or limited on an individual free-tier project; configure a supported model from your Google AI Studio account. The model stages consume ordinary Gemini quota. Two keys are optional: quotas are project-level and there is no rotation to evade them. Never commit real keys; use only public/non-sensitive inputs because free-tier requests may be used by the provider to improve its products. The offline demos need no key.

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000>. The visual dashboard has:

1. **Live RAG research:** Default Gemini requests a local evidence tool then synthesizes from its returned notes; a separate model call reviews the result. Choose Claude for live WebSearch if configured.
2. **Offline CSV & SQLite:** Analyzes bundled, illustrative sales data and reconciles actual SQL results, without contacting a model.
3. **Safe Git edit demo:** Uses a disposable Git repository; compilation checks syntax only and restores the baseline if invalid. No submitted Python is executed.

## API

- `GET /api/status` — check SDK installation and key configuration; never returns the key.
- `POST /api/research` — `{"topic":"Compare hybrid search and vector retrieval","mode":"live","provider":"gemini"}`
- `POST /api/research` — `{"topic":"Summarize sample revenue","mode":"sample"}`
- To include sample data in a live research run, set `"include_sample_data": true`.
- `POST /api/analyze-csv` — bundled sample dataset only.
- `POST /api/safe-edit` — isolated demo target only; not an arbitrary file editor.

A missing API key gives 503, Gemini quota exhaustion gives 429, and failed/invalid SDK execution gives 502. A successful report may still contain a **FLAGGED** verification verdict.

## Secure CI smoke test

Repository Actions secrets named `GEMINI_API_KEY` and optionally `GEMINI_API_KEY_BACKUP` can be configured privately. An explicitly requested feature-branch push with `[live-smoke]` in the commit message runs one bounded public-reference demonstration; ordinary builds and pull requests receive no secrets. It reports only pass/fail, calls and token counts. Remove the secrets after testing if no longer needed.

## Tests and limitations

```bash
python -m pytest -q
```

Tests cover the API, missing-key behavior, SDK options and structured output, independent verification, erroneous source references, deterministic data reconciliation, traversal rejection, and disposable Git rollback. The live Gemini smoke test passed using encrypted repository credentials; live Claude testing remains optional and unverified. A complete model-based factual audit and full production authentication/authorization are future work.

This project is for local use. The role selector is a policy **demo**, not authentication. Do not expose the service publicly without adding proper identity, rate limiting, quotas and deployment isolation. Model-generated content and retrieved pages are untrusted; no arbitrary model-generated code is executed.

## Implementation links

- [Real Gemini SDK adapter and bounded function calls](app/agents/gemini_runner.py)
- [Optional Claude SDK adapter](app/agents/sdk_runner.py)
- [Evidence and independent verification stages](app/agents/sub_agents.py)
- [Orchestration and numerical reconciliation](app/agents/claude_harness.py)
- [Deterministic SQLite analysis](app/services/sqlite_service.py)
- [Automated tests](tests/test_app.py)
- [Gemini API docs](https://ai.google.dev/gemini-api/docs/function-calling) and [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- [Anthropic's official Agent SDK cookbook](https://platform.claude.com/cookbook/claude-agent-sdk-00-the-one-liner-research-agent)

The original dashboard screenshots are historical illustrations from the earlier prototype; they are not evidence of a live Claude call. This upgrade was implemented with AI coding assistance; technical claims are limited to the checked-in code and documented tests.
