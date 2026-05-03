from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.api import LLMClient

DEFAULT_TEXT_FILE = Path(__file__).resolve().parent / "sample_document.txt"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="示例07：Python API 直接调用")
    parser.add_argument("--text-file", default=str(DEFAULT_TEXT_FILE), help="示例文本文档路径")
    parser.add_argument("--question", default="请总结这段文本的核心信息。", help="问题文本")
    parser.add_argument(
        "--question-mode",
        choices=["sequential", "parallel"],
        default="sequential",
        help="多问题模式（本示例仅演示单问题，也可扩展多问题）",
    )
    parser.add_argument("--web-search", action="store_true", help="启用联网检索")
    parser.add_argument("--strictness", type=float, default=1.0, help="文档严格度 0-1")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    text_path = Path(args.text_file)
    if not text_path.exists():
        raise SystemExit(f"文本文件不存在: {text_path}")

    content = text_path.read_text(encoding="utf-8")
    client = LLMClient()
    results = client.process_document(
        document_content=content,
        questions=[args.question],
        question_mode=args.question_mode,
        web_search_enabled=args.web_search,
        strictness=args.strictness,
    )

    if not results:
        print("未返回结果。")
        return

    item = results[0]
    print("问题:", item.get("question", ""))
    print("回答:", item.get("answer", ""))
    references = item.get("references", [])
    if references:
        print("参考链接:")
        for index, ref in enumerate(references, start=1):
            print(f"{index}. {ref}")


if __name__ == "__main__":
    main()
