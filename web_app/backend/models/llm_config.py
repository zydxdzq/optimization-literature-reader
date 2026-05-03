"""LLM configuration management models and service."""

import os
from datetime import datetime
from typing import Dict, Any, Optional, List
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Float
from sqlalchemy.orm import Session

from .database import Base, get_db


class LLMConfig(Base):
    """LLM configuration model."""
    __tablename__ = "llm_configs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)  # 配置名称，如"OpenAI-GPT4"
    provider = Column(String(50), nullable=False)  # 提供商: openai, claude, azure, custom

    # API配置
    api_key = Column(Text, nullable=False)  # 加密存储
    api_url = Column(String(500), nullable=False)
    model_name = Column(String(100), nullable=False)

    # 可选配置
    api_version = Column(String(50), nullable=True)  # Azure等需要
    organization_id = Column(String(100), nullable=True)  # OpenAI组织ID

    # 请求参数默认值
    temperature = Column(Float, default=0.3)
    max_tokens = Column(Integer, default=4096)
    timeout = Column(Integer, default=60)

    # 高级配置 (JSON格式存储额外参数)
    extra_headers = Column(Text, nullable=True)
    extra_body = Column(Text, nullable=True)

    # 状态
    is_active = Column(Boolean, default=False)  # 是否为当前使用的配置
    is_default = Column(Boolean, default=False)  # 是否为默认配置

    # 元数据
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    last_tested_at = Column(DateTime, nullable=True)
    last_test_status = Column(String(20), nullable=True)  # success, failed
    last_test_message = Column(Text, nullable=True)


class LLMConfigManager:
    """Manager for LLM configurations."""

    # 预设的提供商配置模板
    PROVIDER_TEMPLATES = {
        "openai": {
            "name": "OpenAI",
            "api_url": "https://api.openai.com/v1/chat/completions",
            "model_options": [
                "gpt-4",
                "gpt-4-turbo",
                "gpt-3.5-turbo",
                "gpt-3.5-turbo-16k"
            ]
        },
        "claude": {
            "name": "Anthropic Claude",
            "api_url": "https://api.anthropic.com/v1/messages",
            "model_options": [
                "claude-3-opus-20240229",
                "claude-3-sonnet-20240229",
                "claude-3-haiku-20240307",
                "claude-3-5-sonnet-20240620"
            ]
        },
        "azure": {
            "name": "Azure OpenAI",
            "api_url": "https://{your-resource}.openai.azure.com/openai/deployments/{deployment}/chat/completions",
            "model_options": [
                "gpt-4",
                "gpt-4-32k",
                "gpt-35-turbo",
                "gpt-35-turbo-16k"
            ]
        },
        "dashscope": {
            "name": "阿里通义千问",
            "api_url": "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
            "model_options": [
                "qwen-turbo",
                "qwen-plus",
                "qwen-max",
                "qwen-max-longcontext"
            ]
        },
        "baidu": {
            "name": "百度文心一言",
            "api_url": "https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat/{model}",
            "model_options": [
                "ernie-bot-4",
                "ernie-bot",
                "ernie-bot-turbo"
            ]
        },
        "zhipu": {
            "name": "智谱AI",
            "api_url": "https://open.bigmodel.cn/api/paas/v4/chat/completions",
            "model_options": [
                "glm-4",
                "glm-4-flash",
                "glm-4-air",
                "glm-3-turbo"
            ]
        },
        "deepseek": {
            "name": "DeepSeek",
            "api_url": "https://api.deepseek.com/chat/completions",
            "model_options": [
                "deepseek-chat",
                "deepseek-coder"
            ]
        },
        "ollama": {
            "name": "Ollama (本地)",
            "api_url": "http://localhost:11434/api/chat",
            "model_options": [
                "llama2",
                "llama3",
                "qwen",
                "mistral",
                "gemma"
            ]
        },
        "custom": {
            "name": "自定义",
            "api_url": "",
            "model_options": []
        }
    }

    def __init__(self, db: Session):
        self.db = db
        self._ensure_default_config()

    def _ensure_default_config(self):
        """Ensure at least one config exists, create from env if needed."""
        count = self.db.query(LLMConfig).count()
        if count == 0:
            # Try to create from environment variables
            self._create_from_env()

    def _create_from_env(self):
        """Create initial config from environment variables."""
        import os

        api_key = os.getenv("LLM_API_KEY", "")
        api_url = os.getenv("LLM_API_URL", "")
        model_name = os.getenv("LLM_MODEL", "gpt-3.5-turbo")

        if api_key and api_url:
            config = LLMConfig(
                name="环境变量配置",
                provider="custom",
                api_key=api_key,
                api_url=api_url,
                model_name=model_name,
                temperature=float(os.getenv("TEMPERATURE", 0.3)),
                max_tokens=int(os.getenv("API_MAX_TOKENS", 4096)),
                timeout=int(os.getenv("API_TIMEOUT", 60)),
                is_active=True,
                is_default=True,
                description="从环境变量自动导入的配置"
            )
            self.db.add(config)
            self.db.commit()

    def get_all_configs(self) -> List[LLMConfig]:
        """Get all LLM configurations."""
        return self.db.query(LLMConfig).order_by(LLMConfig.created_at.desc()).all()

    def get_config(self, config_id: int) -> Optional[LLMConfig]:
        """Get a specific configuration."""
        return self.db.query(LLMConfig).filter(LLMConfig.id == config_id).first()

    def get_active_config(self) -> Optional[LLMConfig]:
        """Get currently active configuration."""
        return self.db.query(LLMConfig).filter(LLMConfig.is_active == True).first()

    def create_config(self, config_data: Dict[str, Any]) -> LLMConfig:
        """Create a new configuration."""
        config = LLMConfig(**config_data)

        # If this is the first config or marked as active, deactivate others
        if config.is_active:
            self._deactivate_all()

        if config.is_default:
            self._unset_default_all()

        self.db.add(config)
        self.db.commit()
        self.db.refresh(config)
        return config

    def update_config(self, config_id: int, config_data: Dict[str, Any]) -> Optional[LLMConfig]:
        """Update an existing configuration."""
        config = self.get_config(config_id)
        if not config:
            return None

        # Handle activation/deactivation
        if config_data.get("is_active") and not config.is_active:
            self._deactivate_all()

        if config_data.get("is_default") and not config.is_default:
            self._unset_default_all()

        # Update fields
        for key, value in config_data.items():
            if hasattr(config, key):
                setattr(config, key, value)

        config.updated_at = datetime.now()
        self.db.commit()
        self.db.refresh(config)
        return config

    def delete_config(self, config_id: int) -> bool:
        """Delete a configuration."""
        config = self.get_config(config_id)
        if not config:
            return False

        self.db.delete(config)
        self.db.commit()

        # If we deleted the active config, activate another one
        if config.is_active:
            remaining = self.db.query(LLMConfig).first()
            if remaining:
                remaining.is_active = True
                self.db.commit()

        return True

    def activate_config(self, config_id: int) -> Optional[LLMConfig]:
        """Activate a specific configuration."""
        config = self.get_config(config_id)
        if not config:
            return None

        self._deactivate_all()
        config.is_active = True
        config.updated_at = datetime.now()
        self.db.commit()
        self.db.refresh(config)
        return config

    def test_config(self, config_id: int) -> Dict[str, Any]:
        """Test a configuration by making a simple API call."""
        config = self.get_config(config_id)
        if not config:
            return {"success": False, "message": "配置不存在"}

        try:
            import requests
            import json

            # Prepare test request based on provider
            headers = {
                "Content-Type": "application/json"
            }

            if config.provider == "claude":
                headers["x-api-key"] = config.api_key
                headers["anthropic-version"] = "2023-06-01"
                payload = {
                    "model": config.model_name,
                    "max_tokens": 10,
                    "messages": [{"role": "user", "content": "Hi"}]
                }
            elif config.provider == "baidu":
                # Baidu needs access token
                payload = {
                    "messages": [{"role": "user", "content": "Hi"}]
                }
            else:
                # OpenAI-compatible format
                headers["Authorization"] = f"Bearer {config.api_key}"
                payload = {
                    "model": config.model_name,
                    "messages": [{"role": "user", "content": "Hi"}],
                    "max_tokens": 10
                }

            # Add extra headers if configured
            if config.extra_headers:
                import json
                extra = json.loads(config.extra_headers)
                headers.update(extra)

            # Make request
            response = requests.post(
                config.api_url,
                headers=headers,
                json=payload,
                timeout=config.timeout or 30
            )

            if response.status_code == 200:
                config.last_test_status = "success"
                config.last_test_message = "连接成功"
                result = {"success": True, "message": "连接成功"}
            else:
                error_msg = f"HTTP {response.status_code}: {response.text[:200]}"
                config.last_test_status = "failed"
                config.last_test_message = error_msg
                result = {"success": False, "message": error_msg}

            config.last_tested_at = datetime.now()
            self.db.commit()
            return result

        except Exception as e:
            error_msg = str(e)
            config.last_test_status = "failed"
            config.last_test_message = error_msg
            config.last_tested_at = datetime.now()
            self.db.commit()
            return {"success": False, "message": error_msg}

    def _deactivate_all(self):
        """Deactivate all configurations."""
        self.db.query(LLMConfig).update({"is_active": False})
        self.db.commit()

    def _unset_default_all(self):
        """Unset default for all configurations."""
        self.db.query(LLMConfig).update({"is_default": False})
        self.db.commit()

    def get_provider_templates(self) -> Dict[str, Any]:
        """Get provider template configurations."""
        return self.PROVIDER_TEMPLATES

    def export_config(self, config_id: int) -> Dict[str, Any]:
        """Export configuration as dictionary (for sharing)."""
        config = self.get_config(config_id)
        if not config:
            return None

        return {
            "name": config.name,
            "provider": config.provider,
            "api_url": config.api_url,
            "model_name": config.model_name,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "timeout": config.timeout,
            "description": config.description
        }

    def import_config(self, config_data: Dict[str, Any], api_key: str) -> LLMConfig:
        """Import configuration from dictionary."""
        config_data["api_key"] = api_key
        config_data["is_active"] = False  # Don't auto-activate imported configs
        return self.create_config(config_data)


def get_llm_config_manager(db: Session = None) -> LLMConfigManager:
    """Get LLM config manager instance."""
    if db is None:
        db = next(get_db())
    return LLMConfigManager(db)
