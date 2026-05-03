#!/usr/bin/env python3
"""
文献阅读AI助手 - 一键启动脚本
同时启动后端FastAPI服务和前端Streamlit界面
"""

import subprocess
import sys
import time
import os
from pathlib import Path


def check_dependencies():
    """Check if required packages are installed."""
    try:
        import fastapi
        import streamlit
        import sqlalchemy
        print("[OK] 依赖已安装")
        return True
    except ImportError:
        print("[提示] 正在安装依赖...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        return True


def start_backend():
    """Start FastAPI backend server."""
    print("[2/3] 启动后端服务...")

    backend_dir = Path(__file__).parent / "backend"
    main_py = backend_dir / "main.py"

    if sys.platform == "win32":
        # Windows
        subprocess.Popen(
            ["start", "cmd", "/k", f"cd /d {backend_dir} && python main.py"],
            shell=True
        )
    else:
        # Linux/Mac
        subprocess.Popen(
            ["gnome-terminal", "--", "bash", "-c", f"cd {backend_dir} && python main.py; exec bash"],
            shell=True
        )


def start_frontend():
    """Start Streamlit frontend."""
    print("[3/3] 启动前端界面...")

    frontend_dir = Path(__file__).parent / "frontend"
    app_py = frontend_dir / "app.py"

    subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_py)])


def main():
    """Main entry point."""
    print("=" * 50)
    print("    文献阅读AI助手 - 启动脚本")
    print("=" * 50)
    print()

    # Check current directory
    if not Path("backend/main.py").exists():
        print("[错误] 请在 web_app 目录下运行此脚本")
        input("按回车键退出...")
        return

    # Step 1: Check dependencies
    print("[1/3] 检查依赖...")
    check_dependencies()
    print()

    # Step 2: Start backend
    start_backend()
    print("[OK] 后端服务启动中，等待3秒...")
    time.sleep(3)
    print()

    # Step 3: Start frontend
    try:
        start_frontend()
    except KeyboardInterrupt:
        print("\n[提示] 服务已停止")


if __name__ == "__main__":
    main()
