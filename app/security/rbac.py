import hmac
import os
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

    @staticmethod
    def resolve_effective_role(requested_role: UserRole, authorization: str | None) -> UserRole:
        """
        Derive the caller's role server-side when RESEARCHPILOT_API_TOKEN is configured.
        Prevents client-supplied role escalation in deployed environments while preserving
        local demo behavior when no server token is set.
        """
        expected_token = os.getenv("RESEARCHPILOT_API_TOKEN", "").strip()
        if not expected_token:
            return requested_role

        provided = ""
        if authorization and authorization.lower().startswith("bearer "):
            provided = authorization[7:].strip()
        if not provided or not hmac.compare_digest(provided, expected_token):
            raise PermissionDeniedError("Authentication required: invalid or missing bearer token.")

        raw_server_role = os.getenv("RESEARCHPILOT_SERVER_ROLE", UserRole.BUILDER.value).strip().upper()
        try:
            server_role = UserRole(raw_server_role)
        except ValueError:
            server_role = UserRole.READER

        rank = {UserRole.READER: 0, UserRole.BUILDER: 1, UserRole.ADMIN: 2}
        return requested_role if rank[requested_role] <= rank[server_role] else server_role
