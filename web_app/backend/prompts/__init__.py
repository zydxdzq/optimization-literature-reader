"""Prompt management module for literature analysis."""

import json
import os
from typing import Dict, List, Optional, Any


class PromptManager:
    """Manager for loading and managing prompt templates."""

    def __init__(self, prompts_dir: Optional[str] = None):
        """
        Initialize prompt manager.

        Args:
            prompts_dir: Directory containing prompt files. If None, uses default location.
        """
        if prompts_dir is None:
            self.prompts_dir = os.path.dirname(os.path.abspath(__file__))
        else:
            self.prompts_dir = prompts_dir

        self._default_prompts: Optional[Dict] = None
        self._custom_prompts: Optional[Dict] = None
        self._load_prompts()

    def _load_prompts(self):
        """Load default and custom prompts from files."""
        # Load default prompts
        default_path = os.path.join(self.prompts_dir, "default_prompts.json")
        if os.path.exists(default_path):
            with open(default_path, "r", encoding="utf-8") as f:
                self._default_prompts = json.load(f)

        # Load custom prompts if exists
        custom_path = os.path.join(self.prompts_dir, "custom_prompts.json")
        if os.path.exists(custom_path):
            with open(custom_path, "r", encoding="utf-8") as f:
                self._custom_prompts = json.load(f)

    def get_all_modules(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all available prompt modules.

        Returns:
            Dictionary of module_key -> module_info
        """
        if self._default_prompts:
            return self._default_prompts.get("modules", {})
        return {}

    def get_module(self, module_key: str, use_custom: bool = True) -> Optional[Dict[str, Any]]:
        """
        Get a specific prompt module.

        Args:
            module_key: Key of the module to retrieve
            use_custom: Whether to check custom prompts first

        Returns:
            Module dictionary or None if not found
        """
        # Check custom prompts first if enabled
        if use_custom and self._custom_prompts:
            custom_module = self._custom_prompts.get("modules", {}).get(module_key)
            if custom_module:
                return custom_module

        # Fall back to default
        if self._default_prompts:
            return self._default_prompts.get("modules", {}).get(module_key)

        return None

    def get_module_template(self, module_key: str, use_custom: bool = True) -> str:
        """
        Get the template string for a specific module.

        Args:
            module_key: Key of the module
            use_custom: Whether to use custom prompts

        Returns:
            Template string or empty string if not found
        """
        module = self.get_module(module_key, use_custom)
        if module:
            return module.get("template", "")
        return ""

    def get_modules_by_category(self, category: str) -> Dict[str, Dict[str, Any]]:
        """
        Get all modules in a specific category.

        Args:
            category: Category name (e.g., "基础信息", "核心分析", "综述特有")

        Returns:
            Dictionary of module_key -> module_info
        """
        all_modules = self.get_all_modules()
        return {
            k: v for k, v in all_modules.items()
            if v.get("category") == category
        }

    def get_default_modules(self, paper_type: str = "research") -> List[str]:
        """
        Get default module list for a paper type.

        Args:
            paper_type: "research" or "review"

        Returns:
            List of module keys
        """
        if self._default_prompts:
            if paper_type == "review":
                return self._default_prompts.get("default_review_modules", [])
            return self._default_prompts.get("default_research_modules", [])
        return []

    def save_custom_prompt(self, module_key: str, template: str, metadata: Optional[Dict] = None) -> bool:
        """
        Save a custom prompt for a module.

        Args:
            module_key: Key of the module to customize
            template: New template string
            metadata: Optional metadata (name, description, etc.)

        Returns:
            True if saved successfully
        """
        custom_path = os.path.join(self.prompts_dir, "custom_prompts.json")

        # Load existing custom prompts or create new
        if os.path.exists(custom_path):
            with open(custom_path, "r", encoding="utf-8") as f:
                custom_data = json.load(f)
        else:
            custom_data = {"version": "1.0.0", "modules": {}}

        # Get original module for reference
        original_module = self.get_module(module_key, use_custom=False)

        # Update or create custom module
        if module_key not in custom_data["modules"]:
            custom_data["modules"][module_key] = {}

        custom_data["modules"][module_key]["key"] = module_key
        custom_data["modules"][module_key]["template"] = template

        # Copy metadata from original if not provided
        if metadata:
            custom_data["modules"][module_key].update(metadata)
        elif original_module:
            for field in ["name", "category", "description"]:
                if field in original_module:
                    custom_data["modules"][module_key][field] = original_module[field]

        # Add timestamp
        from datetime import datetime
        custom_data["modules"][module_key]["modified_at"] = datetime.now().isoformat()

        # Save to file
        with open(custom_path, "w", encoding="utf-8") as f:
            json.dump(custom_data, f, ensure_ascii=False, indent=2)

        # Reload prompts
        self._load_prompts()
        return True

    def reset_custom_prompt(self, module_key: str) -> bool:
        """
        Reset a custom prompt to default.

        Args:
            module_key: Key of the module to reset

        Returns:
            True if reset successfully
        """
        custom_path = os.path.join(self.prompts_dir, "custom_prompts.json")

        if not os.path.exists(custom_path):
            return False

        with open(custom_path, "r", encoding="utf-8") as f:
            custom_data = json.load(f)

        if module_key in custom_data.get("modules", {}):
            del custom_data["modules"][module_key]

            # Save updated custom prompts
            with open(custom_path, "w", encoding="utf-8") as f:
                json.dump(custom_data, f, ensure_ascii=False, indent=2)

            # Reload prompts
            self._load_prompts()
            return True

        return False

    def get_custom_prompts_summary(self) -> Dict[str, Any]:
        """
        Get summary of custom prompts.

        Returns:
            Dictionary with custom prompt information
        """
        if not self._custom_prompts:
            return {"count": 0, "modules": []}

        modules = self._custom_prompts.get("modules", {})
        return {
            "count": len(modules),
            "modules": [
                {
                    "key": k,
                    "name": v.get("name", k),
                    "modified_at": v.get("modified_at")
                }
                for k, v in modules.items()
            ]
        }


# Singleton instance for global use
_prompt_manager_instance: Optional[PromptManager] = None


def get_prompt_manager() -> PromptManager:
    """Get or create the global prompt manager instance."""
    global _prompt_manager_instance
    if _prompt_manager_instance is None:
        _prompt_manager_instance = PromptManager()
    return _prompt_manager_instance


def get_module_template(module_key: str, use_custom: bool = True) -> str:
    """Convenience function to get a module template."""
    return get_prompt_manager().get_module_template(module_key, use_custom)


def get_all_modules() -> Dict[str, Dict[str, Any]]:
    """Convenience function to get all modules."""
    return get_prompt_manager().get_all_modules()


def get_default_modules(paper_type: str = "research") -> List[str]:
    """Convenience function to get default modules."""
    return get_prompt_manager().get_default_modules(paper_type)
