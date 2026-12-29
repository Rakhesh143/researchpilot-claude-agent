"""One explicitly triggered live public-reference demonstration; never prints secrets."""
import asyncio
import sys
from app.agents.claude_harness import ClaudeAgentHarness
from app.agents.sdk_runner import AgentExecutionError
from app.models.schemas import ResearchRequest

async def main():
    try:
        result = await ClaudeAgentHarness().execute_research_workflow(
            ResearchRequest(topic="Compare vector retrieval with hybrid search in RAG using the supplied public notes.",
                            provider="gemini", mode="live"))
    except AgentExecutionError as exc:
        print(f"Live check failed: {type(exc).__name__}: {str(exc)}")
        sys.exit(1)
    assert result.provider == "Gemini Gen AI SDK"
    assert result.agent_trace[0]["tools_used"] == ["search_reference_library"]
    assert result.report.sources_used, "No grounded source reference returned"
    assert result.report.verification_result.passed, "Verification flagged the report"
    print("Live Gemini SDK public-reference demo passed: research tool, structured findings, separate verification.")
    for step in result.agent_trace:
        print(f"Stage: {step['stage']}; calls: {step['turns']}; tokens: {step['tokens']}")
    print("No secrets or raw generated content printed.")

if __name__ == "__main__":
    asyncio.run(main())
