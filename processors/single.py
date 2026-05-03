"""文档处理核心模块。

该模块实现以下能力：
1. 单文档问答
2. 多文档并发问答（实时进度）
3. PDF 文件夹批量多问题问答（并发 + 实时写入）
4. 跨文档/无文档统一问答
5. 交互式命令行流程
6. 会话历史查询与 Markdown 落盘
"""

from __future__ import annotations

import concurrent.futures
import os
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from app_config import Config
from core.api import LLMClient
from core.conversation import ConversationManager
from core.documents import DocumentReader


def _format_index_ranges(indices: Iterable[int]) -> str:
    """将索引列表格式化为范围字符串（例如 #1-#3,#5）。"""
    sorted_indices = sorted(set(indices))
    if not sorted_indices:
        return "无"

    ranges: List[str] = []
    start = sorted_indices[0]
    end = start
    for value in sorted_indices[1:]:
        if value == end + 1:
            end = value
            continue
        ranges.append(f"#{start}" if start == end else f"#{start}-#{end}")
        start = value
        end = value
    ranges.append(f"#{start}" if start == end else f"#{start}-#{end}")
    return ",".join(ranges)


class ProgressReporter:
    """实时进度上报器。"""

    def __init__(self, total: int, label: str):
        self.total = max(0, total)
        self.label = label
        self.completed = 0
        self.running_indices: set[int] = set()
        self._lock = threading.Lock()

        if self.total > 0:
            print(f"[{self.label}] 启动，任务总数: {self.total}", flush=True)

    def mark_started(self, index: int, display_name: str = "") -> None:
        with self._lock:
            self.running_indices.add(index)
            self._print_status(f"开始处理 #{index} {display_name}".strip())

    def mark_finished(self, index: int, display_name: str = "") -> None:
        with self._lock:
            self.running_indices.discard(index)
            self.completed += 1
            self._print_status(f"完成处理 #{index} {display_name}".strip())

    def close(self) -> None:
        with self._lock:
            if self.total == 0:
                return
            self._print_status("全部任务处理完成")

    def _print_status(self, action: str) -> None:
        remaining = max(0, self.total - self.completed - len(self.running_indices))
        running_str = _format_index_ranges(self.running_indices)
        print(
            f"[{self.label}] {action} | 完成 {self.completed}/{self.total} | "
            f"正在处理 {running_str} | 未处理 {remaining}",
            flush=True,
        )


class StreamingMarkdownWriter:
    """线程安全的实时 Markdown 结果写入器。"""

    def __init__(
        self,
        output_path: str,
        run_mode: str,
        question_mode: str,
        total_items: int,
        web_search_enabled: bool = False,
        strictness: Optional[float] = None,
        dedupe_question_display: bool = False,
        shared_question: Optional[str] = None,
    ):
        self.output_path = output_path
        self.run_mode = run_mode
        self.question_mode = question_mode
        self.total_items = total_items
        self.web_search_enabled = web_search_enabled
        self.strictness = strictness
        self.dedupe_question_display = dedupe_question_display
        self.shared_question = (shared_question or "").strip()
        self.started_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._lock = threading.Lock()
        self._ensure_file()

    def _ensure_file(self) -> None:
        output = Path(self.output_path)
        if output.parent:
            output.parent.mkdir(parents=True, exist_ok=True)

        existed = output.exists()
        with output.open("a", encoding="utf-8") as handle:
            if not existed or output.stat().st_size == 0:
                handle.write("# 文档问答记录\n\n")
            else:
                handle.write("\n")
            handle.write("## 运行信息\n\n")
            handle.write(f"- **开始时间**: {self.started_at}\n")
            handle.write(f"- **运行模式**: {self.run_mode}\n")
            handle.write(f"- **问题执行模式**: {self.question_mode}\n")
            handle.write(f"- **联网检索**: {'开启' if self.web_search_enabled else '关闭'}\n")
            strict_value = 1.0 if self.strictness is None else self.strictness
            handle.write(f"- **文档严格度**: {strict_value:.2f}\n")
            handle.write(f"- **模型**: {Config.LLM_MODEL}\n")
            handle.write(f"- **temperature**: {Config.TEMPERATURE}\n")
            handle.write(f"- **max_tokens**: {Config.API_MAX_TOKENS}\n")
            handle.write(f"- **timeout**: {Config.API_TIMEOUT}\n")
            handle.write(f"- **并发 workers**: {Config.MAX_WORKERS}\n")
            handle.write(f"- **计划处理文档数**: {self.total_items}\n\n")
            if self.dedupe_question_display and self.shared_question:
                handle.write("## 本次统一问题\n\n")
                handle.write(f"{self.shared_question}\n\n")
            handle.write("---\n\n")

    def append_document_result(self, result: Dict[str, Any], total_items: int) -> None:
        """追加写入单个文档处理结果。"""
        file_path = result.get("file_path") or result.get("file") or "未知文件"
        file_name = result.get("file_name") or os.path.basename(file_path)
        input_index = int(result.get("input_index", 0) or 0)
        status = "失败" if result.get("error") else "成功"
        finished_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        answers = result.get("results")
        if answers is None:
            answers = result.get("answers", [])
        answers = list(answers or [])
        should_dedupe_question = self.dedupe_question_display and len(answers) == 1

        with self._lock:
            with open(self.output_path, "a", encoding="utf-8") as handle:
                handle.write(
                    f"## 文件 #{input_index}/{total_items}：{file_name}\n\n"
                    if input_index > 0
                    else f"## 文件：{file_name}\n\n"
                )
                handle.write(f"- **原始输入序号**: {input_index}\n")
                handle.write(f"- **文件路径**: `{file_path}`\n")
                handle.write(f"- **完成时间**: {finished_at}\n")
                handle.write(f"- **处理状态**: {status}\n\n")

                if result.get("error"):
                    handle.write("### 错误信息\n\n")
                    handle.write(f"{result['error']}\n\n")

                for idx, qa in enumerate(answers, start=1):
                    if should_dedupe_question:
                        handle.write("### 统一问题回答\n\n")
                    else:
                        handle.write(f"### 问题 {idx}\n\n")
                        handle.write(f"**提问**: {qa.get('question', '')}\n\n")
                    handle.write("**回答**:\n\n")
                    handle.write(f"{qa.get('answer', '')}\n\n")

                    references = qa.get("references") or []
                    if references:
                        handle.write("**参考线索**:\n\n")
                        for ref in references:
                            handle.write(f"- {ref}\n")
                        handle.write("\n")

                handle.write("---\n\n")

    def append_aggregate_result(self, result: Dict[str, Any]) -> None:
        """追加写入跨文档/无文档聚合问答结果。"""
        finished_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        source_files = result.get("source_files", [])
        source_errors = result.get("source_errors", [])
        answers = result.get("results", [])

        with self._lock:
            with open(self.output_path, "a", encoding="utf-8") as handle:
                handle.write("## 跨文档/无文档统一问答结果\n\n")
                handle.write(f"- **完成时间**: {finished_at}\n")
                handle.write(f"- **参考文档数量**: {len(source_files)}\n")
                handle.write(f"- **上下文是否截断**: {'是' if result.get('context_truncated') else '否'}\n\n")

                if source_files:
                    handle.write("### 参考文档\n\n")
                    for idx, file_path in enumerate(source_files, start=1):
                        handle.write(f"- `#{idx}` `{file_path}`\n")
                    handle.write("\n")
                else:
                    handle.write("> 未提供参考文档，本次为无文档问答模式。\n\n")

                if source_errors:
                    handle.write("### 文档读取异常\n\n")
                    for error in source_errors:
                        handle.write(f"- {error}\n")
                    handle.write("\n")

                for idx, qa in enumerate(answers, start=1):
                    handle.write(f"### 问题 {idx}\n\n")
                    handle.write(f"**提问**: {qa.get('question', '')}\n\n")
                    handle.write("**回答**:\n\n")
                    handle.write(f"{qa.get('answer', '')}\n\n")
                    references = qa.get("references") or []
                    if references:
                        handle.write("**参考线索**:\n\n")
                        for ref in references:
                            handle.write(f"- {ref}\n")
                        handle.write("\n")

                handle.write("---\n\n")


class DocumentProcessor:
    """统一文档处理器。"""

    def __init__(self):
        Config.validate()
        self.document_reader = DocumentReader()
        self.api_client = LLMClient()
        self.conversation_manager = ConversationManager()
        self.max_workers = Config.MAX_WORKERS
        self.executor_type = Config.EXECUTOR_TYPE

    def _create_executor(self) -> concurrent.futures.Executor:
        """创建并发执行器。"""
        return concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers)

    @staticmethod
    def _build_conversation_history(history_entries: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """将会话历史转换成 chat completion 的 messages 格式。"""
        conversation_history: List[Dict[str, str]] = []
        for entry in history_entries:
            for question, answer in zip(entry["questions"], entry["answers"]):
                conversation_history.append({"role": "user", "content": question})
                conversation_history.append({"role": "assistant", "content": answer["answer"]})
        return conversation_history

    @staticmethod
    def _validate_questions(questions: List[str]) -> None:
        if not questions:
            raise ValueError("问题列表不能为空，请至少提供一个问题。")

    @staticmethod
    def _resolve_question_mode(question_mode: Optional[str]) -> str:
        mode = (question_mode or Config.QUESTION_EXECUTION_MODE or "sequential").lower().strip()
        if mode not in {"sequential", "parallel"}:
            return "sequential"
        return mode

    @staticmethod
    def _resolve_web_search_enabled(web_search_enabled: Optional[bool]) -> bool:
        if web_search_enabled is None:
            return Config.WEB_SEARCH_ENABLED
        return bool(web_search_enabled)

    def process_single_document(
        self,
        file_path: str,
        questions: List[str],
        session_id: Optional[str] = None,
        question_mode: Optional[str] = None,
        web_search_enabled: Optional[bool] = None,
        strictness: Optional[float] = None,
    ) -> Dict[str, Any]:
        """处理单个文档并返回问答结果。"""
        self._validate_questions(questions)
        mode = self._resolve_question_mode(question_mode)
        web_enabled = self._resolve_web_search_enabled(web_search_enabled)

        document = self.document_reader.read_document(file_path)
        if "error" in document:
            return {
                "file_path": file_path,
                "file_name": os.path.basename(file_path),
                "error": document["error"],
                "results": [],
            }

        conversation_history: List[Dict[str, str]] = []
        if session_id:
            history = self.conversation_manager.get_conversation_history(session_id)
            conversation_history = self._build_conversation_history(history)

        results = self.api_client.process_document(
            document_content=document["content"],
            questions=questions,
            conversation_history=conversation_history,
            question_mode=mode,
            web_search_enabled=web_enabled,
            strictness=strictness,
        )

        self.conversation_manager.add_conversation(
            file_path=file_path,
            questions=questions,
            answers=results,
            session_id=session_id,
            question_mode=mode,
            web_search_enabled=web_enabled,
            strictness=Config.STRICTNESS if strictness is None else strictness,
        )

        return {
            "file_path": file_path,
            "file_name": document["file_name"],
            "results": results,
        }

    def _run_parallel_items(
        self,
        items: List[Dict[str, Any]],
        worker: Callable[[Dict[str, Any]], Dict[str, Any]],
        progress_label: str,
        on_result: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> List[Dict[str, Any]]:
        """按完成顺序并发执行任务，并实时上报进度。"""
        if not items:
            return []

        reporter = ProgressReporter(total=len(items), label=progress_label)
        all_results: List[Dict[str, Any]] = []
        item_iter = iter(items)

        with self._create_executor() as executor:
            future_to_item: Dict[concurrent.futures.Future, Dict[str, Any]] = {}

            def submit_next() -> bool:
                try:
                    item = next(item_iter)
                except StopIteration:
                    return False
                future = executor.submit(worker, item)
                future_to_item[future] = item
                reporter.mark_started(item["index"], item.get("display", ""))
                return True

            for _ in range(min(self.max_workers, len(items))):
                submit_next()

            while future_to_item:
                done_futures, _ = concurrent.futures.wait(
                    future_to_item.keys(),
                    return_when=concurrent.futures.FIRST_COMPLETED,
                )

                for future in done_futures:
                    item = future_to_item.pop(future)
                    reporter.mark_finished(item["index"], item.get("display", ""))
                    try:
                        result = future.result()
                    except Exception as error:  # pragma: no cover - 兜底异常分支
                        result = {
                            "input_index": item["index"],
                            "file_path": item.get("path", ""),
                            "file_name": item.get("display", ""),
                            "error": str(error),
                            "results": [],
                        }

                    all_results.append(result)
                    if on_result:
                        on_result(result)
                    submit_next()

        reporter.close()
        return all_results

    def process_multiple_documents(
        self,
        file_paths: List[str],
        questions: List[str],
        session_id: Optional[str] = None,
        question_mode: Optional[str] = None,
        web_search_enabled: Optional[bool] = None,
        strictness: Optional[float] = None,
        on_result: Optional[Callable[[Dict[str, Any]], None]] = None,
        progress_label: str = "文档批量问答",
    ) -> List[Dict[str, Any]]:
        """并发处理多个文档，按完成顺序返回。"""
        self._validate_questions(questions)
        mode = self._resolve_question_mode(question_mode)
        web_enabled = self._resolve_web_search_enabled(web_search_enabled)
        items = [
            {"index": index, "path": file_path, "display": os.path.basename(file_path)}
            for index, file_path in enumerate(file_paths, start=1)
        ]

        def worker(item: Dict[str, Any]) -> Dict[str, Any]:
            result = self.process_single_document(
                file_path=item["path"],
                questions=questions,
                session_id=session_id,
                question_mode=mode,
                web_search_enabled=web_enabled,
                strictness=strictness,
            )
            result["input_index"] = item["index"]
            return result

        return self._run_parallel_items(
            items=items,
            worker=worker,
            progress_label=progress_label,
            on_result=on_result,
        )

    def process_pdf_collection(
        self,
        pdf_paths: List[str],
        questions: List[str],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        question_mode: Optional[str] = None,
        web_search_enabled: Optional[bool] = None,
        strictness: Optional[float] = None,
        on_result: Optional[Callable[[Dict[str, Any]], None]] = None,
        progress_label: str = "PDF 批量问答",
    ) -> List[Dict[str, Any]]:
        """并发处理 PDF 列表，针对每个 PDF 回答同一组问题。"""
        self._validate_questions(questions)
        mode = self._resolve_question_mode(question_mode)
        web_enabled = self._resolve_web_search_enabled(web_search_enabled)
        items = [
            {"index": index, "path": pdf_path, "display": os.path.basename(pdf_path)}
            for index, pdf_path in enumerate(pdf_paths, start=1)
        ]

        def worker(item: Dict[str, Any]) -> Dict[str, Any]:
            result = self.api_client.process_pdf_questions(
                pdf_path=item["path"],
                questions=questions,
                send_mode=Config.SEND_MODE,
                model=model,
                temperature=temperature,
                question_mode=mode,
                web_search_enabled=web_enabled,
                strictness=strictness,
            )
            result["input_index"] = item["index"]
            result["file_path"] = item["path"]
            result["file_name"] = os.path.basename(item["path"])
            return result

        return self._run_parallel_items(
            items=items,
            worker=worker,
            progress_label=progress_label,
            on_result=on_result,
        )

    @staticmethod
    def collect_pdfs(pdf_dir: str) -> List[str]:
        """递归收集目录下全部 PDF 文件。"""
        pdfs: List[str] = []
        for root, _, files in os.walk(pdf_dir):
            for file_name in files:
                if file_name.lower().endswith(".pdf"):
                    pdfs.append(os.path.join(root, file_name))
        return sorted(pdfs)

    @staticmethod
    def collect_supported_documents(folder_path: str) -> List[str]:
        """递归收集目录下全部支持格式文档。"""
        if not os.path.isdir(folder_path):
            return []
        files: List[str] = []
        for root, _, file_names in os.walk(folder_path):
            for file_name in file_names:
                ext = os.path.splitext(file_name)[1].lower()
                if ext in Config.SUPPORTED_EXTENSIONS:
                    files.append(os.path.join(root, file_name))
        return sorted(files)

    def _read_documents_for_aggregate(self, file_paths: List[str]) -> List[Dict[str, Any]]:
        items = [
            {"index": index, "path": file_path, "display": os.path.basename(file_path)}
            for index, file_path in enumerate(file_paths, start=1)
        ]

        def worker(item: Dict[str, Any]) -> Dict[str, Any]:
            document = self.document_reader.read_document(item["path"])
            if "error" in document:
                return {
                    "input_index": item["index"],
                    "file_path": item["path"],
                    "file_name": item["display"],
                    "error": document["error"],
                }
            return {
                "input_index": item["index"],
                "file_path": item["path"],
                "file_name": document["file_name"],
                "content": document["content"],
            }

        return self._run_parallel_items(
            items=items,
            worker=worker,
            progress_label="聚合模式文档读取",
            on_result=None,
        )

    @staticmethod
    def _build_aggregate_context(documents: List[Dict[str, Any]]) -> Tuple[str, bool]:
        """构建跨文档上下文，并按配置限制长度。"""
        max_chars = max(1000, Config.AGGREGATE_CONTEXT_CHARS)
        chunks: List[str] = []
        size = 0
        truncated = False

        for document in sorted(documents, key=lambda item: item["input_index"]):
            section = (
                f"### 文档 #{document['input_index']}：{document['file_name']}\n"
                f"**路径**: `{document['file_path']}`\n\n"
                f"{document.get('content', '')}\n\n"
            )
            if size + len(section) <= max_chars:
                chunks.append(section)
                size += len(section)
                continue

            remain = max_chars - size
            if remain > 0:
                chunks.append(section[:remain])
            truncated = True
            break

        context = "".join(chunks)
        if truncated:
            context += "\n\n[聚合上下文已按 AGGREGATE_CONTEXT_CHARS 截断]"
        return context, truncated

    def process_aggregate_questions(
        self,
        file_paths: List[str],
        questions: List[str],
        question_mode: Optional[str] = None,
        web_search_enabled: Optional[bool] = None,
        strictness: Optional[float] = None,
    ) -> Dict[str, Any]:
        """跨多个文档（或无文档）统一回答问题。"""
        self._validate_questions(questions)
        mode = self._resolve_question_mode(question_mode)
        web_enabled = self._resolve_web_search_enabled(web_search_enabled)

        if not file_paths:
            results = self.api_client.process_general_questions(
                questions,
                question_mode=mode,
                web_search_enabled=web_enabled,
                strictness=strictness,
            )
            return {
                "mode": "aggregate",
                "source_files": [],
                "source_errors": [],
                "context_truncated": False,
                "results": results,
            }

        read_results = self._read_documents_for_aggregate(file_paths)
        valid_docs = [item for item in read_results if "error" not in item]
        source_files = [item["file_path"] for item in sorted(valid_docs, key=lambda doc: doc["input_index"])]
        source_errors = [
            f"#{item['input_index']} {item['file_path']} -> {item['error']}"
            for item in read_results
            if "error" in item
        ]

        context, truncated = self._build_aggregate_context(valid_docs)
        if context.strip():
            results = self.api_client.process_document(
                document_content=context,
                questions=questions,
                question_mode=mode,
                web_search_enabled=web_enabled,
                strictness=strictness,
            )
        else:
            results = self.api_client.process_general_questions(
                questions,
                question_mode=mode,
                web_search_enabled=web_enabled,
                strictness=strictness,
            )

        return {
            "mode": "aggregate",
            "source_files": source_files,
            "source_errors": source_errors,
            "context_truncated": truncated,
            "results": results,
        }

    def interactive_mode(self) -> None:
        """交互模式入口。"""
        session_id = input("请输入会话ID（留空则自动生成）: ").strip()
        if not session_id:
            session_id = datetime.now().strftime("%Y%m%d_%H%M%S")

        while True:
            print("\n" + "-" * 50)
            print("1. 处理单个文档")
            print("2. 批量处理文档")
            print("3. 查看对话历史")
            print("4. 退出")

            choice = input("\n请选择操作 (1-4): ").strip()
            if choice == "1":
                self._process_single_document_interactive(session_id)
            elif choice == "2":
                self._process_batch_interactive(session_id)
            elif choice == "3":
                self._view_history(session_id)
            elif choice == "4":
                print("感谢使用！")
                break
            else:
                print("无效选择，请重新输入。")

    def _collect_questions_from_stdin(self) -> List[str]:
        """交互模式：支持手动输入、按行多问题文件、整段单问题文件。"""
        source_choice = input(
            f"问题来源：1. 手动输入  2. 文件按行多问题  3. 文件整段单问题（默认 {Config.QUESTIONS_FILE}）[默认1]: "
        ).strip()
        if source_choice in {"2", "3"}:
            from app.questions import load_questions

            raw_question_file = input(f"请输入问题文件路径（留空使用 {Config.QUESTIONS_FILE}）: ").strip()
            question_file = raw_question_file or Config.QUESTIONS_FILE
            try:
                if source_choice == "3":
                    return load_questions(question_file=question_file)
                return load_questions(questions_file=question_file)
            except (FileNotFoundError, ValueError) as error:
                print(f"读取问题失败：{error}")
                return []

        questions: List[str] = []
        print("请输入问题（输入空行结束）:")
        while True:
            question = input(f"问题 {len(questions) + 1}: ").strip()
            if not question:
                break
            questions.append(question)
        return questions

    @staticmethod
    def _collect_interactive_question_mode() -> str:
        mode_choice = input("问题处理模式：1. 串行  2. 并行 [默认1]: ").strip()
        return "parallel" if mode_choice == "2" else "sequential"

    @staticmethod
    def _collect_interactive_web_options() -> Tuple[bool, float]:
        web_choice = input("是否联网检索：1. 否  2. 是 [默认1]: ").strip()
        strict_input = input("文档严格度（0-1，默认1，可与联网同时使用）: ").strip()
        if not strict_input:
            strictness = 1.0
        else:
            try:
                strictness = float(strict_input)
            except ValueError:
                strictness = 1.0
            strictness = max(0.0, min(1.0, strictness))
        web_enabled = web_choice == "2"
        return web_enabled, strictness

    @staticmethod
    def _collect_interactive_output_path(default_path: Optional[str] = None) -> str:
        default_candidate = Path(default_path or Config.OUTPUT_FILE)
        if default_candidate.exists() and default_candidate.is_dir():
            default_candidate = default_candidate / "conversation_history.md"
        resolved_default = str(default_candidate)
        output_path = input(f"输出路径（留空默认 {resolved_default}）: ").strip()
        if not output_path:
            return resolved_default
        output_candidate = Path(output_path)
        if output_candidate.exists() and output_candidate.is_dir():
            return str(output_candidate / Path(resolved_default).name)
        return str(output_candidate)

    def _process_single_document_interactive(self, session_id: str) -> None:
        file_path = input("请输入文档路径: ").strip()
        if not os.path.exists(file_path):
            print("文件不存在！")
            return

        questions = self._collect_questions_from_stdin()
        if not questions:
            print("至少需要一个问题。")
            return

        question_mode = self._collect_interactive_question_mode()
        web_search_enabled, strictness = self._collect_interactive_web_options()
        output_path = self._collect_interactive_output_path()
        writer = StreamingMarkdownWriter(
            output_path=output_path,
            run_mode="交互模式-单文档",
            question_mode=question_mode,
            total_items=1,
            web_search_enabled=web_search_enabled,
            strictness=strictness,
        )

        result = self.process_single_document(
            file_path=file_path,
            questions=questions,
            session_id=session_id,
            question_mode=question_mode,
            web_search_enabled=web_search_enabled,
            strictness=strictness,
        )
        result["input_index"] = 1
        writer.append_document_result(result, total_items=1)

        if "error" in result:
            print(f"错误: {result['error']}")
            return
        print(f"处理完成！结果已保存到: {output_path}")

    def _process_batch_interactive(self, session_id: str) -> None:
        print("请输入文档路径（每行一个，输入空行结束）:")
        file_paths: List[str] = []
        while True:
            path = input().strip()
            if not path:
                break
            if os.path.exists(path):
                file_paths.append(path)
            else:
                print(f"文件不存在: {path}")

        if not file_paths:
            print("没有有效的文件路径。")
            return

        questions = self._collect_questions_from_stdin()
        if not questions:
            print("至少需要一个问题。")
            return

        question_mode = self._collect_interactive_question_mode()
        web_search_enabled, strictness = self._collect_interactive_web_options()
        output_path = self._collect_interactive_output_path()
        writer = StreamingMarkdownWriter(
            output_path=output_path,
            run_mode="交互模式-批量文档",
            question_mode=question_mode,
            total_items=len(file_paths),
            web_search_enabled=web_search_enabled,
            strictness=strictness,
        )

        results = self.process_multiple_documents(
            file_paths=file_paths,
            questions=questions,
            session_id=session_id,
            question_mode=question_mode,
            web_search_enabled=web_search_enabled,
            strictness=strictness,
            on_result=lambda item: writer.append_document_result(item, total_items=len(file_paths)),
            progress_label="交互批量文档问答",
        )
        success = sum(1 for item in results if "error" not in item)
        print(f"批量处理完成！结果已保存到: {output_path}")
        print(f"成功处理 {success} / {len(results)} 个文件。")

    def _view_history(self, session_id: str) -> None:
        history = self.conversation_manager.get_conversation_history(session_id)
        if not history:
            print(f"会话 {session_id} 没有历史记录。")
            return

        print(f"\n会话 {session_id} 的历史记录:")
        for index, entry in enumerate(history, start=1):
            print(f"\n{index}. 时间: {entry['timestamp']}")
            print(f"文件: {entry['file_name']}")
            for qa_index, (question, answer) in enumerate(
                zip(entry["questions"], entry["answers"]),
                start=1,
            ):
                print(f"  问题{qa_index}: {question}")
                print(f"  回答{qa_index}: {answer['answer'][:100]}...")
