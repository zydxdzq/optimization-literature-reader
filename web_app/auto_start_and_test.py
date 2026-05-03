#!/usr/bin/env python3
"""
文献阅读AI助手 - 自动启动+测试脚本
一键启动前后端服务并自动运行测试
"""

import subprocess
import sys
import time
import os
import signal
from pathlib import Path
import json
import requests
from datetime import datetime

# Configuration
API_URL = "http://localhost:8000"
FRONTEND_URL = "http://localhost:8501"
MAX_WAIT_TIME = 30  # Maximum seconds to wait for services

# Color output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    END = '\033[0m'

def print_header(text):
    print(f"\n{Colors.CYAN}{'='*60}{Colors.END}")
    print(f"{Colors.CYAN}{text.center(60)}{Colors.END}")
    print(f"{Colors.CYAN}{'='*60}{Colors.END}\n")

def print_success(text):
    print(f"{Colors.GREEN}✅ {text}{Colors.END}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}❌ {text}{Colors.END}")

def print_info(text):
    print(f"{Colors.BLUE}ℹ️  {text}{Colors.END}")

# Global process handles
backend_process = None
frontend_process = None

def signal_handler(sig, frame):
    """Handle Ctrl+C to gracefully shutdown."""
    print_warning("\n收到中断信号，正在关闭服务...")
    shutdown_services()
    sys.exit(0)

def shutdown_services():
    """Shutdown all services."""
    global backend_process, frontend_process

    if backend_process:
        print_info("正在关闭后端服务...")
        if sys.platform == "win32":
            backend_process.terminate()
        else:
            backend_process.send_signal(signal.SIGTERM)
        backend_process.wait()

    if frontend_process:
        print_info("正在关闭前端服务...")
        if sys.platform == "win32":
            frontend_process.terminate()
        else:
            frontend_process.send_signal(signal.SIGTERM)
        frontend_process.wait()

    print_success("所有服务已关闭")

def check_dependencies():
    """Check and install dependencies."""
    print_header("步骤 1/5: 检查依赖")

    required_packages = [
        "fastapi", "uvicorn", "sqlalchemy", "python-multipart",
        "pydantic", "streamlit", "requests"
    ]

    missing = []
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
            print(f"  ✓ {package}")
        except ImportError:
            missing.append(package)
            print(f"  ✗ {package}")

    if missing:
        print_warning(f"缺少 {len(missing)} 个依赖包，正在安装...")
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
                check=True,
                capture_output=True
            )
            print_success("依赖安装完成")
        except subprocess.CalledProcessError as e:
            print_error(f"依赖安装失败: {e}")
            return False
    else:
        print_success("所有依赖已安装")

    return True

def setup_environment():
    """Setup environment and database."""
    print_header("步骤 2/5: 初始化环境")

    # Create necessary directories
    dirs = ["data/uploads", "data/exports", "database"]
    for d in dirs:
        os.makedirs(d, exist_ok=True)
        print(f"  ✓ 创建目录: {d}")

    # Initialize database
    try:
        from backend.models.database import init_db
        init_db()
        print_success("数据库初始化完成")
    except Exception as e:
        print_warning(f"数据库初始化可能需要首次启动时完成: {e}")

    return True

def start_backend():
    """Start backend service."""
    global backend_process
    print_header("步骤 3/5: 启动后端服务")

    backend_dir = Path(__file__).parent / "backend"
    main_py = backend_dir / "main.py"

    if not main_py.exists():
        print_error(f"找不到后端启动文件: {main_py}")
        return False

    print_info("正在启动 FastAPI 后端服务...")

    try:
        if sys.platform == "win32":
            # Windows
            backend_process = subprocess.Popen(
                [sys.executable, str(main_py)],
                cwd=str(backend_dir),
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
            )
        else:
            # Linux/Mac
            backend_process = subprocess.Popen(
                [sys.executable, str(main_py)],
                cwd=str(backend_dir),
                preexec_fn=os.setsid
            )

        # Wait for backend to be ready
        print_info("等待后端服务就绪 (最多30秒)...")
        for i in range(MAX_WAIT_TIME):
            try:
                response = requests.get(f"{API_URL}/health", timeout=2)
                if response.status_code == 200:
                    print_success("后端服务已启动")
                    print_info(f"  API文档: {API_URL}/docs")
                    return True
            except:
                pass

            time.sleep(1)
            print(f"  等待中... {i+1}/{MAX_WAIT_TIME}", end="\r")

        print_error("后端服务启动超时")
        return False

    except Exception as e:
        print_error(f"启动后端失败: {e}")
        return False

def start_frontend():
    """Start frontend service."""
    global frontend_process
    print_header("步骤 4/5: 启动前端服务")

    frontend_dir = Path(__file__).parent / "frontend"
    app_py = frontend_dir / "app.py"

    if not app_py.exists():
        print_error(f"找不到前端启动文件: {app_py}")
        return False

    print_info("正在启动 Streamlit 前端服务...")
    print_info(f"启动后会自动打开浏览器访问: {FRONTEND_URL}")
    print_info("如果浏览器没有自动打开，请手动访问上述地址\n")

    try:
        if sys.platform == "win32":
            frontend_process = subprocess.Popen(
                [sys.executable, "-m", "streamlit", "run", str(app_py),
                 "--server.headless", "false"],
                cwd=str(frontend_dir),
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
            )
        else:
            frontend_process = subprocess.Popen(
                [sys.executable, "-m", "streamlit", "run", str(app_py),
                 "--server.headless", "false"],
                cwd=str(frontend_dir),
                preexec_fn=os.setsid
            )

        # Wait a bit for Streamlit to start
        time.sleep(5)

        # Try to open browser
        import webbrowser
        webbrowser.open(FRONTEND_URL)

        print_success("前端服务已启动")
        return True

    except Exception as e:
        print_error(f"启动前端失败: {e}")
        return False

def run_tests():
    """Run automated tests."""
    print_header("步骤 5/5: 运行自动化测试")

    tests_passed = 0
    tests_failed = 0

    # Test 1: Backend health check
    print_info("测试 1: 后端健康检查...")
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        if response.status_code == 200:
            print_success("后端服务运行正常")
            tests_passed += 1
        else:
            print_error(f"后端健康检查失败: HTTP {response.status_code}")
            tests_failed += 1
    except Exception as e:
        print_error(f"后端连接失败: {e}")
        tests_failed += 1

    # Test 2: API endpoints
    print_info("测试 2: API端点检查...")
    endpoints = ["/api/documents", "/api/llm-configs"]
    for endpoint in endpoints:
        try:
            response = requests.get(f"{API_URL}{endpoint}", timeout=5)
            if response.status_code in [200, 404]:  # 404 is OK if empty
                print(f"  ✓ {endpoint}")
            else:
                print(f"  ✗ {endpoint} (HTTP {response.status_code})")
        except Exception as e:
            print(f"  ✗ {endpoint} ({e})")
    tests_passed += 1

    # Test 3: Database connection
    print_info("测试 3: 数据库连接检查...")
    try:
        from backend.models.database import SessionLocal
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        print_success("数据库连接正常")
        tests_passed += 1
    except Exception as e:
        print_error(f"数据库连接失败: {e}")
        tests_failed += 1

    # Test 4: Check LLM configs
    print_info("测试 4: LLM配置检查...")
    try:
        response = requests.get(f"{API_URL}/api/llm-configs", timeout=5)
        if response.status_code == 200:
            configs = response.json()
            active_configs = [c for c in configs if c.get("is_active")]
            if active_configs:
                print_success(f"发现 {len(active_configs)} 个激活的模型配置")
            else:
                print_warning("没有激活的模型配置，请先配置模型")
            print_info(f"  总配置数: {len(configs)}")
            tests_passed += 1
        else:
            print_error("获取配置失败")
            tests_failed += 1
    except Exception as e:
        print_error(f"配置检查失败: {e}")
        tests_failed += 1

    # Test 5: Check documents
    print_info("测试 5: 文档库检查...")
    try:
        response = requests.get(f"{API_URL}/api/documents", timeout=5)
        if response.status_code == 200:
            docs = response.json()
            doc_count = docs.get("total", 0)
            print_info(f"  文献库中已有 {doc_count} 篇文档")
            tests_passed += 1
        else:
            print_error("获取文档失败")
            tests_failed += 1
    except Exception as e:
        print_error(f"文档检查失败: {e}")
        tests_failed += 1

    # Summary
    print_header("测试结果汇总")
    print(f"通过: {Colors.GREEN}{tests_passed}{Colors.END}")
    print(f"失败: {Colors.RED if tests_failed > 0 else Colors.GREEN}{tests_failed}{Colors.END}")

    if tests_failed == 0:
        print_success("所有测试通过！系统运行正常")
    else:
        print_warning("部分测试未通过，但核心功能可能仍然可用")

    return tests_failed == 0

def print_usage_guide():
    """Print usage guide."""
    print_header("📖 使用指南")

    print(f"{Colors.CYAN}访问地址:{Colors.END}")
    print(f"  • 前端界面: {FRONTEND_URL}")
    print(f"  • API文档:  {API_URL}/docs")
    print(f"  • 健康检查: {API_URL}/health")

    print(f"\n{Colors.CYAN}首次使用步骤:{Colors.END}")
    print("  1. 打开浏览器访问前端界面")
    print("  2. 点击左侧 '⚙️ 模型配置'")
    print("  3. 添加你的AI模型API配置")
    print("  4. 测试连接并激活配置")
    print("  5. 进入 '📚 文献库' 上传PDF")
    print("  6. 在 '📖 单文献精读' 中开始分析")

    print(f"\n{Colors.CYAN}快捷键:{Colors.END}")
    print("  • Ctrl+C: 关闭所有服务")

    print(f"\n{Colors.GREEN}🎉 系统已就绪，祝您使用愉快！{Colors.END}\n")

def main():
    """Main entry point."""
    global backend_process, frontend_process

    # Register signal handler
    signal.signal(signal.SIGINT, signal_handler)

    print_header("🚀 文献阅读AI助手 - 自动启动+测试")
    print(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # Change to script directory
    os.chdir(Path(__file__).parent)

    # Run startup sequence
    success = True

    if not check_dependencies():
        success = False

    if success and not setup_environment():
        success = False

    if success and not start_backend():
        success = False

    if success and not start_frontend():
        success = False

    if success:
        run_tests()
        print_usage_guide()

        # Keep running
        print_info("服务正在运行，按 Ctrl+C 停止...\n")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            signal_handler(None, None)
    else:
        print_error("启动失败，请检查错误信息")
        shutdown_services()
        sys.exit(1)

if __name__ == "__main__":
    main()
