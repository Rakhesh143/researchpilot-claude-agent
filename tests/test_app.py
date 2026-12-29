import asyncio
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.api import routes
from app.agents.sdk_runner import ClaudeRunner, AgentRun, AgentExecutionError
from app.agents.sub_agents import ResearchDraft, ReviewDraft, Source
from app.agents.claude_harness import ClaudeAgentHarness
from app.models.schemas import ResearchRequest
from app.services.sqlite_service import SQLiteDataService

client = TestClient(app)
ROOT = Path(__file__).resolve().parents[1]


class FakeRunner:
    """Only for tests: exercises orchestration without spending API credit."""
    def __init__(self, issue=False, bad_source=False):
        self.calls = []
        self.issue = issue
        self.bad_source = bad_source

    async def run(self, prompt, schema, *, web_search=False, sample_metrics=None):
        self.calls.append((prompt, schema, web_search))
        if schema is ResearchDraft:
            payload = ResearchDraft(findings=["SQLite supports aggregate functions."],
                sources=[Source(url="not-a-url" if self.bad_source else "https://sqlite.org/lang_aggfunc.html",
                                title="SQLite aggregate functions", supports="Aggregate functions")],
                limitations=["Scope limited to documented functions."], recommendation="Use aggregate SQL.")
            return AgentRun(payload, 2, 0.01, ("WebSearch",) if web_search else ())
        return AgentRun(ReviewDraft(passed=not self.issue,
                                   issues=["Unsupported number"] if self.issue else [],
                                   summary="Review result"), 1, 0.002, ())


def test_status():
    data = client.get("/api/status").json()
    assert data["status"] == "operational"
    assert {"api_configured", "agent_sdk_available", "sqlite_available"} <= data.keys()


def test_live_missing_key_does_not_simulate(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(routes, "harness", ClaudeAgentHarness())
    result = client.post("/api/research", json={"topic": "RAG systems", "provider":"claude"})
    assert result.status_code == 503
    assert "ANTHROPIC_API_KEY" in result.json()["detail"]


def test_sample_offline_real_data(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    fake = FakeRunner()
    monkeypatch.setattr(routes, "harness", ClaudeAgentHarness(runner=fake))
    result = client.post("/api/research", json={"topic": "Demo", "mode": "sample"})
    assert result.status_code == 200
    data = result.json()
    assert data["mode"] == "sample"
    assert data["report"]["verification_result"]["passed"]
    assert data["report"]["quantitative_analysis"]["category_revenue"] > 0
    assert "no LLM" in data["report"]["raw_markdown"]
    assert data["agent_trace"] == [] and fake.calls == []


def test_live_separate_research_review(monkeypatch):
    fake = FakeRunner()
    monkeypatch.setattr(routes, "harness", ClaudeAgentHarness(runner=fake))
    result = client.post("/api/research", json={"topic": "SQLite aggregates"})
    assert result.status_code == 200
    data = result.json()
    assert data["mode"] == "live"
    assert data["report"]["verification_result"]["passed"]
    assert [x[1] for x in fake.calls] == [ResearchDraft, ReviewDraft]
    assert fake.calls[0][2] and not fake.calls[1][2]
    assert len(data["agent_trace"]) == 2
    assert data["report"]["sources_used"] == ["https://sqlite.org/lang_aggfunc.html"]


@pytest.mark.parametrize("kwargs", [{"issue": True}, {"bad_source": True}])
def test_failed_verification_is_visible(monkeypatch, kwargs):
    monkeypatch.setattr(routes, "harness", ClaudeAgentHarness(runner=FakeRunner(**kwargs)))
    data = client.post("/api/research", json={"topic": "Review"}).json()
    assert not data["report"]["verification_result"]["passed"]
    assert "FLAGGED" in data["report"]["raw_markdown"]
    assert "Review the flagged issues" in data["report"]["final_recommendation"]


def test_sqlite_isolation_and_reconciliation():
    s = SQLiteDataService()
    first = s.run_sales_analysis(str(ROOT / "data/sample_sales.csv"))
    second = s.run_sales_analysis(str(ROOT / "data/sample_sales.csv"))
    assert first == second
    assert ClaudeAgentHarness._verify_metrics(first)["passed"]
    first["overall_summary"]["rows"][0][1] += 500
    assert not ClaudeAgentHarness._verify_metrics(first)["passed"]


def test_csv_endpoint_rejects_other_paths():
    assert client.post("/api/analyze-csv", json={"file_path": "../../etc/passwd"}).status_code == 403
    assert client.post("/api/analyze-csv", json={}).status_code == 200


def test_local_git_demo_never_changes_original():
    target = ROOT / "data/demo_target.py"
    before = target.read_bytes()
    payload = {"target_file": "data/demo_target.py", "modification_description": "demo",
               "new_content": "def f():\n    return 1\n", "role": "BUILDER"}
    valid = client.post("/api/safe-edit", json=payload)
    assert valid.status_code == 200 and valid.json()["action"] == "kept_in_demo"
    payload["new_content"] = "def broken("
    invalid = client.post("/api/safe-edit", json=payload)
    assert invalid.json()["action"] == "rolled_back"
    assert target.read_bytes() == before
    payload["target_file"] = "../.env"
    assert client.post("/api/safe-edit", json=payload).status_code == 403
    payload.update(target_file="data/demo_target.py", role="READER")
    assert client.post("/api/safe-edit", json=payload).status_code == 403


def test_actual_sdk_contract_and_tool_allowlist(monkeypatch):
    import claude_agent_sdk as sdk
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-placeholder-not-real")
    async def fake_query(*, prompt, options):
        assert options.tools == ["WebSearch"]
        assert options.allowed_tools == ["WebSearch"]
        assert options.strict_mcp_config and not options.setting_sources
        assert options.max_budget_usd <= 0.25 and options.max_turns == 8
        assert "Bash" in options.disallowed_tools
        assert options.output_format["type"] == "json_schema"
        yield sdk.AssistantMessage(content=[sdk.ToolUseBlock(id="x", name="WebSearch",
                                    input={"query":"SQLite"})], model="fake-test")
        yield sdk.ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1,
            is_error=False, num_turns=2, session_id="fake", total_cost_usd=0.01,
            structured_output={"findings":["SQLite aggregates"], "sources":[],
                               "limitations":[], "recommendation":"Test"})
    monkeypatch.setattr(sdk, "query", fake_query)
    run = asyncio.run(ClaudeRunner().run("Test", ResearchDraft, web_search=True))
    assert run.turns == 2 and run.tools == ("WebSearch",)
    assert run.payload.findings == ["SQLite aggregates"]


def test_sdk_failure_not_reported_success(monkeypatch):
    import claude_agent_sdk as sdk
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-placeholder-not-real")
    async def fake_query(**kwargs):
        yield sdk.ResultMessage(subtype="error_max_turns", duration_ms=1, duration_api_ms=1,
                                is_error=True, num_turns=8, session_id="fake")
    monkeypatch.setattr(sdk, "query", fake_query)
    with pytest.raises(AgentExecutionError):
        asyncio.run(ClaudeRunner().run("Test", ResearchDraft, web_search=True))


def test_server_rbac_blocks_client_role_escalation(monkeypatch):
    monkeypatch.setenv("RESEARCHPILOT_API_TOKEN", "secret-token")
    monkeypatch.setenv("RESEARCHPILOT_SERVER_ROLE", "READER")
    payload = {"target_file": "data/demo_target.py", "modification_description": "demo",
               "new_content": "def f():\n    return 1\n", "role": "BUILDER"}
    assert client.post("/api/safe-edit", json=payload).status_code == 403
    assert client.post("/api/safe-edit", json=payload, headers={"Authorization": "Bearer wrong"}).status_code == 403
    # Even with valid token, server role READER caps client-supplied BUILDER
    assert client.post("/api/safe-edit", json=payload, headers={"Authorization": "Bearer secret-token"}).status_code == 403
    # READ-level analysis succeeds with valid token
    assert client.post("/api/analyze-csv", json={"role": "BUILDER"}, headers={"Authorization": "Bearer secret-token"}).status_code == 200


def test_workflow_timeout_budget_returns_502(monkeypatch):
    class SlowRunner:
        async def run(self, *args, **kwargs):
            await asyncio.sleep(0.2)
            raise AssertionError("Should have timed out")
    monkeypatch.setenv("RESEARCHPILOT_WORKFLOW_TIMEOUT_SECONDS", "0.01")
    monkeypatch.setattr(routes, "harness", ClaudeAgentHarness(runner=SlowRunner()))
    res = client.post("/api/research", json={"topic": "Timeout check"})
    assert res.status_code == 502
    assert "timed out" in res.json()["detail"].lower()
