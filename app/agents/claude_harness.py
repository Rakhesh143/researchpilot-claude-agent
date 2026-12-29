"""ResearchPilot runner: real SDK research + isolated audit; explicit local sample demo."""
import asyncio
import os
from pathlib import Path
import time

from app.agents.sub_agents import SubAgentOrchestrator, valid_source
from app.agents.gemini_runner import GeminiRunner
from app.agents.sdk_runner import AgentExecutionError, ClaudeRunner
from app.models.schemas import (
    AgentStepProgress, ResearchRequest, ResearchResponse, ResearchReport,
    SubAgentFinding, VerificationResult,
)
from app.services.sqlite_service import SQLiteDataService

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "data" / "sample_sales.csv"


class ClaudeAgentHarness:
    def __init__(self, workspace_dir: str = str(ROOT), runner=None):
        self.runner = runner
        self.workspace_dir = workspace_dir

    async def execute_research_workflow(self, request: ResearchRequest) -> ResearchResponse:
        start = time.monotonic()
        steps = [AgentStepProgress(step="1. Gather context", details="Validated the request.")]
        findings = []
        sources = []
        metrics = {}
        trace = []
        provider_label = "no LLM"
        if request.mode == "sample":
            # This is a fully deterministic offline analysis, NOT an AI result.
            metrics = SQLiteDataService().run_sales_analysis(str(SAMPLE))
            findings.append(self._data_finding(metrics))
            steps.append(AgentStepProgress(step="2. Local SQLite analysis",
                                            details="Executed aggregate SQL against the bundled sample dataset."))
            check = self._verify_metrics(metrics)
            verification = VerificationResult(
                passed=check["passed"], checks=[check], contradictions=[] if check["passed"] else [check["detail"]],
                summary="Deterministic sample-data reconciliation; no LLM or web research was used.",
            )
            sources = ["data/sample_sales.csv (bundled sample data)"]
            recommendation = "Use these results only as an illustrative analysis of the bundled sample dataset."
        else:
            runner = self.runner or (GeminiRunner() if request.provider == "gemini" else ClaudeRunner())
            orchestrator = SubAgentOrchestrator(runner, self.workspace_dir)
            if request.include_sample_data:
                metrics = SQLiteDataService().run_sales_analysis(str(SAMPLE))
                findings.append(self._data_finding(metrics))
                sources.append("data/sample_sales.csv (bundled sample data)")
                steps.append(AgentStepProgress(step="2. Local SQLite analysis",
                                                details="Computed sample data SQL aggregates before passing them to the model."))
            steps.append(AgentStepProgress(step="Research skill loaded",
                                            details="Loaded the research-stage skill for contextual guidance."))
            workflow_timeout = float(os.getenv("RESEARCHPILOT_WORKFLOW_TIMEOUT_SECONDS", "120"))
            try:
                async with asyncio.timeout(workflow_timeout):
                    research_run = await orchestrator.run_research_agent(request.topic, metrics or None)
                    draft = research_run.payload
                    provider_label = research_run.provider
                    trace.append(research_run.trace("research"))
                    findings.insert(0, orchestrator.finding(draft, request.topic, research_run))
                    sources.extend(s.url for s in draft.sources if valid_source(s.url) and (research_run.observed_urls is None or s.url in research_run.observed_urls))
                    steps.append(AgentStepProgress(step="Live research agent", details=f"{provider_label} returned structured findings."))
                    verification, verify_trace = await orchestrator.run_verification_agent(draft, metrics or None, research_run)
                    trace.append(verify_trace)
            except TimeoutError:
                raise AgentExecutionError("Research workflow timed out before completion.") from None
            if metrics:
                check = self._verify_metrics(metrics)
                verification.checks.append(check)
                verification.passed = verification.passed and check["passed"]
                if not check["passed"]:
                    verification.contradictions.append(check["detail"])
            recommendation = draft.recommendation if verification.passed else "Review the flagged issues before relying on this report."
        steps.append(AgentStepProgress(step="Verification", status="completed" if verification.passed else "failed",
                                        details=verification.summary))
        steps.append(AgentStepProgress(step="Final structured report", details="Assembled findings and limitations."))
        key = [item for f in findings for item in f.findings]
        evidence = [item for f in findings for item in f.evidence]
        limitations = [item for f in findings for item in f.limitations]
        limitations.append("The verification stage is not a guarantee of factual accuracy.")
        raw = "\n".join([
            f"# ResearchPilot: {request.topic}",
            f"Mode: {'Local sample analysis (no LLM)' if request.mode == 'sample' else 'Live ' + provider_label}",
            "## Findings", *[f"- {v}" for v in key],
            "## Evidence", *[f"- {v}" for v in evidence],
            "## Limitations", *[f"- {v}" for v in limitations],
            "## Verification", f"Status: {'PASSED' if verification.passed else 'FLAGGED'}",
            verification.summary, *[f"- {v}" for v in verification.contradictions],
            "## Recommendation", recommendation,
        ])
        return ResearchResponse(
            success=True, topic=request.topic, mode=request.mode, provider=provider_label, steps=steps,
            agent_trace=trace, sub_agent_findings=findings, execution_time_seconds=round(time.monotonic()-start, 2),
            report=ResearchReport(objective=request.topic, key_findings=key,
                sources_used=sources, supporting_evidence=evidence, quantitative_analysis=metrics,
                limitations=limitations, verification_result=verification,
                final_recommendation=recommendation, raw_markdown=raw),
        )

    @staticmethod
    def _data_finding(metrics: dict) -> SubAgentFinding:
        return SubAgentFinding(
            task="Aggregate bundled sales CSV", agent_type="Deterministic SQLite analysis",
            findings=[
                f"Highest revenue category: {metrics['highest_revenue_category']}.",
                f"Category revenue: {metrics['category_revenue']:.2f}.",
                f"Average order value: {metrics['category_avg_order_value']:.2f}.",
            ],
            evidence=["SQLite SUM, COUNT, AVG, GROUP BY queries over data/sample_sales.csv."],
            limitations=["Sample sales data only; no claim about a real business."], confidence="computed",
        )

    @staticmethod
    def _verify_metrics(metrics: dict) -> dict:
        rows = metrics["category_breakdown"]["rows"]
        overall = metrics["overall_summary"]["rows"][0]
        count = sum(row[1] for row in rows)
        revenue = sum(row[3] for row in rows)
        average = revenue / count if count else 0
        passed = (count == overall[0] and abs(revenue-overall[1]) <= 0.02
                  and abs(average-overall[2]) <= 0.02)
        return {"check": "SQLite aggregate reconciliation", "passed": passed,
                "detail": "Group counts/revenue and weighted average reconcile with overall totals."
                          if passed else "Category aggregates do not reconcile with overall totals."}
