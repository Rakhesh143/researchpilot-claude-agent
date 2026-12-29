"""Local demo API. The agent cannot execute shell commands or edit host files."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from fastapi import APIRouter, Header, HTTPException
from app.models.schemas import ResearchRequest, ResearchResponse, CSVAnalysisRequest, SafeEditRequest, SystemStatusResponse, UserRole
from app.agents.claude_harness import ClaudeAgentHarness
from app.agents.sdk_runner import AgentUnavailable, AgentExecutionError, api_configured
from app.agents.gemini_runner import GeminiRateLimited, gemini_configured
from app.security.rbac import RBACManager, PermissionDeniedError
from app.tools.tools import AgentTools

ROOT = Path(__file__).resolve().parents[2]
router = APIRouter(prefix="/api")
harness = ClaudeAgentHarness()
local_tools = AgentTools()


@router.get("/status", response_model=SystemStatusResponse)
def get_system_status():
    try:
        import claude_agent_sdk
        sdk_available = True
    except ImportError:
        sdk_available = False
    try:
        from google import genai
        gemini_sdk_available = True
    except ImportError:
        gemini_sdk_available = False
    return SystemStatusResponse(
        status="operational", api_configured=api_configured(),
        gemini_configured=gemini_configured(), gemini_sdk_available=gemini_sdk_available,
        agent_sdk_available=sdk_available, sqlite_available=True,
        git_available=bool(shutil.which("git")),
        python_version=sys.version.split()[0], current_role=UserRole.READER.value,
    )


@router.post("/research", response_model=ResearchResponse)
async def execute_research(
    request: ResearchRequest,
    authorization: str | None = Header(default=None, alias="Authorization"),
):
    try:
        effective_role = RBACManager.resolve_effective_role(request.role, authorization)
    except PermissionDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from None
    if not RBACManager.check_permission(effective_role, "read"):
        raise HTTPException(status_code=403, detail="Permission denied.")
    try:
        return await harness.execute_research_workflow(request)
    except AgentUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None
    except GeminiRateLimited as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from None
    except AgentExecutionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None


@router.post("/analyze-csv")
def analyze_csv_endpoint(
    request: CSVAnalysisRequest,
    authorization: str | None = Header(default=None, alias="Authorization"),
):
    try:
        effective_role = RBACManager.resolve_effective_role(request.role, authorization)
        return local_tools.analyze_csv(request.file_path, effective_role)
    except PermissionDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from None


@router.post("/safe-edit")
def safe_edit_endpoint(
    request: SafeEditRequest,
    authorization: str | None = Header(default=None, alias="Authorization"),
):
    """Explicit demo only: modify a disposable Git workspace, never host files."""
    try:
        effective_role = RBACManager.resolve_effective_role(request.role, authorization)
    except PermissionDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from None
    if not RBACManager.check_permission(effective_role, "edit_file"):
        raise HTTPException(status_code=403, detail="Reader cannot edit even the demo.")
    if request.target_file != "data/demo_target.py":
        raise HTTPException(status_code=403, detail="Only the isolated demo target can be modified.")
    if not shutil.which("git"):
        raise HTTPException(status_code=503, detail="Git is required for this demo.")
    with tempfile.TemporaryDirectory(prefix="researchpilot-edit-") as tmp:
        work = Path(tmp)
        file = work / "demo_target.py"
        file.write_bytes((ROOT / "data" / "demo_target.py").read_bytes())
        def git(*args):
            subprocess.run(["git", "-c", "user.name=ResearchPilot Demo", "-c",
                            "user.email=demo@example.invalid", *args], cwd=work,
                           check=True, capture_output=True, timeout=10)
        try:
            git("init", "-q")
            git("add", "demo_target.py")
            git("commit", "-qm", "Baseline snapshot")
            file.write_text(request.new_content, encoding="utf-8")
            try:
                # Compile syntax only. Never execute user/model-generated code.
                compile(request.new_content, str(file), "exec")
            except (SyntaxError, ValueError):
                git("restore", "--source=HEAD", "--", "demo_target.py")
                return {"success": False, "action": "rolled_back",
                        "message": "Syntax check failed. Git restored the disposable baseline."}
            return {"success": True, "action": "kept_in_demo",
                    "message": "Syntax check passed in the disposable Git workspace. No host files changed."}
        except (subprocess.SubprocessError, OSError):
            raise HTTPException(status_code=500, detail="Isolated Git demo failed.") from None
