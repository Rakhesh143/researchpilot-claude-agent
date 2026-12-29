import re
from typing import List
from app.models.schemas import UserRole

# List of dangerous command patterns that are blocked across all roles
BLOCKED_COMMAND_PATTERNS = [
    r"\brm\s+-rf\b",
    r"\bformat\b",
    r"\bmkfs\b",
    r"\bdd\b",
    r"\bdel\s+/f\b",
    r"\bshutdown\b",
    r"\breboot\b",
    r"\bcat\s+.*\.env\b",
    r"\bget-content\s+.*\.env\b",
    r"\btype\s+.*\.env\b",
    r"api[_-]?key",
    r"secret",
]

class PermissionDeniedError(Exception):
    pass

class RBACManager:
    @staticmethod
    def check_permission(role: UserRole, action: str) -> bool:
        """
        Verify if the given role is authorized to perform action.
        Actions: 'read', 'analyze', 'edit_file', 'run_command', 'admin_config'
        """
        if role == UserRole.ADMIN:
            return action in {"read", "analyze", "edit_file"}
            
        if role == UserRole.BUILDER:
            allowed_actions = {"read", "analyze", "edit_file"}
            return action in allowed_actions
            
        if role == UserRole.READER:
            allowed_actions = {"read", "analyze"}
            return action in allowed_actions
            
        return False

    @staticmethod
    def validate_command(command: str) -> bool:
        """
        Ensure terminal commands do not violate security parameters or attempt destructive operations.
        Returns True if command is safe, raises PermissionDeniedError if unsafe.
        """
        cmd_lower = command.lower()
        for pattern in BLOCKED_COMMAND_PATTERNS:
            if re.search(pattern, cmd_lower):
                raise PermissionDeniedError(f"Security Alert: Command execution blocked by RBAC policy (Matched pattern: '{pattern}')")
        return True

    @staticmethod
    def validate_path_access(path: str, role: UserRole) -> bool:
        """
        Ensure file operations remain within allowable project boundaries.
        Prevent access to sensitive system paths or credentials files.
        """
        if ".env" in path or "secrets" in path.lower():
            raise PermissionDeniedError("Security Alert: Access to environment secrets is prohibited.")
        return True
