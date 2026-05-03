from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_WORKSPACE = Path(r"E:\Desktop\my_workspace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="示例09：工作目录初始化")
    parser.add_argument(
        "--workspace",
        default=str(DEFAULT_WORKSPACE),
        help="目标工作目录路径",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    command = [
        sys.executable,
        str(PROJECT_ROOT / "main.py"),
        "--init-workspace",
        args.workspace,
    ]
    print("即将执行命令：")
    print(" ".join(command))
    completed = subprocess.run(command, cwd=str(PROJECT_ROOT), check=False)
    if completed.returncode == 0:
        print("下一步建议：")
        print(f"1) cd \"{args.workspace}\"")
        print("2) 编辑 .env，至少填写 LLM_API_KEY")
        print("3) pip install -r requirements.txt")
        print("4) python run.py")
    raise SystemExit(completed.returncode)


if __name__ == "__main__":
    main()
