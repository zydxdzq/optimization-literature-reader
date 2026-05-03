"""流程编排模块。"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from app_config import Config
from processors import DocumentProcessor, StreamingMarkdownWriter


class ProcessingPipeline:
    """流程编排层，按场景组织处理器调用。"""

    def __init__(self):
        self.processor = DocumentProcessor()

    @staticmethod
    def _resolve_output_path(output_path: Optional[str], default_name: str) -> str:
        if not output_path:
            default_candidate = Path(Config.OUTPUT_FILE)
            if default_candidate.exists() and default_candidate.is_dir():
                return str(default_candidate / default_name)
            return str(default_candidate)
        candidate = Path(output_path)
        if candidate.exists() and candidate.is_dir():
            return str(candidate / default_name)
        return str(candidate)

    @staticmethod
    def _resolve_web_options(
        web_search_enabled: Optional[bool],
        strictness: Optional[float],
    ) -> tuple[bool, float]:
        web_enabled = Config.WEB_SEARCH_ENABLED if web_search_enabled is None else bool(web_search_enabled)
        if strictness is None:
            strict_value = Config.STRICTNESS
        else:
            try:
                strict_value = float(strictness)
            except (TypeError, ValueError):
                strict_value = Config.STRICTNESS
            strict_value = max(0.0, min(1.0, strict_value))
        return web_enabled, strict_value

    def run_documents(
        self,
        file_paths: List[str],
        questions: List[str],
        session_id: Optional[str] = None,
        output_path: Optional[str] = None,
        question_mode: Optional[str] = None,
        web_search_enabled: Optional[bool] = None,
        strictness: Optional[float] = None,
        dedupe_question_display: bool = False,
        shared_question: Optional[str] = None,
    ) -> Dict[str, object]:
        """执行普通文档处理流程（支持单文件与多文件）。"""
        if not file_paths:
            raise SystemExit("普通文档模式需要至少一个文件。")

        final_output = self._resolve_output_path(output_path, "document_answers_summary.md")
        web_enabled, strict_value = self._resolve_web_options(web_search_enabled, strictness)
        writer = StreamingMarkdownWriter(
            output_path=final_output,
            run_mode="普通文档问答",
            question_mode=question_mode or Config.QUESTION_EXECUTION_MODE,
            total_items=len(file_paths),
            web_search_enabled=web_enabled,
            strictness=strict_value,
            dedupe_question_display=dedupe_question_display,
            shared_question=shared_question,
        )

        results = self.processor.process_multiple_documents(
            file_paths=file_paths,
            questions=questions,
            session_id=session_id,
            question_mode=question_mode,
            web_search_enabled=web_enabled,
            strictness=strict_value,
            on_result=lambda item: writer.append_document_result(item, total_items=len(file_paths)),
            progress_label="普通文档问答",
        )
        return {"output": final_output, "results": results}

    def run_pdf_mode(
        self,
        pdf_dir: str,
        questions: List[str],
        output_path: Optional[str] = None,
        question_mode: Optional[str] = None,
        web_search_enabled: Optional[bool] = None,
        strictness: Optional[float] = None,
        dedupe_question_display: bool = False,
        shared_question: Optional[str] = None,
    ) -> Dict[str, object]:
        """执行 PDF 文件夹批量问答流程。"""
        pdf_dir_path = Path(pdf_dir)
        if not pdf_dir_path.exists():
            raise SystemExit(f"PDF 目录不存在: {pdf_dir}")
        if not pdf_dir_path.is_dir():
            raise SystemExit(f"PDF 路径不是目录: {pdf_dir}")

        pdfs = self.processor.collect_pdfs(str(pdf_dir_path))
        if not pdfs:
            raise SystemExit(f"目录 {pdf_dir} 下未找到 PDF 文件。")

        final_output = self._resolve_output_path(output_path, "pdf_answers_summary.md")
        web_enabled, strict_value = self._resolve_web_options(web_search_enabled, strictness)
        writer = StreamingMarkdownWriter(
            output_path=final_output,
            run_mode="PDF 文件夹批量问答",
            question_mode=question_mode or Config.QUESTION_EXECUTION_MODE,
            total_items=len(pdfs),
            web_search_enabled=web_enabled,
            strictness=strict_value,
            dedupe_question_display=dedupe_question_display,
            shared_question=shared_question,
        )

        results = self.processor.process_pdf_collection(
            pdf_paths=pdfs,
            questions=questions,
            question_mode=question_mode,
            web_search_enabled=web_enabled,
            strictness=strict_value,
            on_result=lambda item: writer.append_document_result(item, total_items=len(pdfs)),
            progress_label="PDF 批量问答",
        )
        return {"output": final_output, "results": results}

    def run_aggregate_mode(
        self,
        file_paths: List[str],
        questions: List[str],
        output_path: Optional[str] = None,
        question_mode: Optional[str] = None,
        web_search_enabled: Optional[bool] = None,
        strictness: Optional[float] = None,
    ) -> Dict[str, object]:
        """执行跨文档/无文档统一问答流程。"""
        final_output = self._resolve_output_path(output_path, "aggregate_answers_summary.md")
        web_enabled, strict_value = self._resolve_web_options(web_search_enabled, strictness)
        writer = StreamingMarkdownWriter(
            output_path=final_output,
            run_mode="跨文档/无文档统一问答",
            question_mode=question_mode or Config.QUESTION_EXECUTION_MODE,
            total_items=len(file_paths),
            web_search_enabled=web_enabled,
            strictness=strict_value,
        )

        result = self.processor.process_aggregate_questions(
            file_paths=file_paths,
            questions=questions,
            question_mode=question_mode,
            web_search_enabled=web_enabled,
            strictness=strict_value,
        )
        writer.append_aggregate_result(result)
        return {"output": final_output, "result": result}

    def collect_folder_documents(self, folder_path: str) -> List[str]:
        """收集目录下支持的文档格式。"""
        return self.processor.collect_supported_documents(folder_path)
