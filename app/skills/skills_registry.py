import os
from typing import Dict, Optional

class SkillsRegistry:
    def __init__(self, skills_dir: str = "skills"):
        self.skills_dir = skills_dir

    def get_skill(self, skill_name: str) -> Optional[str]:
        """
        Load specific SKILL.md for progressive context disclosure.
        Supported skills: 'research', 'data_analysis', 'verification', 'reporting'
        """
        file_path = os.path.join(self.skills_dir, skill_name, "SKILL.md")
        if not os.path.exists(file_path):
            return None
            
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    def list_available_skills(self) -> Dict[str, str]:
        """Return list of available skills and their paths."""
        skills = {}
        if os.path.exists(self.skills_dir):
            for entry in os.listdir(self.skills_dir):
                skill_path = os.path.join(self.skills_dir, entry, "SKILL.md")
                if os.path.isfile(skill_path):
                    skills[entry] = skill_path
        return skills
