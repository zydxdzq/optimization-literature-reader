from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    command = [sys.executable, str(PROJECT_ROOT / "main.py"), "--interactive"]
    print("即将执行命令：")
    print(" ".join(command))
    completed = subprocess.run(command, cwd=str(PROJECT_ROOT), check=False)
    raise SystemExit(completed.returncode)


if __name__ == "__main__":
    main()
