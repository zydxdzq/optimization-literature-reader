"""交互模式入口。"""

from processors import DocumentProcessor


def run_interactive() -> None:
    """启动交互式问答流程。"""
    print("=" * 50)
    print("文档处理系统 - 交互模式")
    print("=" * 50)
    processor = DocumentProcessor()
    processor.interactive_mode()
