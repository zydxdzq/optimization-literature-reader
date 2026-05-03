from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app_config import Config


def main() -> None:
    """验证 API Key 是否可读。"""
    Config.validate()
    key = Config.LLM_API_KEY or ""
    print("API Key 读取成功。")
    print(f"密钥长度: {len(key)}")
    print("提示：程序不会输出密钥原文。")


if __name__ == "__main__":
    main()
