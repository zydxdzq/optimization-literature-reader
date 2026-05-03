"""问题加载工具。

该模块负责将“问题来源”统一为一个函数入口，优先级如下：
1. 命令行单题（--question）
2. 命令行单题文件（--question-file，整文件视为一个问题）
3. 命令行多题（--questions）
4. 命令行多题文件（--questions-file，按行读取）
5. 当 1-4 均未提供时，回退到环境变量 QUESTIONS_FILE
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Optional

from app_config import Config


def _normalize_inline_questions(questions: Optional[Iterable[str]]) -> List[str]:
    """清洗命令行内联问题，去掉空白项。"""
    if not questions:
        return []
    return [item.strip() for item in questions if item and item.strip()]


def _normalize_single_question(question: Optional[str]) -> Optional[str]:
    """清洗单个问题文本，空白问题返回 None。"""
    if question is None:
        return None
    normalized = question.strip()
    return normalized or None


def _resolve_question_file_path(raw_path: str, arg_name: str) -> Path:
    """解析问题文件路径并做基础校验。"""
    normalized = (raw_path or "").strip()
    if not normalized:
        raise ValueError(f"{arg_name} 路径不能为空。")
    path = Path(normalized)
    if not path.exists():
        raise FileNotFoundError(f"{arg_name} 指定的文件不存在: {path}")
    if not path.is_file():
        raise ValueError(f"{arg_name} 指定的路径不是文件: {path}")
    return path


def load_questions(
    question: Optional[str] = None,
    question_file: Optional[str] = None,
    questions: Optional[Iterable[str]] = None,
    questions_file: Optional[str] = None,
) -> List[str]:
    """加载问题列表。

    参数：
    - question: 命令行单问题（--question）。
    - question_file: 单问题文件路径，整文件作为一个问题（--question-file）。
    - questions: 命令行多问题列表（--questions）。
    - questions_file: 多问题文件路径，按行读取（--questions-file）。

    返回：
    - 非空问题列表。

    异常：
    - FileNotFoundError: 显式指定的问题文件不存在。
    - ValueError: 文件存在但没有任何有效问题。
    """
    merged_questions: List[str] = []

    single_question = _normalize_single_question(question)
    if single_question:
        merged_questions.append(single_question)

    if question_file is not None:
        single_file_path = _resolve_question_file_path(question_file, "--question-file")
        single_file_content = _read_text(single_file_path).strip()
        if not single_file_content:
            raise ValueError(
                f"单问题文件 {single_file_path} 为空。"
                "请在文件中写入一个完整问题文本。"
            )
        # 保留原始换行结构，仅去掉首尾空白。
        merged_questions.append(single_file_content)

    normalized_inline = _normalize_inline_questions(questions)
    merged_questions.extend(normalized_inline)

    if questions_file is not None:
        multi_file_path = _resolve_question_file_path(questions_file, "--questions-file")
        merged_from_file = _load_line_questions(multi_file_path)
        if not merged_from_file:
            raise ValueError(
                f"问题文件 {multi_file_path} 中没有有效问题。"
                "请至少保留一行非空、非注释文本。"
            )
        merged_questions.extend(merged_from_file)

    # 仅当命令行明确提供了任一问题来源参数时，才按“显式来源”校验。
    # 若四类参数都未提供，则回退读取 QUESTIONS_FILE。
    has_explicit_source = any(
        value is not None
        for value in (question, question_file, questions, questions_file)
    )
    if has_explicit_source:
        if not merged_questions:
            raise ValueError(
                "已提供问题来源参数，但未解析到有效问题。"
                "请检查 --question / --question-file / --questions / --questions-file 的内容。"
            )
        return merged_questions

    default_path = Path(Config.QUESTIONS_FILE)
    if not default_path.exists():
        raise FileNotFoundError(
            f"未找到问题文件: {default_path}。"
            f"请创建并配置 QUESTIONS_FILE（当前: {Config.QUESTIONS_FILE}），"
            "或通过 --question / --question-file / --questions / --questions-file 提供问题。"
        )

    loaded_questions = _load_line_questions(default_path)
    if not loaded_questions:
        raise ValueError(
            f"问题文件 {default_path} 中没有有效问题。"
            "请至少保留一行非空、非注释文本。"
        )
    return loaded_questions


def _load_line_questions(path: Path) -> List[str]:
    """按行读取问题文件，支持空行与注释行。"""
    loaded_questions: List[str] = []
    for raw_line in _read_text_lines(path):
        line = raw_line.strip()
        # 允许使用空行或 # 注释行组织问题文件，便于维护。
        if not line or line.startswith("#"):
            continue
        loaded_questions.append(line)
    return loaded_questions


def _read_text_lines(path: Path) -> List[str]:
    """读取文本行，兼容常见中文系统编码。"""
    return _read_text(path).splitlines()


def _read_text(path: Path) -> str:
    """读取文本，兼容常见中文系统编码。"""
    encodings = ("utf-8", "utf-8-sig", "gb18030", "gbk")
    last_error: Optional[Exception] = None
    for encoding in encodings:
        try:
            with path.open("r", encoding=encoding) as handle:
                return handle.read()
        except UnicodeDecodeError as error:
            last_error = error
            continue
        except OSError as error:
            raise ValueError(f"读取问题文件失败: {path}，错误: {error}") from error

    raise ValueError(f"问题文件编码无法识别: {path}。请使用 UTF-8 编码保存。") from last_error
