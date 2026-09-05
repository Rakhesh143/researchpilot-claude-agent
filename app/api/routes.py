import os
import sys
import sqlite3
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from app.models.schemas import (
    ResearchRequest, ResearchResponse, CSVAnalysisRequest,
    SafeEditRequest, SystemStatusResponse, UserRole
)
from app.agents.claude_harness import ClaudeAgentHarness
from app.services.sqlite_service import SQLiteDataService
from app.services.git_reversibility import GitReversibilityManager
from app.security.rbac import RBACManager, PermissionDeniedError

router = APIRouter(prefix="/api")
harness = ClaudeAgentHarness()
sqlite_service = SQLiteDataService()
git_manager = GitReversibilityManager()

@router.get("/status", response_model=SystemStatusResponse)
def get_system_status():
    api_configured = bool(os.getenv("ANTHROPIC_API_KEY", "").strip())
    
    # Check claude_agent_sdk import
    try:
        import claude_agent_sdk
        sdk_available = True
    except ImportError:
        sdk_available = False
        
    sqlite_available = True
    git_avail = git_manager.is_git_repo()
    
    return SystemStatusResponse(
        status="operational",
        api_configured=api_configured,
        agent_sdk_available=sdk_available,
        sqlite_available=sqlite_available,
        git_available=git_avail,
        python_version=sys.version.split()[0],
        current_role=UserRole.BUILDER.value
    )

@router.post("/research", response_model=ResearchResponse)
def execute_research(request: ResearchRequest):
    try:
        if not RBACManager.check_permission(request.role, "read"):
            raise HTTPException(status_code=403, detail="Permission Denied for current RBAC role.")
        return harness.execute_research_workflow(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/analyze-csv")
def analyze_csv_endpoint(request: CSVAnalysisRequest):
    try:
        if not RBACManager.check_permission(request.role, "analyze"):
            raise HTTPException(status_code=403, detail="Permission Denied for CSV data analysis.")
            
        res = sqlite_service.run_sales_analysis(request.file_path)
        return {"success": True, "question": request.question, "analysis": res}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/safe-edit")
def safe_edit_endpoint(request: SafeEditRequest):
    """
    Demo 3 — Safe Code Modification:
    1. Checks RBAC permissions.
    2. Creates Git checkpoint.
    3. Writes new content to target file.
    4. Runs verification (e.g. syntax check or test).
    5. If verification succeeds, keeps change; if failed, performs automatic Git rollback.
    """
    try:
        if not RBACManager.check_permission(request.role, "edit_file"):
            raise PermissionDeniedError("Permission Denied: User role cannot modify project files.")

        RBACManager.validate_path_access(request.target_file, request.role)

        # 1. Create Git Checkpoint
        checkpoint = git_manager.create_checkpoint(f"Checkpoint before modifying {request.target_file}")

        # Backup original content in memory if git is unavailable
        original_content = None
        if os.path.exists(request.target_file):
            with open(request.target_file, "r", encoding="utf-8") as f:
                original_content = f.read()

        # 2. Modify target file
        with open(request.target_file, "w", encoding="utf-8") as f:
            f.write(request.new_content)

        # 3. Verification step (Syntax check via python compilation if python file)
        verified = True
        verification_error = None
        if request.target_file.endswith(".py"):
            try:
                compile(request.new_content, request.target_file, "exec")
            except Exception as syntax_err:
                verified = False
                verification_error = str(syntax_err)

        # 4. Rollback if verification failed
        if not verified:
            if checkpoint.get("success"):
                git_manager.rollback(checkpoint, request.target_file)
            elif original_content is not None:
                with open(request.target_file, "w", encoding="utf-8") as f:
                    f.write(original_content)

            return {
                "success": False,
                "action": "rolled_back",
                "message": f"Verification failed ({verification_error}). File reverted to safe state.",
                "checkpoint": checkpoint
            }

        return {
            "success": True,
            "action": "kept",
            "message": f"Successfully updated {request.target_file} after passing verification.",
            "checkpoint": checkpoint
        }

    except PermissionDeniedError as pde:
        raise HTTPException(status_code=403, detail=str(pde))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
