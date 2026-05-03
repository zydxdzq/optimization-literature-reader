"""应用层入口模块。

职责：
1. 统一向外暴露 main() 作为程序启动入口。
2. 保持入口层职责单一，不在此层耦合业务处理实现。
"""

from app.cli import run_cli


def main() -> None:
    """执行命令行主流程。"""
    run_cli()


__all__ = ["main"]
