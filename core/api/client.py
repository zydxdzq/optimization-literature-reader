"""通用 LLM API 客户端封装。

能力范围：
1. 通用 chat completion 调用
2. 文档内容问答（多问题串行 / 并行）
3. PDF 文件问答（text/base64，两种问题模式）
4. 无文档通用问答
"""

from __future__ import annotations

import base64
import concurrent.futures
import html
import json
import re
from urllib.parse import parse_qs, unquote, urlparse
from typing import Any, Dict, List, Optional, Tuple

import requests

from app_config import Config
from core.api.exceptions import APIConfigError


class LLMClient:
    """通用大模型客户端。"""

    def __init__(self):
        self.api_key = Config.LLM_API_KEY
        self.api_url = Config.LLM_API_URL
        self.model = Config.LLM_MODEL
        self.temperature = Config.TEMPERATURE
        self.timeout = Config.API_TIMEOUT
        self.max_tokens = Config.API_MAX_TOKENS
        self.auth_header_name = Config.LLM_AUTH_HEADER_NAME
        self.auth_header_prefix = Config.LLM_AUTH_HEADER_PREFIX
        self.extra_headers = Config.LLM_EXTRA_HEADERS_JSON
        self.extra_body = Config.LLM_EXTRA_BODY_JSON
        self.max_workers = max(1, Config.MAX_WORKERS)

        if not self.api_key:
            raise APIConfigError("未配置 API Key，请检查 LLM_API_KEY 或其他安全密钥来源。")

    @staticmethod
    def _normalize_strictness(strictness: Optional[float]) -> float:
        """规范化严格度参数。"""
        if strictness is None:
            return Config.STRICTNESS
        try:
            numeric = float(strictness)
        except (TypeError, ValueError):
            numeric = Config.STRICTNESS
        return max(0.0, min(1.0, numeric))

    def _build_grounding_instruction(
        self,
        has_document: bool,
        strictness: Optional[float],
        web_search_enabled: bool,
    ) -> str:
        """根据联网状态与严格度生成约束提示。"""
        level = self._normalize_strictness(strictness)
        if has_document:
            if level >= 0.99:
                strict_rule = (
                    "必须严格依据文档回答。文档未明确提及的信息请直接说明“文档未提及”，"
                    "不要补充外部知识。"
                )
            elif level <= 0.01:
                strict_rule = (
                    "优先依据文档回答，也可以补充你确信正确的通用知识。"
                    "补充内容需明确标注为“文档外补充”。"
                )
            else:
                strict_rule = (
                    f"请主要依据文档回答（严格度={level:.2f}）。"
                    "如需少量补充外部知识，必须明确标注为“文档外补充”。"
                )

            if web_search_enabled:
                return (
                    "你可以结合给定文档与联网检索结果回答。请优先使用高可信信息，并在回答末尾列出参考链接。"
                    f"{strict_rule}"
                    "如文档与外部信息冲突，请先说明冲突再给结论。"
                )
            return strict_rule

        if web_search_enabled:
            return (
                "当前无文档。你可以结合联网检索结果回答。"
                "请优先使用高可信信息，并在回答末尾列出参考链接；不确定时请明确说明不确定性。"
            )
        return "当前无文档，请直接给出可靠回答；不确定时请明确说明不确定性。"

    def _search_web(self, query: str, top_k: Optional[int] = None) -> List[Dict[str, str]]:
        """使用 DuckDuckGo HTML 页进行轻量检索。"""
        k = top_k or Config.WEB_SEARCH_TOP_K
        if k <= 0:
            return []

        try:
            response = requests.get(
                "https://duckduckgo.com/html/",
                params={"q": query},
                timeout=Config.WEB_SEARCH_TIMEOUT,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            response.raise_for_status()
        except requests.RequestException:
            return []

        return self._parse_ddg_results(response.text, limit=k)

    def _parse_ddg_results(self, html_text: str, limit: int) -> List[Dict[str, str]]:
        """从 DuckDuckGo HTML 结果页提取标题、链接、摘要。"""
        results: List[Dict[str, str]] = []
        if not html_text:
            return results

        link_pattern = re.compile(
            r'<a[^>]*class="[^"]*result__a[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
            flags=re.IGNORECASE | re.DOTALL,
        )
        snippet_pattern = re.compile(
            r'<a[^>]*class="[^"]*result__snippet[^"]*"[^>]*>(.*?)</a>',
            flags=re.IGNORECASE | re.DOTALL,
        )
        snippets = snippet_pattern.findall(html_text)

        for idx, (raw_url, raw_title) in enumerate(link_pattern.findall(html_text)):
            if len(results) >= limit:
                break
            url = self._normalize_ddg_redirect_url(raw_url)
            title = self._strip_html(raw_title)
            snippet = self._strip_html(snippets[idx]) if idx < len(snippets) else ""
            if not url:
                continue
            results.append({"title": title or url, "url": url, "snippet": snippet})
        return results

    @staticmethod
    def _normalize_ddg_redirect_url(raw_url: str) -> str:
        """将 DuckDuckGo 跳转链接还原为真实 URL。"""
        if not raw_url:
            return ""
        candidate = raw_url.strip()
        if candidate.startswith("//"):
            candidate = f"https:{candidate}"
        elif candidate.startswith("/"):
            candidate = f"https://duckduckgo.com{candidate}"

        parsed = urlparse(candidate)
        if parsed.netloc.endswith("duckduckgo.com") and parsed.path == "/l/":
            query = parse_qs(parsed.query)
            uddg = query.get("uddg")
            if uddg:
                return unquote(uddg[0])
        return candidate

    @staticmethod
    def _strip_html(fragment: str) -> str:
        """去除 HTML 标签并反转义。"""
        clean = re.sub(r"<[^>]+>", "", fragment or "")
        return html.unescape(clean).strip()

    @staticmethod
    def _format_web_context(results: List[Dict[str, str]]) -> str:
        """将检索结果格式化为文本上下文。"""
        if not results:
            return ""
        lines: List[str] = []
        for idx, item in enumerate(results, start=1):
            lines.append(f"[{idx}] {item.get('title', '')}")
            lines.append(f"URL: {item.get('url', '')}")
            snippet = item.get("snippet", "")
            if snippet:
                lines.append(f"摘要: {snippet}")
            lines.append("")
        return "\n".join(lines).strip()

    @staticmethod
    def _merge_question_with_web_context(question: str, web_context: str) -> str:
        """将用户问题与联网检索上下文合并。"""
        if not web_context:
            return question
        return (
            f"请结合下面的联网检索结果回答，并在回答末尾给出参考链接：\n\n"
            f"{web_context}\n\n"
            f"问题：{question}"
        )

    @staticmethod
    def _urls_from_web_results(results: List[Dict[str, str]]) -> List[str]:
        urls: List[str] = []
        for item in results:
            url = item.get("url", "").strip()
            if url and url not in urls:
                urls.append(url)
        return urls

    @staticmethod
    def _truncate_text(text: str, limit: int = 300) -> str:
        """截断响应文本，避免错误日志过长。"""
        content = (text or "").strip()
        if len(content) <= limit:
            return content
        return f"{content[:limit]}... [已截断]"

    @staticmethod
    def _build_url_with_new_path(raw_url: str, new_path: str) -> str:
        """在保留协议/域名/查询参数的前提下替换 URL 路径。"""
        parsed = urlparse(raw_url)
        path = "/" + new_path.strip().lstrip("/")
        if path == "/":
            path = "/"
        query = f"?{parsed.query}" if parsed.query else ""
        return f"{parsed.scheme}://{parsed.netloc}{path}{query}"

    def _build_404_fallback_urls(self, raw_url: str) -> List[str]:
        """构建 404 时的有限兜底 URL 列表（仅 chat-completions 兼容路径）。"""
        parsed = urlparse(raw_url)
        if not parsed.scheme or not parsed.netloc:
            return [raw_url]

        normalized_path = (parsed.path or "/").rstrip("/")
        if not normalized_path:
            normalized_path = "/"

        candidates: List[str] = [raw_url]
        seen = {raw_url}

        def add_path(path: str) -> None:
            candidate = self._build_url_with_new_path(raw_url, path)
            if candidate in seen:
                return
            candidates.append(candidate)
            seen.add(candidate)

        # 常见误写：chat/completion（少了 s）。
        if normalized_path.endswith("/chat/completion"):
            add_path(f"{normalized_path}s")

        # 标准路径及其常见变体（均保持 chat-completions 协议）。
        add_path("/v1/chat/completions")
        add_path("/chat/completions")

        if normalized_path.endswith("/completions") and "/chat/" not in normalized_path:
            add_path(normalized_path.replace("/completions", "/chat/completions"))

        if normalized_path.endswith("/v1"):
            add_path(f"{normalized_path}/chat/completions")
        elif not normalized_path.endswith(("/chat/completions", "/chat/completion", "/completions")):
            add_path(f"{normalized_path}/chat/completions")

        return candidates

    def _build_headers(self) -> Dict[str, str]:
        """构建请求头。"""
        headers: Dict[str, str] = {"Content-Type": "application/json"}
        if self.auth_header_name:
            if self.auth_header_prefix:
                headers[self.auth_header_name] = f"{self.auth_header_prefix} {self.api_key}"
            else:
                headers[self.auth_header_name] = self.api_key
        for key, value in self.extra_headers.items():
            headers[str(key)] = str(value)
        return headers

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        timeout: Optional[int] = None,
    ) -> Dict[str, Any]:
        """调用通用 chat completion 接口。

        返回策略：
        - 成功：返回 API 原始 JSON。
        - 失败：返回 {"error": "..."}，由上层统一处理。
        """
        headers = self._build_headers()
        payload: Dict[str, Any] = {
            "model": model or self.model,
            "messages": messages,
            "temperature": self.temperature if temperature is None else temperature,
        }
        final_max_tokens = self.max_tokens if max_tokens is None else max_tokens
        if isinstance(final_max_tokens, int) and final_max_tokens > 0:
            payload["max_tokens"] = final_max_tokens
        payload.update(self.extra_body)

        final_timeout = self.timeout if timeout is None else timeout
        candidate_urls = self._build_404_fallback_urls(self.api_url)
        attempts: List[Dict[str, str]] = []

        for index, request_url in enumerate(candidate_urls, start=1):
            step_label = "主请求" if index == 1 else f"404兜底第{index - 1}次"
            try:
                response = requests.post(
                    request_url,
                    headers=headers,
                    data=json.dumps(payload),
                    timeout=final_timeout,
                )
            except requests.exceptions.RequestException as error:
                return {"error": f"API 请求失败（{step_label}，url={request_url}）: {error}"}

            # 仅对 404 启用路径兜底。
            if response.status_code == 404 and index < len(candidate_urls):
                attempts.append(
                    {
                        "url": request_url,
                        "status": str(response.status_code),
                        "body": self._truncate_text(response.text),
                    }
                )
                continue

            if response.status_code == 404 and index == len(candidate_urls):
                attempts.append(
                    {
                        "url": request_url,
                        "status": str(response.status_code),
                        "body": self._truncate_text(response.text),
                    }
                )
                tried_urls = " -> ".join(item["url"] for item in attempts)
                return {
                    "error": (
                        "API 请求失败（404）。已尝试兼容路径仍未命中。"
                        f"尝试顺序: {tried_urls}。"
                        f"最后响应片段: {attempts[-1]['body'] or '<空响应>'}"
                    ),
                    "status_code": 404,
                    "attempted_urls": [item["url"] for item in attempts],
                    "response_snippet": attempts[-1]["body"],
                }

            try:
                response.raise_for_status()
            except requests.exceptions.RequestException as error:
                return {
                    "error": (
                        f"API 请求失败（{step_label}，HTTP {response.status_code}，url={request_url}）: {error}。"
                        f"响应片段: {self._truncate_text(response.text) or '<空响应>'}"
                    )
                }

            try:
                data = response.json()
            except json.JSONDecodeError as error:
                return {
                    "error": (
                        f"JSON 解析失败（{step_label}，url={request_url}）: {error}。"
                        f"响应片段: {self._truncate_text(response.text) or '<空响应>'}"
                    )
                }

            if attempts and Config.LLM_CONFIG_DEBUG:
                print(f"[配置调试] API 404 兜底命中成功：{request_url}")
            return data

        return {"error": "API 请求失败：未知错误（未完成任何有效请求）。"}

    @staticmethod
    def _resolve_question_mode(question_mode: Optional[str]) -> str:
        """解析问题执行模式，非法值回落到 sequential。"""
        mode = (question_mode or Config.QUESTION_EXECUTION_MODE or "sequential").strip().lower()
        if mode not in {"sequential", "parallel"}:
            return "sequential"
        return mode

    def process_document(
        self,
        document_content: str,
        questions: List[str],
        conversation_history: Optional[List[Dict[str, str]]] = None,
        question_mode: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        web_search_enabled: bool = False,
        strictness: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """对文档文本执行多轮问答。"""
        if not questions:
            return []

        mode = self._resolve_question_mode(question_mode)
        history = conversation_history.copy() if conversation_history else []
        grounding_instruction = self._build_grounding_instruction(
            has_document=True,
            strictness=strictness,
            web_search_enabled=web_search_enabled,
        )
        system_message = {
            "role": "system",
            "content": (
                "你是一个文档分析助手。以下是文档内容：\n\n"
                f"{document_content}\n\n{grounding_instruction}"
            ),
        }

        if mode == "parallel":
            return self._process_questions_parallel(
                system_message=system_message,
                base_history=history,
                questions=questions,
                model=model,
                temperature=temperature,
                web_search_enabled=web_search_enabled,
            )

        results: List[Dict[str, Any]] = []
        for question in questions:
            answer_item = self._ask_single_question(
                system_message=system_message,
                history=history,
                question=question,
                model=model,
                temperature=temperature,
                web_search_enabled=web_search_enabled,
            )
            results.append(answer_item)

            # 串行模式下，后续问题继承上下文。
            history.append({"role": "user", "content": question})
            history.append({"role": "assistant", "content": answer_item["answer"]})

        return results

    def process_general_questions(
        self,
        questions: List[str],
        question_mode: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        web_search_enabled: bool = False,
        strictness: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """无文档场景：直接问答。"""
        if not questions:
            return []

        mode = self._resolve_question_mode(question_mode)
        grounding_instruction = self._build_grounding_instruction(
            has_document=False,
            strictness=strictness,
            web_search_enabled=web_search_enabled,
        )
        system_message = {
            "role": "system",
            "content": (
                "你是一个严谨的助手。"
                f"{grounding_instruction}"
            ),
        }

        if mode == "parallel":
            return self._process_questions_parallel(
                system_message=system_message,
                base_history=[],
                questions=questions,
                model=model,
                temperature=temperature,
                web_search_enabled=web_search_enabled,
            )

        results: List[Dict[str, Any]] = []
        history: List[Dict[str, str]] = []
        for question in questions:
            answer_item = self._ask_single_question(
                system_message=system_message,
                history=history,
                question=question,
                model=model,
                temperature=temperature,
                web_search_enabled=web_search_enabled,
            )
            results.append(answer_item)
            history.append({"role": "user", "content": question})
            history.append({"role": "assistant", "content": answer_item["answer"]})
        return results

    def _process_questions_parallel(
        self,
        system_message: Dict[str, str],
        base_history: List[Dict[str, str]],
        questions: List[str],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        web_search_enabled: bool = False,
    ) -> List[Dict[str, Any]]:
        """并行处理多个问题（每个问题互不依赖）。"""
        workers = min(self.max_workers, len(questions))
        indexed_results: Dict[int, Dict[str, Any]] = {}

        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
            future_map = {
                executor.submit(
                    self._ask_single_question,
                    system_message,
                    base_history.copy(),
                    question,
                    model,
                    temperature,
                    web_search_enabled,
                ): index
                for index, question in enumerate(questions)
            }

            for future in concurrent.futures.as_completed(future_map):
                index = future_map[future]
                try:
                    indexed_results[index] = future.result()
                except Exception as error:  # pragma: no cover - 兜底异常分支
                    question = questions[index]
                    indexed_results[index] = {
                        "question": question,
                        "answer": f"并行处理异常: {error}",
                        "references": [],
                    }

        return [indexed_results[i] for i in range(len(questions))]

    def _ask_single_question(
        self,
        system_message: Dict[str, str],
        history: List[Dict[str, str]],
        question: str,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        web_search_enabled: bool = False,
    ) -> Dict[str, Any]:
        """执行单次提问并返回结构化结果。"""
        messages = [system_message] + history
        web_results: List[Dict[str, str]] = []
        user_question = question
        if web_search_enabled:
            web_results = self._search_web(question)
            web_context = self._format_web_context(web_results)
            user_question = self._merge_question_with_web_context(question, web_context)

        messages.append({"role": "user", "content": user_question})
        response = self.chat_completion(messages, model=model, temperature=temperature)

        if "error" in response:
            return {"question": question, "answer": response["error"], "references": self._urls_from_web_results(web_results)}

        answer = self._extract_answer_text(response)
        references = self._extract_references(answer)
        for url in self._urls_from_web_results(web_results):
            if url not in references:
                references.append(url)
        return {"question": question, "answer": answer, "references": references}

    def process_pdf_questions(
        self,
        pdf_path: str,
        questions: List[str],
        send_mode: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        question_mode: Optional[str] = None,
        web_search_enabled: bool = False,
        strictness: Optional[float] = None,
    ) -> Dict[str, Any]:
        """处理单个 PDF 的多问题问答。"""
        mode = (send_mode or Config.SEND_MODE).lower()
        execute_mode = self._resolve_question_mode(question_mode)

        if not questions:
            return {"file": pdf_path, "answers": [{"question": "N/A", "answer": "QUESTIONS 不能为空。", "references": []}]}

        try:
            payload_type, payload_value = self._build_pdf_context_payload(pdf_path, mode)
            grounding_instruction = self._build_grounding_instruction(
                has_document=True,
                strictness=strictness,
                web_search_enabled=web_search_enabled,
            )
            if execute_mode == "parallel":
                answers = self._process_pdf_questions_parallel(
                    payload_type=payload_type,
                    payload_value=payload_value,
                    questions=questions,
                    model=model,
                    temperature=temperature,
                    web_search_enabled=web_search_enabled,
                    grounding_instruction=grounding_instruction,
                )
                return {"file": pdf_path, "answers": answers}

            # 串行模式：首轮带文档上下文，后续跟随会话追问。
            first_web_results = self._search_web(questions[0]) if web_search_enabled else []
            first_web_context = self._format_web_context(first_web_results)
            first_prompt = self._build_pdf_question_prompt(
                questions[0],
                payload_type,
                payload_value,
                first_web_context,
            )
            messages: List[Dict[str, str]] = [
                {"role": "system", "content": f"你是一个严谨的文档问答助手。{grounding_instruction}"},
                {"role": "user", "content": first_prompt},
            ]
            answers: List[Dict[str, Any]] = []

            first = self.chat_completion(messages, model=model, temperature=temperature)
            if "error" in first:
                return {
                    "file": pdf_path,
                    "answers": [{"question": questions[0], "answer": first["error"], "references": []}],
                }

            first_answer = self._extract_answer_text(first).strip()
            first_refs = self._extract_references(first_answer)
            for url in self._urls_from_web_results(first_web_results):
                if url not in first_refs:
                    first_refs.append(url)
            answers.append({"question": questions[0], "answer": first_answer, "references": first_refs})
            messages.append({"role": "assistant", "content": first_answer})

            for follow_up in questions[1:]:
                follow_web_results = self._search_web(follow_up) if web_search_enabled else []
                follow_web_context = self._format_web_context(follow_web_results)
                follow_up_prompt = self._merge_question_with_web_context(follow_up, follow_web_context)
                messages.append({"role": "user", "content": follow_up_prompt})
                follow_up_resp = self.chat_completion(messages, model=model, temperature=temperature)
                if "error" in follow_up_resp:
                    answers.append(
                        {
                            "question": follow_up,
                            "answer": follow_up_resp["error"],
                            "references": self._urls_from_web_results(follow_web_results),
                        }
                    )
                    break
                follow_up_answer = self._extract_answer_text(follow_up_resp).strip()
                follow_refs = self._extract_references(follow_up_answer)
                for url in self._urls_from_web_results(follow_web_results):
                    if url not in follow_refs:
                        follow_refs.append(url)
                answers.append({"question": follow_up, "answer": follow_up_answer, "references": follow_refs})
                messages.append({"role": "assistant", "content": follow_up_answer})

            return {"file": pdf_path, "answers": answers}
        except ValueError as error:
            return {
                "file": pdf_path,
                "answers": [{"question": questions[0], "answer": str(error), "references": []}],
            }
        except Exception as error:  # pragma: no cover - 兜底异常分支
            return {
                "file": pdf_path,
                "answers": [{"question": "N/A", "answer": f"处理失败：{error}", "references": []}],
            }

    def _process_pdf_questions_parallel(
        self,
        payload_type: str,
        payload_value: str,
        questions: List[str],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        web_search_enabled: bool = False,
        grounding_instruction: str = "",
    ) -> List[Dict[str, Any]]:
        """并行处理 PDF 多问题，每题独立携带文档上下文。"""
        workers = min(self.max_workers, len(questions))
        indexed_results: Dict[int, Dict[str, Any]] = {}

        def _ask(question: str) -> Dict[str, Any]:
            web_results = self._search_web(question) if web_search_enabled else []
            web_context = self._format_web_context(web_results)
            user_prompt = self._build_pdf_question_prompt(question, payload_type, payload_value, web_context)
            messages = [
                {"role": "system", "content": f"你是一个严谨的文档问答助手。{grounding_instruction}"},
                {"role": "user", "content": user_prompt},
            ]
            response = self.chat_completion(messages, model=model, temperature=temperature)
            if "error" in response:
                return {
                    "question": question,
                    "answer": response["error"],
                    "references": self._urls_from_web_results(web_results),
                }
            answer_text = self._extract_answer_text(response).strip()
            refs = self._extract_references(answer_text)
            for url in self._urls_from_web_results(web_results):
                if url not in refs:
                    refs.append(url)
            return {"question": question, "answer": answer_text, "references": refs}

        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
            future_map = {
                executor.submit(_ask, question): index
                for index, question in enumerate(questions)
            }
            for future in concurrent.futures.as_completed(future_map):
                index = future_map[future]
                question = questions[index]
                try:
                    indexed_results[index] = future.result()
                except Exception as error:  # pragma: no cover - 兜底异常分支
                    indexed_results[index] = {"question": question, "answer": f"并行处理异常: {error}", "references": []}

        return [indexed_results[i] for i in range(len(questions))]

    def _build_pdf_context_payload(self, pdf_path: str, mode: str) -> Tuple[str, str]:
        """构建 PDF 上下文载荷。"""
        if mode == "base64":
            with open(pdf_path, "rb") as file_handle:
                pdf_bytes = file_handle.read()
            if len(pdf_bytes) > Config.MAX_BASE64_BYTES:
                raise ValueError("PDF 过大，超出 Base64 直传限制。")
            return "base64", base64.b64encode(pdf_bytes).decode("utf-8")

        from core.documents.reader import DocumentReader

        text = DocumentReader.read_pdf(pdf_path)
        if not text or not text.strip():
            raise ValueError("文档无可提取文本。")
        return "text", text

    def _build_pdf_question_prompt(
        self,
        question: str,
        payload_type: str,
        payload_value: str,
        web_context: str = "",
    ) -> str:
        """构建单个 PDF 问题提示词。"""
        merged_question = self._merge_question_with_web_context(question, web_context)
        if payload_type == "base64":
            return f"问题：{merged_question}\n\nPDF(Base64)：\n{payload_value}"
        return self._build_user_content_text(merged_question, payload_value)

    @staticmethod
    def _build_user_content_text(question: str, context: str) -> str:
        """构建基于文本内容的提问上下文。"""
        if len(context) > Config.MAX_CONTEXT_CHARS:
            context = context[: Config.MAX_CONTEXT_CHARS] + "\n[已截断]"
        return f"问题：{question}\n\n文档内容：\n{context}"

    @staticmethod
    def _extract_content_text(content: Any) -> str:
        """从多种 content 结构中提取纯文本。"""
        if isinstance(content, str):
            return content

        if isinstance(content, list):
            texts: List[str] = []
            for item in content:
                if isinstance(item, str):
                    texts.append(item)
                elif isinstance(item, dict):
                    if isinstance(item.get("text"), str):
                        texts.append(item["text"])
                    elif isinstance(item.get("content"), str):
                        texts.append(item["content"])
            return "\n".join([text for text in texts if text.strip()])

        return ""

    def _extract_answer_text(self, response_json: Dict[str, Any]) -> str:
        """从不同平台的响应结构中提取回答文本。"""
        if not isinstance(response_json, dict):
            return str(response_json)

        choices = response_json.get("choices")
        if isinstance(choices, list) and choices:
            first_choice = choices[0]
            if isinstance(first_choice, dict):
                message = first_choice.get("message")
                if isinstance(message, dict):
                    content = self._extract_content_text(message.get("content"))
                    if content:
                        return content

                text_field = first_choice.get("text")
                if isinstance(text_field, str) and text_field.strip():
                    return text_field

        output_text = response_json.get("output_text")
        if isinstance(output_text, str) and output_text.strip():
            return output_text

        output = response_json.get("output")
        if isinstance(output, list):
            texts: List[str] = []
            for block in output:
                if not isinstance(block, dict):
                    continue
                content = block.get("content")
                if not isinstance(content, list):
                    continue
                for piece in content:
                    if isinstance(piece, dict) and isinstance(piece.get("text"), str):
                        texts.append(piece["text"])
            joined = "\n".join([text for text in texts if text.strip()])
            if joined:
                return joined

        return json.dumps(response_json, ensure_ascii=False)

    @staticmethod
    def _extract_references(answer: str) -> List[str]:
        """从回答中抽取可能的引用线索（链接/来源关键词）。"""
        references: List[str] = []
        for line in answer.split("\n"):
            if "http" in line.lower() or "参考" in line or "来源" in line:
                references.append(line.strip())
        return references
