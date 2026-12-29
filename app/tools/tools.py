"""Narrow local data tool. No arbitrary command or file execution."""
from pathlib import Path

from app.models.schemas import UserRole
from app.security.rbac import RBACManager, PermissionDeniedError
from app.services.sqlite_service import SQLiteDataService

ROOT = Path(__file__).resolve().parents[2]


class AgentTools:
    def __init__(self, workspace_dir: str = str(ROOT)):
        self.workspace_dir = Path(workspace_dir).resolve()

    def analyze_csv(self, csv_file_path: str = "data/sample_sales.csv",
                    role: UserRole = UserRole.READER) -> dict:
        if not RBACManager.check_permission(role, "analyze"):
            raise PermissionDeniedError("Role cannot analyze data.")
        if csv_file_path != "data/sample_sales.csv":
            raise PermissionDeniedError("Only the bundled sample dataset is permitted.")
        target = self.workspace_dir / csv_file_path
        if target.resolve() != self.workspace_dir / "data" / "sample_sales.csv":
            raise PermissionDeniedError("Unexpected sample dataset path.")
        return {"success": True, "analysis": SQLiteDataService().run_sales_analysis(str(target))}
