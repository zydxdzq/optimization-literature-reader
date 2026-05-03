"""LLM Configuration API routes."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from models.database import get_db
from models.llm_config import LLMConfigManager, LLMConfig

router = APIRouter(prefix="/api/llm-configs", tags=["llm-config"])


# Pydantic schemas
class LLMConfigCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    provider: str = Field(..., description="Provider type: openai, claude, azure, etc.")
    api_key: str = Field(..., min_length=1)
    api_url: str = Field(..., min_length=1)
    model_name: str = Field(..., min_length=1)
    api_version: Optional[str] = None
    organization_id: Optional[str] = None
    temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096, ge=1, le=8192)
    timeout: int = Field(default=60, ge=1, le=300)
    extra_headers: Optional[str] = None
    extra_body: Optional[str] = None
    description: Optional[str] = None
    is_active: bool = False
    is_default: bool = False


class LLMConfigUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    provider: Optional[str] = None
    api_key: Optional[str] = None
    api_url: Optional[str] = None
    model_name: Optional[str] = None
    api_version: Optional[str] = None
    organization_id: Optional[str] = None
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(None, ge=1, le=8192)
    timeout: Optional[int] = Field(None, ge=1, le=300)
    extra_headers: Optional[str] = None
    extra_body: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None


class LLMConfigResponse(BaseModel):
    id: int
    name: str
    provider: str
    api_url: str
    model_name: str
    temperature: float
    max_tokens: int
    timeout: int
    is_active: bool
    is_default: bool
    description: Optional[str]
    created_at: str
    updated_at: str
    last_test_status: Optional[str]
    last_test_message: Optional[str]

    class Config:
        from_attributes = True


class TestResult(BaseModel):
    success: bool
    message: str


class ProviderTemplate(BaseModel):
    name: str
    api_url: str
    model_options: List[str]


@router.get("/providers", response_model=dict)
async def get_provider_templates():
    """Get available provider templates with default configurations."""
    manager = LLMConfigManager(next(get_db()))
    return manager.get_provider_templates()


@router.get("", response_model=List[LLMConfigResponse])
async def list_configs(db: Session = Depends(get_db)):
    """List all LLM configurations."""
    manager = LLMConfigManager(db)
    configs = manager.get_all_configs()

    result = []
    for config in configs:
        # Mask API key for security
        result.append({
            "id": config.id,
            "name": config.name,
            "provider": config.provider,
            "api_url": config.api_url,
            "model_name": config.model_name,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "timeout": config.timeout,
            "is_active": config.is_active,
            "is_default": config.is_default,
            "description": config.description,
            "created_at": config.created_at.isoformat() if config.created_at else None,
            "updated_at": config.updated_at.isoformat() if config.updated_at else None,
            "last_test_status": config.last_test_status,
            "last_test_message": config.last_test_message
        })

    return result


@router.get("/active", response_model=Optional[LLMConfigResponse])
async def get_active_config(db: Session = Depends(get_db)):
    """Get currently active configuration."""
    manager = LLMConfigManager(db)
    config = manager.get_active_config()

    if not config:
        return None

    return {
        "id": config.id,
        "name": config.name,
        "provider": config.provider,
        "api_url": config.api_url,
        "model_name": config.model_name,
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
        "timeout": config.timeout,
        "is_active": config.is_active,
        "is_default": config.is_default,
        "description": config.description,
        "created_at": config.created_at.isoformat() if config.created_at else None,
        "updated_at": config.updated_at.isoformat() if config.updated_at else None,
        "last_test_status": config.last_test_status,
        "last_test_message": config.last_test_message
    }


@router.post("", response_model=LLMConfigResponse)
async def create_config(config: LLMConfigCreate, db: Session = Depends(get_db)):
    """Create a new LLM configuration."""
    manager = LLMConfigManager(db)

    try:
        new_config = manager.create_config(config.dict())
        return {
            "id": new_config.id,
            "name": new_config.name,
            "provider": new_config.provider,
            "api_url": new_config.api_url,
            "model_name": new_config.model_name,
            "temperature": new_config.temperature,
            "max_tokens": new_config.max_tokens,
            "timeout": new_config.timeout,
            "is_active": new_config.is_active,
            "is_default": new_config.is_default,
            "description": new_config.description,
            "created_at": new_config.created_at.isoformat() if new_config.created_at else None,
            "updated_at": new_config.updated_at.isoformat() if new_config.updated_at else None,
            "last_test_status": new_config.last_test_status,
            "last_test_message": new_config.last_test_message
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{config_id}", response_model=LLMConfigResponse)
async def get_config(config_id: int, db: Session = Depends(get_db)):
    """Get a specific configuration."""
    manager = LLMConfigManager(db)
    config = manager.get_config(config_id)

    if not config:
        raise HTTPException(status_code=404, detail="Configuration not found")

    return {
        "id": config.id,
        "name": config.name,
        "provider": config.provider,
        "api_url": config.api_url,
        "model_name": config.model_name,
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
        "timeout": config.timeout,
        "is_active": config.is_active,
        "is_default": config.is_default,
        "description": config.description,
        "created_at": config.created_at.isoformat() if config.created_at else None,
        "updated_at": config.updated_at.isoformat() if config.updated_at else None,
        "last_test_status": config.last_test_status,
        "last_test_message": config.last_test_message
    }


@router.put("/{config_id}", response_model=LLMConfigResponse)
async def update_config(
    config_id: int,
    config_update: LLMConfigUpdate,
    db: Session = Depends(get_db)
):
    """Update an existing configuration."""
    manager = LLMConfigManager(db)

    # Filter out None values
    update_data = {k: v for k, v in config_update.dict().items() if v is not None}

    updated = manager.update_config(config_id, update_data)
    if not updated:
        raise HTTPException(status_code=404, detail="Configuration not found")

    return {
        "id": updated.id,
        "name": updated.name,
        "provider": updated.provider,
        "api_url": updated.api_url,
        "model_name": updated.model_name,
        "temperature": updated.temperature,
        "max_tokens": updated.max_tokens,
        "timeout": updated.timeout,
        "is_active": updated.is_active,
        "is_default": updated.is_default,
        "description": updated.description,
        "created_at": updated.created_at.isoformat() if updated.created_at else None,
        "updated_at": updated.updated_at.isoformat() if updated.updated_at else None,
        "last_test_status": updated.last_test_status,
        "last_test_message": updated.last_test_message
    }


@router.delete("/{config_id}")
async def delete_config(config_id: int, db: Session = Depends(get_db)):
    """Delete a configuration."""
    manager = LLMConfigManager(db)
    success = manager.delete_config(config_id)

    if not success:
        raise HTTPException(status_code=404, detail="Configuration not found")

    return {"message": "Configuration deleted successfully"}


@router.post("/{config_id}/activate", response_model=LLMConfigResponse)
async def activate_config(config_id: int, db: Session = Depends(get_db)):
    """Activate a specific configuration."""
    manager = LLMConfigManager(db)
    config = manager.activate_config(config_id)

    if not config:
        raise HTTPException(status_code=404, detail="Configuration not found")

    return {
        "id": config.id,
        "name": config.name,
        "provider": config.provider,
        "api_url": config.api_url,
        "model_name": config.model_name,
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
        "timeout": config.timeout,
        "is_active": config.is_active,
        "is_default": config.is_default,
        "description": config.description,
        "created_at": config.created_at.isoformat() if config.created_at else None,
        "updated_at": config.updated_at.isoformat() if config.updated_at else None,
        "last_test_status": config.last_test_status,
        "last_test_message": config.last_test_message
    }


@router.post("/{config_id}/test", response_model=TestResult)
async def test_config(config_id: int, db: Session = Depends(get_db)):
    """Test a configuration by making a simple API call."""
    manager = LLMConfigManager(db)
    result = manager.test_config(config_id)
    return TestResult(**result)


@router.post("/{config_id}/export")
async def export_config(config_id: int, db: Session = Depends(get_db)):
    """Export configuration (without API key)."""
    manager = LLMConfigManager(db)
    config_data = manager.export_config(config_id)

    if not config_data:
        raise HTTPException(status_code=404, detail="Configuration not found")

    return config_data


@router.post("/import")
async def import_config(
    config_data: dict,
    api_key: str,
    db: Session = Depends(get_db)
):
    """Import a configuration."""
    manager = LLMConfigManager(db)

    try:
        new_config = manager.import_config(config_data, api_key)
        return {
            "id": new_config.id,
            "name": new_config.name,
            "message": "Configuration imported successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
