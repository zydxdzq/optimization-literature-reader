"""项目唯一入口。

说明：
1. 根目录只保留此入口文件，所有功能实现均放在子目录。
2. 运行方式统一走 app 层 CLI 调度，支持普通文档、PDF 批处理、交互模式。
"""

from app import main as app_main


def main() -> None:
    """执行统一命令行入口。"""
    app_main()


if __name__ == "__main__":
    main()
