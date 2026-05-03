"""多格式文档读取模块。"""

from __future__ import annotations

import os
import warnings
from typing import Any, Dict

import pandas as pd
import pptx
from docx import Document

try:
    from pypdf import PdfReader
except Exception:  # pragma: no cover
    from PyPDF2 import PdfReader

from app_config import Config

# 第三方解析库常输出大量告警，这里统一静默，避免影响终端可读性。
warnings.filterwarnings("ignore")


class DocumentReader:
    """读取不同文档格式并返回文本内容。"""

    @staticmethod
    def read_txt(file_path: str) -> str:
        """读取文本文件，按多编码依次尝试。"""
        encodings = ("utf-8", "utf-8-sig", "gb18030", "gbk", "latin-1")
        for encoding in encodings:
            try:
                with open(file_path, "r", encoding=encoding) as file_handle:
                    return file_handle.read()
            except Exception:
                continue

        with open(file_path, "r", encoding="utf-8", errors="ignore") as file_handle:
            return file_handle.read()

    @staticmethod
    def read_markdown(file_path: str) -> str:
        """Markdown 按普通文本读取。"""
        return DocumentReader.read_txt(file_path)

    @staticmethod
    def read_pdf(file_path: str) -> str:
        """读取 PDF 文本。"""
        text = ""
        try:
            reader = PdfReader(file_path)
            for page in reader.pages:
                text += (page.extract_text() or "") + "\n"
        except Exception as error:
            raise ValueError(f"PDF读取错误: {error}") from error
        return text

    @staticmethod
    def read_docx(file_path: str) -> str:
        """读取 Word 文档文本。"""
        text = ""
        try:
            doc = Document(file_path)
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
        except Exception as error:
            raise ValueError(f"Word文档读取错误: {error}") from error
        return text

    @staticmethod
    def read_excel(file_path: str) -> str:
        """读取 Excel，每个工作表转成字符串。"""
        text = ""
        try:
            excel_file = pd.ExcelFile(file_path)
            for sheet_name in excel_file.sheet_names:
                dataframe = pd.read_excel(file_path, sheet_name=sheet_name)
                text += f"工作表: {sheet_name}\n"
                text += dataframe.to_string() + "\n\n"
        except Exception as error:
            raise ValueError(f"Excel读取错误: {error}") from error
        return text

    @staticmethod
    def read_pptx(file_path: str) -> str:
        """读取 PPT 幻灯片文本。"""
        text = ""
        try:
            presentation = pptx.Presentation(file_path)
            for index, slide in enumerate(presentation.slides, start=1):
                text += f"幻灯片 {index}:\n"
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + "\n"
                text += "\n"
        except Exception as error:
            raise ValueError(f"PPT读取错误: {error}") from error
        return text

    @staticmethod
    def read_document(file_path: str) -> Dict[str, Any]:
        """读取任意支持格式文档并返回统一结构。"""
        if not os.path.exists(file_path):
            return {"error": f"文件不存在: {file_path}"}

        _, ext = os.path.splitext(file_path)
        ext = ext.lower()

        try:
            if ext == ".txt":
                content = DocumentReader.read_txt(file_path)
            elif ext == ".md":
                content = DocumentReader.read_markdown(file_path)
            elif ext == ".pdf":
                content = DocumentReader.read_pdf(file_path)
            elif ext == ".docx":
                content = DocumentReader.read_docx(file_path)
            elif ext == ".xlsx":
                content = DocumentReader.read_excel(file_path)
            elif ext == ".pptx":
                content = DocumentReader.read_pptx(file_path)
            else:
                return {"error": f"不支持的文件类型: {ext}"}

            return {
                "file_path": file_path,
                "file_name": os.path.basename(file_path),
                "extension": ext,
                # 为降低模型上下文消耗，统一截断到配置长度。
                "content": content[: Config.MAX_CONTENT_LENGTH],
            }
        except Exception as error:  # pragma: no cover - 兜底异常分支
            return {"error": f"读取文件时出错: {error}"}
