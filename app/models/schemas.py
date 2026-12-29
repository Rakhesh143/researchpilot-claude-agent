from enum import Enum
from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field

class UserRole(str, Enum):
    READER = "READER"
    BUILDER = "BUILDER"
    ADMIN = "ADMIN"

class AgentStepProgress(BaseModel):
    step: str
    status: str = "completed"
    details: str

class SubAgentFinding(BaseModel):
    task: str
    agent_type: str
    findings: List[str]
    evidence: List[str]
    limitations: List[str]
    confidence: str = "high"

class VerificationResult(BaseModel):
    passed: bool
    checks: List[Dict[str, Any]]
    contradictions: List[str]
    summary: str

class ResearchReport(BaseModel):
    objective: str
    key_findings: List[str]
    sources_used: List[str]
    supporting_evidence: List[str]
    quantitative_analysis: Dict[str, Any]
    limitations: List[str]
    verification_result: VerificationResult
    final_recommendation: str
    raw_markdown: str

class ResearchRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=2000)
    role: UserRole = UserRole.BUILDER
    mode: Literal["live", "sample"] = "live"
    include_sample_data: bool = False
    provider: Literal["gemini", "claude"] = "gemini"

class ResearchResponse(BaseModel):
    success: bool = True
    topic: str
    steps: List[AgentStepProgress]
    sub_agent_findings: List[SubAgentFinding]
    report: ResearchReport
    provider: str = "no LLM"
    agent_trace: List[Dict[str, Any]] = Field(default_factory=list)
    execution_time_seconds: float
    mode: Literal["live", "sample"] = "live"

class CSVAnalysisRequest(BaseModel):
    file_path: str = "data/sample_sales.csv"
    question: str = ""
    role: UserRole = UserRole.BUILDER

class SafeEditRequest(BaseModel):
    target_file: str
    modification_description: str
    new_content: str = Field(max_length=16000)
    role: UserRole = UserRole.BUILDER

class SystemStatusResponse(BaseModel):
    status: str
    api_configured: bool
    gemini_configured: bool = False
    gemini_sdk_available: bool = False
    agent_sdk_available: bool
    sqlite_available: bool
    git_available: bool
    python_version: str
    current_role: str
