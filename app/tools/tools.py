import os
import subprocess
from typing import Dict, Any, List
from app.security.rbac import RBACManager, PermissionDeniedError
from app.services.sqlite_service import SQLiteDataService
from app.models.schemas import UserRole

class AgentTools:
    def __init__(self, workspace_dir: str = "."):
        self.workspace_dir = workspace_dir
        self.sqlite_service = SQLiteDataService()

    def read_file(self, file_path: str, role: UserRole = UserRole.BUILDER) -> Dict[str, Any]:
        """Read text contents of a file with RBAC validation."""
        if not RBACManager.check_permission(role, "read"):
            raise PermissionDeniedError(f"Role {role} is unauthorized to read files.")
        
        RBACManager.validate_path_access(file_path, role)
        
        abs_path = os.path.join(self.workspace_dir, file_path)
        if not os.path.exists(abs_path):
            return {"success": False, "error": f"File '{file_path}' does not exist."}
            
        with open(abs_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        return {"success": True, "file_path": file_path, "content": content}

    def list_files(self, dir_path: str = ".", role: UserRole = UserRole.BUILDER) -> Dict[str, Any]:
        """List files in directory with RBAC validation."""
        if not RBACManager.check_permission(role, "read"):
            raise PermissionDeniedError(f"Role {role} is unauthorized to list files.")
            
        abs_path = os.path.join(self.workspace_dir, dir_path)
        if not os.path.exists(abs_path):
            return {"success": False, "error": f"Directory '{dir_path}' does not exist."}
            
        entries = os.listdir(abs_path)
        return {"success": True, "dir_path": dir_path, "entries": entries}

    def run_shell_command(self, command: str, role: UserRole = UserRole.BUILDER) -> Dict[str, Any]:
        """Execute terminal command with RBAC permission check and dangerous command validation."""
        if not RBACManager.check_permission(role, "run_command"):
            raise PermissionDeniedError(f"Role {role} is unauthorized to execute terminal commands.")
            
        RBACManager.validate_command(command)
        
        try:
            res = subprocess.run(
                command,
                shell=True,
                cwd=self.workspace_dir,
                capture_output=True,
                text=True,
                timeout=15
            )
            return {
                "success": res.returncode == 0,
                "command": command,
                "stdout": res.stdout.strip(),
                "stderr": res.stderr.strip(),
                "returncode": res.returncode
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Command execution timed out (15s max)."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def analyze_csv(self, csv_file_path: str = "data/sample_sales.csv", role: UserRole = UserRole.BUILDER) -> Dict[str, Any]:
        """Perform automated SQLite analysis on CSV file."""
        if not RBACManager.check_permission(role, "analyze"):
            raise PermissionDeniedError(f"Role {role} is unauthorized to analyze CSV datasets.")
            
        abs_path = os.path.join(self.workspace_dir, csv_file_path)
        analysis = self.sqlite_service.run_sales_analysis(abs_path)
        return {"success": True, "analysis": analysis}

    def query_sqlite(self, sql_query: str, role: UserRole = UserRole.BUILDER) -> Dict[str, Any]:
        """Execute custom SQL query against in-memory SQLite database."""
        if not RBACManager.check_permission(role, "analyze"):
            raise PermissionDeniedError(f"Role {role} is unauthorized to query SQLite.")
            
        res = self.sqlite_service.execute_query(sql_query)
        return res

    def verify_output(self, findings: List[str], numbers: List[float]) -> Dict[str, Any]:
        """Validate logical structure and numerical consistency."""
        checks = []
        contradictions = []
        
        # Check 1: Non-empty findings
        checks.append({"name": "non_empty_findings", "passed": len(findings) > 0})
        if len(findings) == 0:
            contradictions.append("No research findings were produced.")
            
        # Check 2: Numbers non-negative
        invalid_nums = [n for n in numbers if n < 0]
        checks.append({"name": "non_negative_values", "passed": len(invalid_nums) == 0})
        if len(invalid_nums) > 0:
            contradictions.append(f"Negative numerical values detected: {invalid_nums}")
            
        passed = all(c["passed"] for c in checks)
        return {
            "passed": passed,
            "checks": checks,
            "contradictions": contradictions,
            "summary": "Verification succeeded" if passed else "Verification failed"
        }
