from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import dotenv_values

# 约定项目根目录：当前配置文件所在目录的上一级目录。
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUNTIME_ROOT = Path.cwd()
ENV_SOURCE_MAP: Dict[str, str] = {}
ENV_PATH_MAP: Dict[str, str] = {}
DEFAULT_MAX_WORKERS = max(1, os.cpu_count() or 1)


def _is_truthy(value: Optional[str]) -> bool:
    """判断字符串是否为真值。"""
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _read_env_file(path: Path) -> Dict[str, str]:
    """读取 .env 文件，返回键值对。"""
    if not path.exists() or not path.is_file():
        return {}
    try:
        loaded = dotenv_values(path)
    except OSError:
        return {}

    normalized: Dict[str, str] = {}
    for key, value in loaded.items():
        if key is None or value is None:
            continue
        normalized[str(key)] = str(value)
    return normalized


def _resolve_custom_env_file(
    runtime_values: Dict[str, str],
    project_values: Dict[str, str],
    system_values: Dict[str, str],
) -> Optional[Path]:
    """解析 LLM_ENV_FILE 指定的自定义环境文件路径。"""
    raw = (
        runtime_values.get("LLM_ENV_FILE")
        or project_values.get("LLM_ENV_FILE")
        or system_values.get("LLM_ENV_FILE")
    )
    if not raw or not raw.strip():
        return None
    path = Path(raw.strip()).expanduser()
    if not path.is_absolute():
        path = RUNTIME_ROOT / path
    return path.resolve()


def _print_env_debug() -> None:
    """在调试模式下输出关键配置来源。"""
    if not _is_truthy(os.getenv("LLM_CONFIG_DEBUG")):
        return

    debug_keys = [
        "LLM_API_URL",
        "LLM_MODEL",
        "LLM_API_KEY",
        "LLM_API_KEY_FILE",
        "LLM_ENV_FILE",
    ]
    print("[配置调试] 当前生效配置：")
    for key in debug_keys:
        value = os.getenv(key, "")
        source = ENV_SOURCE_MAP.get(key, "系统环境变量")
        source_path = ENV_PATH_MAP.get(key, "")
        if key == "LLM_API_KEY" and value:
            value = "***已设置***"
        if not value:
            value = "<未设置>"
        if source_path:
            print(f"[配置调试] {key} = {value} (来源: {source} -> {source_path})")
        else:
            print(f"[配置调试] {key} = {value} (来源: {source})")


def _load_dotenv_layers() -> None:
    """按优先级加载 .env 文件，并覆盖同名系统环境变量。

    优先级（高 -> 低）：
    1. LLM_ENV_FILE 指定路径
    2. 当前运行目录 .env
    3. 项目根目录 .env
    4. 系统环境变量
    """
    global ENV_SOURCE_MAP, ENV_PATH_MAP

    system_values = dict(os.environ)
    project_env = (PROJECT_ROOT / ".env").resolve()
    runtime_env = (RUNTIME_ROOT / ".env").resolve()

    project_values = _read_env_file(project_env)
    runtime_values = _read_env_file(runtime_env)
    custom_env = _resolve_custom_env_file(runtime_values, project_values, system_values)
    custom_values = _read_env_file(custom_env) if custom_env else {}

    merged_values: Dict[str, str] = {}
    source_map: Dict[str, str] = {}
    path_map: Dict[str, str] = {}

    layers = [
        (project_values, "项目根目录 .env", str(project_env)),
        (runtime_values, "当前运行目录 .env", str(runtime_env)),
        (custom_values, "LLM_ENV_FILE 指定 .env", str(custom_env) if custom_env else ""),
    ]
    for values, source_name, source_path in layers:
        for key, value in values.items():
            merged_values[key] = value
            source_map[key] = source_name
            path_map[key] = source_path

    for key, value in merged_values.items():
        os.environ[key] = value

    ENV_SOURCE_MAP = source_map
    ENV_PATH_MAP = path_map
    _print_env_debug()


_load_dotenv_layers()


def _get_int(name: str, default: int) -> int:
    """读取整数配置，失败时回落到默认值。"""
    value = os.getenv(name)
    if value is None or value == "":
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _get_float(name: str, default: float) -> float:
    """读取浮点数配置，失败时回落到默认值。"""
    value = os.getenv(name)
    if value is None or value == "":
        return default
    try:
        return float(value)
    except ValueError:
        return default


def _clamp(value: float, min_value: float, max_value: float) -> float:
    """将数值限制在指定范围内。"""
    return max(min_value, min(max_value, value))


def _get_json_dict(name: str, default: Dict[str, Any]) -> Dict[str, Any]:
    """读取 JSON 字典配置，解析失败时回落到默认值。"""
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default

    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return default

    if not isinstance(parsed, dict):
        return default

    normalized: Dict[str, Any] = {}
    for key, item in parsed.items():
        normalized[str(key)] = item
    return normalized


def _read_secret_from_file(path_value: str) -> Optional[str]:
    """从本地文件读取 API Key。"""
    key_file = Path(path_value).expanduser()
    if not key_file.is_absolute():
        key_file = RUNTIME_ROOT / key_file
    if not key_file.exists() or not key_file.is_file():
        key_file = PROJECT_ROOT / Path(path_value).expanduser()
    if not key_file.exists() or not key_file.is_file():
        return None

    try:
        content = key_file.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return content or None


def _read_secret_from_keyring(service: str, username: str) -> Optional[str]:
    """从系统钥匙串读取 API Key（可选能力，需要安装 keyring）。"""
    try:
        import keyring
    except Exception:
        return None

    try:
        secret = keyring.get_password(service, username)
    except Exception:
        return None

    if secret is None:
        return None
    secret = secret.strip()
    return secret or None


def _read_secret_from_command(command: str) -> Optional[str]:
    """从外部命令读取 API Key（例如密码管理器 CLI）。"""
    try:
        completed = subprocess.run(
            command,
            shell=True,
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError:
        return None

    if completed.returncode != 0:
        return None
    secret = completed.stdout.strip()
    return secret or None


def _resolve_api_key() -> Optional[str]:
    """按优先级解析 API Key。

    优先级：
    1. 环境变量 LLM_API_KEY
    2. 文件 LLM_API_KEY_FILE
    3. 系统钥匙串 LLM_KEYRING_SERVICE + LLM_KEYRING_USERNAME
    4. 外部命令 LLM_API_KEY_COMMAND
    """
    direct = os.getenv("LLM_API_KEY")
    if direct and direct.strip():
        return direct.strip()

    key_file = os.getenv("LLM_API_KEY_FILE")
    if key_file:
        file_secret = _read_secret_from_file(key_file)
        if file_secret:
            return file_secret

    keyring_service = os.getenv("LLM_KEYRING_SERVICE")
    keyring_user = os.getenv("LLM_KEYRING_USERNAME")
    if keyring_service and keyring_user:
        keyring_secret = _read_secret_from_keyring(keyring_service, keyring_user)
        if keyring_secret:
            return keyring_secret

    command = os.getenv("LLM_API_KEY_COMMAND")
    if command:
        command_secret = _read_secret_from_command(command)
        if command_secret:
            return command_secret

    return None


class Config:
    """项目运行配置。

    设计目标：
    1. 统一管理 API、并发、输入输出等参数。
    2. 支持多种安全密钥来源，降低明文存储风险。
    3. 通过环境变量覆盖，避免在代码中硬编码路径或平台参数。
    """

    LLM_API_KEY = _resolve_api_key()
    LLM_API_URL = os.getenv("LLM_API_URL", "https://api.deepseek.com/v1/chat/completions")
    LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-reasoner")
    LLM_CONFIG_DEBUG = _is_truthy(os.getenv("LLM_CONFIG_DEBUG"))
    LLM_AUTH_HEADER_NAME = os.getenv("LLM_AUTH_HEADER_NAME", "Authorization")
    LLM_AUTH_HEADER_PREFIX = os.getenv("LLM_AUTH_HEADER_PREFIX", "Bearer")
    LLM_EXTRA_HEADERS_JSON = _get_json_dict("LLM_EXTRA_HEADERS_JSON", {})
    LLM_EXTRA_BODY_JSON = _get_json_dict("LLM_EXTRA_BODY_JSON", {})

    TEMPERATURE = _get_float("LLM_TEMPERATURE", 1.0)
    API_TIMEOUT = _get_int("LLM_TIMEOUT", 60)
    API_MAX_TOKENS = _get_int("LLM_MAX_TOKENS", 20000)

    MAX_WORKERS = _get_int("MAX_WORKERS", DEFAULT_MAX_WORKERS)
    EXECUTOR_TYPE = os.getenv("EXECUTOR_TYPE", "threading").lower()

    SEND_MODE = os.getenv("SEND_MODE", "text").lower()  # 发送模式：text 或 base64
    MAX_CONTEXT_CHARS = _get_int("MAX_CONTEXT_CHARS", 60000)
    MAX_BASE64_BYTES = _get_int("MAX_BASE64_BYTES", 2000000)
    AGGREGATE_CONTEXT_CHARS = _get_int("AGGREGATE_CONTEXT_CHARS", 200000)
    QUESTION_EXECUTION_MODE = os.getenv("QUESTION_EXECUTION_MODE", "sequential").lower()
    WEB_SEARCH_ENABLED = os.getenv("WEB_SEARCH_ENABLED", "false").lower() in {"1", "true", "yes", "on"}
    WEB_SEARCH_TOP_K = _get_int("WEB_SEARCH_TOP_K", 5)
    WEB_SEARCH_TIMEOUT = _get_int("WEB_SEARCH_TIMEOUT", 15)
    STRICTNESS = _clamp(_get_float("STRICTNESS", 1.0), 0.0, 1.0)

    # 统一默认输出文件（结果与历史合并写入），默认相对当前运行目录。
    OUTPUT_FILE = os.getenv("OUTPUT_FILE", "conversation_history.md")
    # 问题文件是输入源，不是输出目标，默认相对当前运行目录。
    QUESTIONS_FILE = os.getenv("QUESTIONS_FILE", "questions.txt")

    SUPPORTED_EXTENSIONS = {
        ".txt",
        ".md",
        ".pdf",
        ".docx",
        ".xlsx",
        ".pptx",
    }

    MAX_CONTENT_LENGTH = _get_int("MAX_CONTENT_LENGTH", 5000)

    @classmethod
    def validate(cls) -> None:
        """校验关键配置，尽早失败并给出明确提示。"""
        if not cls.LLM_API_KEY:
            raise ValueError(
                "未找到 API Key。请配置以下任一方式：\n"
                "1) LLM_API_KEY（环境变量）\n"
                "2) LLM_API_KEY_FILE（密钥文件路径）\n"
                "3) LLM_KEYRING_SERVICE + LLM_KEYRING_USERNAME（系统钥匙串）\n"
                "4) LLM_API_KEY_COMMAND（外部命令获取）"
            )

        if not cls.LLM_API_URL:
            raise ValueError("LLM_API_URL 不能为空。")

        if not cls.LLM_API_URL.startswith(("http://", "https://")):
            raise ValueError("LLM_API_URL 必须以 http:// 或 https:// 开头。")

        if cls.SEND_MODE not in {"text", "base64"}:
            raise ValueError("SEND_MODE 仅支持 text 或 base64")

        if cls.EXECUTOR_TYPE != "threading":
            raise ValueError("EXECUTOR_TYPE 当前仅支持 threading")

        if cls.QUESTION_EXECUTION_MODE not in {"sequential", "parallel"}:
            raise ValueError("QUESTION_EXECUTION_MODE 仅支持 sequential 或 parallel")

        if cls.MAX_WORKERS <= 0:
            raise ValueError("MAX_WORKERS 必须大于 0")

        if cls.API_TIMEOUT <= 0:
            raise ValueError("LLM_TIMEOUT 必须大于 0")

        if cls.WEB_SEARCH_TOP_K <= 0:
            raise ValueError("WEB_SEARCH_TOP_K 必须大于 0")

        if cls.WEB_SEARCH_TIMEOUT <= 0:
            raise ValueError("WEB_SEARCH_TIMEOUT 必须大于 0")

        if not str(cls.OUTPUT_FILE).strip():
            raise ValueError("OUTPUT_FILE 不能为空")

        if not str(cls.QUESTIONS_FILE).strip():
            raise ValueError("QUESTIONS_FILE 不能为空")
