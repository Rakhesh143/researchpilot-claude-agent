"""Tests use local fake responses with the installed Google SDK's real config types."""
import asyncio
import json
from types import SimpleNamespace
import pytest
from google.genai import errors
from fastapi.testclient import TestClient
from app.agents.gemini_runner import GeminiRunner, GeminiRateLimited, lookup_references
from app.agents.sdk_runner import AgentExecutionError
from app.agents.sub_agents import ResearchDraft, ReviewDraft
from app.agents.claude_harness import ClaudeAgentHarness
from app.main import app
from app.api import routes

class FakeAPI:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
    def client(self, key):
        parent = self
        class Client:
            models = None
            async def __aenter__(self):
                self.models = self
                return self
            async def __aexit__(self, *args):
                pass
            async def generate_content(self, **kwargs):
                parent.calls.append((key, kwargs))
                response = parent.responses.pop(0)
                if isinstance(response, Exception):
                    raise response
                return response
        return Client()

def tool(name="search_reference_library", args=None):
    return SimpleNamespace(function_calls=[SimpleNamespace(name=name,args=args if args is not None else {"query":"rag vector hybrid"})], usage_metadata=SimpleNamespace(total_token_count=25))
def result(payload):
    return SimpleNamespace(text=json.dumps(payload), usage_metadata=SimpleNamespace(total_token_count=100))
def draft(url="https://github.com/facebookresearch/faiss"):
    return {"findings":["FAISS retrieves similar dense vectors."],
            "sources":[{"url":url,"title":"FAISS","supports":"vector search"}],
            "limitations":["Curated notes only."],"recommendation":"Evaluate retrieval quality."}
def review():
    return {"passed":True,"issues":[],"summary":"No contradiction found within notes."}

@pytest.fixture(autouse=True)
def fake_keys(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY","fake-primary")
    monkeypatch.setenv("GEMINI_API_KEY_BACKUP","fake-backup")

def test_tool_grounded_multi_stage(monkeypatch):
    api=FakeAPI([tool(),result(draft()),result(review())])
    monkeypatch.setattr(routes,"harness",ClaudeAgentHarness(runner=GeminiRunner(api.client)))
    response=TestClient(app).post("/api/research",json={"topic":"RAG vector search","provider":"gemini"})
    assert response.status_code==200,response.text
    body=response.json()
    assert body["provider"]=="Gemini Gen AI SDK"
    assert body["report"]["verification_result"]["passed"]
    assert body["agent_trace"][0]["tools_used"]==["search_reference_library"]
    assert body["agent_trace"][0]["turns"]==2
    assert body["report"]["sources_used"]==["https://github.com/facebookresearch/faiss"]
    assert api.calls[0][1]["config"].tool_config.function_calling_config.mode=="ANY"
    assert api.calls[1][1]["config"].response_json_schema
    assert not api.calls[2][1]["config"].tools
    assert "retrieved_evidence" in api.calls[2][1]["contents"]

def test_out_of_scope_citation_is_flagged(monkeypatch):
    api=FakeAPI([tool(),result(draft("https://fake.example/source")),result(review())])
    monkeypatch.setattr(routes,"harness",ClaudeAgentHarness(runner=GeminiRunner(api.client)))
    body=TestClient(app).post("/api/research",json={"topic":"RAG","provider":"gemini"}).json()
    assert not body["report"]["verification_result"]["passed"]
    assert body["report"]["sources_used"]==[]

def test_one_sample_tool_call():
    api=FakeAPI([tool("get_sample_sales_metrics",{}),result({
        "findings":["Example sample summary"],"sources":[],"limitations":["Example"],"recommendation":"Review sample."
    })])
    run=asyncio.run(GeminiRunner(api.client).run("sample",ResearchDraft,sample_metrics={"rows":20}))
    assert run.tools==("get_sample_sales_metrics",)
    assert "sample_metrics" in api.calls[1][1]["contents"]

def test_forbidden_tool_rejected():
    api=FakeAPI([tool("shell",{"command":"anything"})])
    with pytest.raises(AgentExecutionError):
        asyncio.run(GeminiRunner(api.client).run("x", ResearchDraft,web_search=True))
    assert len(api.calls)==1

def test_429_backs_off_same_key_and_stops():
    async def no_sleep(seconds): assert seconds==2
    failure=errors.ClientError(429,{"error":{"code":429,"status":"RESOURCE_EXHAUSTED","message":"quota"}})
    api=FakeAPI([failure,failure])
    with pytest.raises(GeminiRateLimited):
        asyncio.run(GeminiRunner(api.client,sleep=no_sleep).run("test",ReviewDraft))
    assert [c[0] for c in api.calls]==["fake-primary","fake-primary"]

def test_429_http_status(monkeypatch):
    async def no_sleep(seconds): pass
    failure=errors.ClientError(429,{"error":{"code":429,"status":"RESOURCE_EXHAUSTED","message":"quota"}})
    api=FakeAPI([failure,failure])
    monkeypatch.setattr(routes,"harness",ClaudeAgentHarness(runner=GeminiRunner(api.client,sleep=no_sleep)))
    response=TestClient(app).post("/api/research",json={"topic":"Quota"})
    assert response.status_code==429

def test_credential_backup_only_on_invalid_key():
    failure=errors.ClientError(401,{"error":{"code":401,"status":"UNAUTHENTICATED","message":"invalid"}})
    api=FakeAPI([failure,result(review())])
    run=asyncio.run(GeminiRunner(api.client).run("test",ReviewDraft))
    assert run.payload.passed
    assert [c[0] for c in api.calls]==["fake-primary","fake-backup"]

def test_empty_references():
    assert lookup_references("unrelated-topic-xyz")["documents"]==[]
