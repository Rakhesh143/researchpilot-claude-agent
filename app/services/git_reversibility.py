import os
import subprocess
from typing import Dict, Any

class GitReversibilityManager:
    def __init__(self, repo_dir: str = "."):
        self.repo_dir = repo_dir

    def is_git_repo(self) -> bool:
        """Check if target directory is inside a valid Git repository."""
        try:
            res = subprocess.run(
                ["git", "rev-parse", "--is-inside-work-tree"],
                cwd=self.repo_dir,
                capture_output=True,
                text=True
            )
            return res.returncode == 0 and res.stdout.strip() == "true"
        except Exception:
            return False

    def create_checkpoint(self, message: str = "ResearchPilot safe-edit checkpoint") -> Dict[str, Any]:
        """
        Create a Git stash or temporary commit checkpoint prior to modification.
        """
        if not self.is_git_repo():
            return {"success": False, "mode": "none", "message": "Directory is not a git repository."}
            
        try:
            # Check for uncommitted changes and stash them or get current HEAD commit hash
            head_res = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=self.repo_dir,
                capture_output=True,
                text=True
            )
            head_commit = head_res.stdout.strip() if head_res.returncode == 0 else "HEAD"
            
            # Stash current uncommitted work
            stash_res = subprocess.run(
                ["git", "stash", "create"],
                cwd=self.repo_dir,
                capture_output=True,
                text=True
            )
            stash_hash = stash_res.stdout.strip()
            
            return {
                "success": True,
                "mode": "git",
                "head_commit": head_commit,
                "stash_hash": stash_hash,
                "message": f"Checkpoint created at commit {head_commit[:7]}"
            }
        except Exception as e:
            return {"success": False, "mode": "error", "message": str(e)}

    def rollback(self, checkpoint: Dict[str, Any], target_file: str) -> Dict[str, Any]:
        """
        Revert modifications to target_file if verification/tests fail.
        """
        if not self.is_git_repo():
            return {"success": False, "message": "Git is unavailable for rollback."}
            
        try:
            # Checkout previous file version
            res = subprocess.run(
                ["git", "checkout", "HEAD", "--", target_file],
                cwd=self.repo_dir,
                capture_output=True,
                text=True
            )
            if res.returncode == 0:
                return {"success": True, "message": f"Rollback successful. Restored original {target_file} from HEAD."}
            else:
                return {"success": False, "message": f"Git checkout error: {res.stderr}"}
        except Exception as e:
            return {"success": False, "message": str(e)}
