from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_QUESTIONS_FILE = Path(__file__).resolve().parent / "questions.txt"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="示例05：CLI 跨文档 / 无文档统一问答")
    parser.add_argument("--files", nargs="*", default=[], help="可选，文档路径列表")
    parser.add_argument("--folder", default=None, help="可选，文档目录路径（递归读取）")
    parser.add_argument("--question", default=None, help="单条问题文本")
    parser.add_argument("--question-file", default=None, help="单问题文件路径（整文件作为一个问题）")
    parser.add_argument("--questions", nargs="*", default=None, help="直接传入多个问题")
    parser.add_argument(
        "--questions-file",
        default=None,
        help="多问题文件路径（按行读取）",
    )
    parser.add_argument(
        "--question-mode",
        choices=["sequential", "parallel"],
        default="sequential",
        help="问题处理模式",
    )
    parser.add_argument("--web-search", action="store_true", help="启用联网检索")
    parser.add_argument("--strictness", type=float, default=1.0, help="文档严格度 0-1")
    parser.add_argument("--output", default=None, help="输出文件路径")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    command = [
        sys.executable,
        str(PROJECT_ROOT / "main.py"),
        "--aggregate",
        "--question-mode",
        args.question_mode,
        "--strictness",
        str(args.strictness),
    ]
    has_explicit_question_source = any(
        value is not None
        for value in (args.question, args.question_file, args.questions, args.questions_file)
    )
    if args.folder:
        command.extend(["--folder", args.folder])
    if args.files:
        command.extend(["--files", *args.files])
    if args.web_search:
        command.append("--web-search")
    if args.question is not None:
        command.extend(["--question", args.question])
    if args.question_file is not None:
        command.extend(["--question-file", args.question_file])
    if args.questions is not None:
        command.extend(["--questions", *args.questions])
    if args.questions_file is not None:
        command.extend(["--questions-file", args.questions_file])
    if not has_explicit_question_source:
        command.extend(["--questions-file", str(DEFAULT_QUESTIONS_FILE)])
    if args.output:
        command.extend(["--output", args.output])

    print("即将执行命令：")
    print(" ".join(command))
    completed = subprocess.run(command, cwd=str(PROJECT_ROOT), check=False)
    raise SystemExit(completed.returncode)


if __name__ == "__main__":
    main()

