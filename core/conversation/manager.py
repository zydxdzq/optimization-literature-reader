"""会话历史管理模块（内存版）。"""

from __future__ import annotations

import os
import threading
from datetime import datetime
from typing import Any, Dict, List, Optional

from app_config import Config


class ConversationManager:
    """管理内存会话。

    说明：
    1. 当前版本统一由 `StreamingMarkdownWriter` 负责文件落盘，避免重复写入。
    2. 此类仅提供会话态内存存储，支持交互模式“查看历史”。
    """

    def __init__(self):
        self.conversations: Dict[str, List[Dict[str, Any]]] = {}
        self._lock = threading.Lock()

    def add_conversation(
        self,
        file_path: str,
        questions: List[str],
        answers: List[Dict[str, Any]],
        session_id: Optional[str] = None,
        question_mode: Optional[str] = None,
        web_search_enabled: bool = False,
        strictness: Optional[float] = None,
    ) -> str:
        """新增会话记录（仅内存）。"""
        if session_id is None:
            session_id = datetime.now().strftime("%Y%m%d_%H%M%S")

        conversation_entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "file_path": file_path,
            "file_name": os.path.basename(file_path),
            "questions": questions,
            "answers": answers,
            "model": Config.LLM_MODEL,
            "temperature": Config.TEMPERATURE,
            "max_tokens": Config.API_MAX_TOKENS,
            "timeout": Config.API_TIMEOUT,
            "question_mode": question_mode or Config.QUESTION_EXECUTION_MODE,
            "web_search_enabled": web_search_enabled,
            "strictness": Config.STRICTNESS if strictness is None else strictness,
        }

        with self._lock:
            if session_id not in self.conversations:
                self.conversations[session_id] = []
            self.conversations[session_id].append(conversation_entry)
        return session_id

    def get_conversation_history(self, session_id: str) -> List[Dict[str, Any]]:
        """读取指定会话在内存中的历史记录。"""
        with self._lock:
            return list(self.conversations.get(session_id, []))

    def clear_session(self, session_id: str) -> None:
        """清空指定会话。"""
        with self._lock:
            if session_id in self.conversations:
                del self.conversations[session_id]
