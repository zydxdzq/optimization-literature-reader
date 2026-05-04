"""Prompt management API routes."""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prompts import PromptManager

router = APIRouter(prefix="/api/prompts", tags=["prompts"])

# Initialize prompt manager
# Get the backend directory (parent of api directory)
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
prompts_dir = os.path.join(backend_dir, "prompts")
prompt_manager = PromptManager(prompts_dir)


# Pydantic schemas
class PromptModuleResponse(BaseModel):
    """Schema for prompt module response."""
    key: str
    name: str
    category: str
    description: str
    template: str
    is_customized: bool = False
    modified_at: Optional[str] = None


class PromptModuleUpdate(BaseModel):
    """Schema for updating a prompt module."""
    template: str = Field(..., min_length=1, description="New template content")
    name: Optional[str] = None
    description: Optional[str] = None


class PromptCategoryResponse(BaseModel):
    """Schema for prompt category."""
    name: str
    modules: List[str]


class PromptSummaryResponse(BaseModel):
    """Schema for prompts summary."""
    total_modules: int
    custom_modules: int
    categories: List[str]


@router.get("/modules")
async def list_all_modules():
    """
    Get all available prompt modules.

    Returns a list of all modules with their templates.
    If a custom prompt exists, it will be returned; otherwise the default is used.
    """
    try:
        modules = prompt_manager.get_all_modules()
        custom_summary = prompt_manager.get_custom_prompts_summary()
        custom_keys = {m["key"] for m in custom_summary.get("modules", [])}

        result = []
        for key, module in modules.items():
            # Get custom module if exists
            custom_module = None
            if key in custom_keys:
                custom_module = prompt_manager.get_module(key, use_custom=True)

            result.append({
                "key": key,
                "name": custom_module.get("name", module.get("name", key)) if custom_module else module.get("name", key),
                "category": module.get("category", "其他"),
                "description": (custom_module.get("description", module.get("description", ""))
                              if custom_module else module.get("description", "")),
                "template": (custom_module.get("template", module.get("template", ""))
                           if custom_module else module.get("template", "")),
                "is_customized": key in custom_keys,
                "modified_at": custom_module.get("modified_at") if custom_module else None
            })

        return result
    except Exception as e:
        import traceback
        print(f"Error in list_all_modules: {e}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/modules/{module_key}", response_model=Dict[str, Any])
async def get_module(module_key: str, compare: bool = False):
    """
    Get a specific prompt module.

    Args:
        module_key: The key of the module to retrieve
        compare: If True, returns both default and custom versions for comparison

    Returns:
        Module details, optionally including both default and custom versions
    """
    default_module = prompt_manager.get_module(module_key, use_custom=False)
    if not default_module:
        raise HTTPException(status_code=404, detail=f"Module '{module_key}' not found")

    custom_module = prompt_manager.get_module(module_key, use_custom=True)
    is_customized = custom_module != default_module

    if compare:
        return {
            "key": module_key,
            "default": {
                "name": default_module.get("name", module_key),
                "category": default_module.get("category", "其他"),
                "description": default_module.get("description", ""),
                "template": default_module.get("template", "")
            },
            "custom": {
                "name": custom_module.get("name", default_module.get("name", module_key)),
                "category": custom_module.get("category", default_module.get("category", "其他")),
                "description": custom_module.get("description", default_module.get("description", "")),
                "template": custom_module.get("template", default_module.get("template", "")),
                "modified_at": custom_module.get("modified_at")
            } if is_customized else None,
            "is_customized": is_customized
        }

    return PromptModuleResponse(
        key=module_key,
        name=custom_module.get("name", default_module.get("name", module_key)),
        category=custom_module.get("category", default_module.get("category", "其他")),
        description=custom_module.get("description", default_module.get("description", "")),
        template=custom_module.get("template", default_module.get("template", "")),
        is_customized=is_customized,
        modified_at=custom_module.get("modified_at") if is_customized else None
    )


@router.get("/categories", response_model=List[PromptCategoryResponse])
async def list_categories():
    """
    Get all prompt categories and their modules.

    Returns a list of categories with the module keys in each category.
    """
    modules = prompt_manager.get_all_modules()

    # Group by category
    categories = {}
    for key, module in modules.items():
        category = module.get("category", "其他")
        if category not in categories:
            categories[category] = []
        categories[category].append(key)

    return [
        PromptCategoryResponse(name=cat, modules=mods)
        for cat, mods in categories.items()
    ]


@router.get("/categories/{category_name}", response_model=List[PromptModuleResponse])
async def get_modules_by_category(category_name: str):
    """
    Get all modules in a specific category.

    Args:
        category_name: Category name (e.g., "基础信息", "核心分析", "综述特有")
    """
    modules = prompt_manager.get_modules_by_category(category_name)
    custom_summary = prompt_manager.get_custom_prompts_summary()
    custom_keys = {m["key"] for m in custom_summary.get("modules", [])}

    if not modules:
        raise HTTPException(status_code=404, detail=f"Category '{category_name}' not found")

    result = []
    for key, module in modules.items():
        custom_module = prompt_manager.get_module(key, use_custom=True) if key in custom_keys else None

        result.append(PromptModuleResponse(
            key=key,
            name=custom_module.get("name", module.get("name", key)),
            category=module.get("category", category_name),
            description=custom_module.get("description", module.get("description", "")),
            template=custom_module.get("template", module.get("template", "")),
            is_customized=key in custom_keys,
            modified_at=custom_module.get("modified_at") if custom_module else None
        ))

    return result


@router.put("/modules/{module_key}", response_model=PromptModuleResponse)
async def update_module(module_key: str, update: PromptModuleUpdate):
    """
    Update a prompt module with a custom template.

    The custom template will be saved and used in future analysis requests.
    The default template in default_prompts.json remains unchanged.
    """
    # Check if module exists
    default_module = prompt_manager.get_module(module_key, use_custom=False)
    if not default_module:
        raise HTTPException(status_code=404, detail=f"Module '{module_key}' not found")

    # Prepare metadata
    metadata = {}
    if update.name:
        metadata["name"] = update.name
    if update.description:
        metadata["description"] = update.description

    # Save custom prompt
    success = prompt_manager.save_custom_prompt(
        module_key=module_key,
        template=update.template,
        metadata=metadata if metadata else None
    )

    if not success:
        raise HTTPException(status_code=500, detail="Failed to save custom prompt")

    # Return updated module
    custom_module = prompt_manager.get_module(module_key, use_custom=True)
    return PromptModuleResponse(
        key=module_key,
        name=custom_module.get("name", default_module.get("name", module_key)),
        category=custom_module.get("category", default_module.get("category", "其他")),
        description=custom_module.get("description", default_module.get("description", "")),
        template=custom_module.get("template", update.template),
        is_customized=True,
        modified_at=custom_module.get("modified_at")
    )


@router.delete("/modules/{module_key}")
async def reset_module(module_key: str):
    """
    Reset a custom prompt module to its default.

    Removes the custom version from custom_prompts.json.
    """
    default_module = prompt_manager.get_module(module_key, use_custom=False)
    if not default_module:
        raise HTTPException(status_code=404, detail=f"Module '{module_key}' not found")

    success = prompt_manager.reset_custom_prompt(module_key)

    if not success:
        raise HTTPException(status_code=400, detail=f"Module '{module_key}' does not have a custom version")

    return {"message": f"Module '{module_key}' reset to default successfully"}


@router.get("/summary", response_model=PromptSummaryResponse)
async def get_summary():
    """
    Get a summary of all prompts.

    Returns total module count, custom module count, and category list.
    """
    modules = prompt_manager.get_all_modules()
    custom_summary = prompt_manager.get_custom_prompts_summary()

    # Get unique categories
    categories = set()
    for module in modules.values():
        categories.add(module.get("category", "其他"))

    return PromptSummaryResponse(
        total_modules=len(modules),
        custom_modules=custom_summary.get("count", 0),
        categories=sorted(list(categories))
    )


@router.get("/custom", response_model=Dict[str, Any])
async def get_custom_prompts_info():
    """
    Get information about custom prompts.

    Returns a list of modules that have been customized.
    """
    return prompt_manager.get_custom_prompts_summary()


@router.post("/modules/{module_key}/preview")
async def preview_module_prompt(module_key: str, document_content: Optional[str] = None):
    """
    Preview how a prompt module would look in the full prompt.

    Returns the JSON template section for this module.
    """
    module = prompt_manager.get_module(module_key, use_custom=True)
    if not module:
        raise HTTPException(status_code=404, detail=f"Module '{module_key}' not found")

    template = module.get("template", "")

    # Build a preview of how this would appear in the full prompt
    preview = f"{{\n{template}\n}}"

    return {
        "key": module_key,
        "name": module.get("name", module_key),
        "template_preview": preview,
        "character_count": len(template)
    }
