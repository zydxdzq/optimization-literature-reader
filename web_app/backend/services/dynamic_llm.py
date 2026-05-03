"""Dynamic LLM client that uses database configuration."""

import json
import requests
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from models.llm_config import LLMConfigManager, LLMConfig


class DynamicLLMClient:
    """LLM client that uses database configuration."""

    def __init__(self, db: Session = None):
        self.db = db
        self.config = None
        self._load_config()

    def _load_config(self):
        """Load active configuration from database."""
        if self.db:
            manager = LLMConfigManager(self.db)
            self.config = manager.get_active_config()

    def _ensure_config(self):
        """Ensure configuration is loaded."""
        if not self.config:
            raise ValueError("没有激活的LLM配置，请先配置模型")

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Call chat completion API with current configuration.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Override temperature from config
            max_tokens: Override max_tokens from config
            timeout: Override timeout from config

        Returns:
            API response dict
        """
        self._ensure_config()

        # Build request based on provider
        if self.config.provider == "claude":
            return self._call_claude(messages, temperature, max_tokens, timeout)
        else:
            # Default to OpenAI-compatible format
            return self._call_openai_compatible(messages, temperature, max_tokens, timeout)

    def _call_openai_compatible(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float],
        max_tokens: Optional[int],
        timeout: Optional[int]
    ) -> Dict[str, Any]:
        """Call OpenAI-compatible API."""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}"
        }

        # Add extra headers if configured
        if self.config.extra_headers:
            try:
                extra = json.loads(self.config.extra_headers)
                headers.update(extra)
            except:
                pass

        payload = {
            "model": self.config.model_name,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.config.temperature,
        }

        # Add max_tokens if specified
        max_tok = max_tokens or self.config.max_tokens
        if max_tok:
            payload["max_tokens"] = max_tok

        # Add extra body if configured
        if self.config.extra_body:
            try:
                extra = json.loads(self.config.extra_body)
                payload.update(extra)
            except:
                pass

        try:
            response = requests.post(
                self.config.api_url,
                headers=headers,
                json=payload,
                timeout=timeout or self.config.timeout or 60
            )

            if response.status_code != 200:
                return {
                    "error": f"API请求失败 (HTTP {response.status_code}): {response.text[:500]}"
                }

            return response.json()

        except requests.exceptions.Timeout:
            return {"error": "API请求超时，请检查网络或增加超时时间"}
        except requests.exceptions.ConnectionError:
            return {"error": "无法连接到API服务器，请检查URL是否正确"}
        except Exception as e:
            return {"error": f"请求异常: {str(e)}"}

    def _call_claude(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float],
        max_tokens: Optional[int],
        timeout: Optional[int]
    ) -> Dict[str, Any]:
        """Call Anthropic Claude API."""
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.config.api_key,
            "anthropic-version": "2023-06-01"
        }

        # Convert messages to Claude format if needed
        # Claude uses a different message format
        claude_messages = []
        system_message = None

        for msg in messages:
            if msg["role"] == "system":
                system_message = msg["content"]
            else:
                claude_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

        payload = {
            "model": self.config.model_name,
            "messages": claude_messages,
            "max_tokens": max_tokens or self.config.max_tokens or 4096,
            "temperature": temperature if temperature is not None else self.config.temperature,
        }

        if system_message:
            payload["system"] = system_message

        try:
            response = requests.post(
                self.config.api_url,
                headers=headers,
                json=payload,
                timeout=timeout or self.config.timeout or 60
            )

            if response.status_code != 200:
                return {
                    "error": f"Claude API请求失败 (HTTP {response.status_code}): {response.text[:500]}"
                }

            # Convert Claude response to OpenAI-compatible format
            claude_data = response.json()

            # Extract content from Claude response
            content = ""
            if "content" in claude_data and len(claude_data["content"]) > 0:
                for item in claude_data["content"]:
                    if item.get("type") == "text":
                        content += item.get("text", "")

            # Convert to OpenAI format
            return {
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "content": content
                    },
                    "finish_reason": claude_data.get("stop_reason", "stop"),
                    "index": 0
                }],
                "model": claude_data.get("model", self.config.model_name),
                "usage": claude_data.get("usage", {})
            }

        except requests.exceptions.Timeout:
            return {"error": "Claude API请求超时"}
        except requests.exceptions.ConnectionError:
            return {"error": "无法连接到Claude API服务器"}
        except Exception as e:
            return {"error": f"Claude请求异常: {str(e)}"}

    def _extract_answer_text(self, response_json: Dict[str, Any]) -> str:
        """Extract answer text from response (compatible with original LLMClient)."""
        if not isinstance(response_json, dict):
            return str(response_json)

        choices = response_json.get("choices")
        if isinstance(choices, list) and choices:
            first_choice = choices[0]
            if isinstance(first_choice, dict):
                message = first_choice.get("message")
                if isinstance(message, dict):
                    content = message.get("content")
                    if content:
                        return content

                # Fallback for other formats
                text = first_choice.get("text")
                if isinstance(text, str) and text.strip():
                    return text

        # Check for error
        if "error" in response_json:
            return f"错误: {response_json['error']}"

        return json.dumps(response_json, ensure_ascii=False)

    def get_config_info(self) -> Optional[Dict[str, Any]]:
        """Get current configuration info."""
        if not self.config:
            return None

        return {
            "id": self.config.id,
            "name": self.config.name,
            "provider": self.config.provider,
            "model_name": self.config.model_name,
            "is_active": self.config.is_active
        }
