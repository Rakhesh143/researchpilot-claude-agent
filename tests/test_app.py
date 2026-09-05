import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.security.rbac import RBACManager, PermissionDeniedError
from app.models.schemas import UserRole
from app.services.sqlite_service import SQLiteDataService
from app.services.git_reversibility import GitReversibilityManager
from app.skills.skills_registry import SkillsRegistry
from app.agents.sub_agents import SubAgentOrchestrator

client = TestClient(app)

def test_system_status_endpoint():
    response = client.get("/api/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "operational"
    assert "api_configured" in data
    assert "agent_sdk_available" in data
    assert "sqlite_available" in data

def test_research_execution_pipeline():
    payload = {
        "topic": "Explain vector databases vs hybrid search for RAG",
        "role": "BUILDER"
    }
    response = client.post("/api/research", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert len(data["steps"]) >= 5
    assert len(data["sub_agent_findings"]) >= 1
    assert "raw_markdown" in data["report"]

def test_sqlite_csv_analysis():
    service = SQLiteDataService()
    res = service.run_sales_analysis("data/sample_sales.csv")
    assert "highest_revenue_category" in res
    assert res["highest_revenue_category"] in ["Electronics", "Services", "Software", "Hardware"]
    assert res["category_revenue"] > 0

def test_rbac_permissions():
    # READER should be permitted to read, but denied for edit_file
    assert RBACManager.check_permission(UserRole.READER, "read") is True
    assert RBACManager.check_permission(UserRole.READER, "edit_file") is False
    assert RBACManager.check_permission(UserRole.BUILDER, "edit_file") is True
    assert RBACManager.check_permission(UserRole.ADMIN, "admin_config") is True

def test_security_command_sanitization():
    # Valid command
    assert RBACManager.validate_command("dir") is True
    
    # Destructive commands must raise PermissionDeniedError
    with pytest.raises(PermissionDeniedError):
        RBACManager.validate_command("rm -rf /")

    with pytest.raises(PermissionDeniedError):
        RBACManager.validate_command("cat .env")

def test_git_reversibility_manager():
    git_mgr = GitReversibilityManager()
    is_git = git_mgr.is_git_repo()
    assert isinstance(is_git, bool)
    checkpoint = git_mgr.create_checkpoint("Unit test checkpoint")
    assert "success" in checkpoint

def test_skills_registry():
    registry = SkillsRegistry()
    research_skill = registry.get_skill("research")
    assert research_skill is not None
    assert "Research Capability Skill" in research_skill

def test_sub_agents_orchestration():
    orchestrator = SubAgentOrchestrator()
    finding = orchestrator.run_research_agent("RAG systems architecture")
    assert finding.agent_type == "Research Agent"
    assert len(finding.findings) > 0

    verification = orchestrator.run_verification_agent([finding])
    assert verification.passed is True
