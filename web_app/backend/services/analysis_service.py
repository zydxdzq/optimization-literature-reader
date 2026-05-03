"""Document analysis service with prompt-based structured output."""

import json
from typing import Dict, Any, Optional
from datetime import datetime

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from core.documents import DocumentReader
from services.dynamic_llm import DynamicLLMClient


# Analysis prompt template based on prompt/阅读文献-单文献.md
RESEARCH_PAPER_PROMPT = """你是一位精通运筹学、调度理论与优化算法的资深研究员。请对以下研究论文进行深度解析。

## 文献内容
{document_content}

## 任务要求

请按以下JSON格式输出分析结果（确保输出是有效的JSON）：

{{
  "basic_info": {{
    "paper_type": "research",
    "citation_format": "GB/T 7714-2015格式引用",
    "title": "论文标题",
    "authors": ["作者1", "作者2"],
    "year": 2023,
    "venue": "期刊或会议名称"
  }},
  "abstract_translation": "中文翻译的完整摘要",
  "innovations": [
    "创新点1：具体描述",
    "创新点2：具体描述"
  ],
  "core_summary": "一句话核心总结：本文研究了[具体问题]，提出了[具体方法]，通过[实验验证]证明了[效果]",
  "problem_definition": {{
    "problem_type": "研究的问题类型",
    "characteristics": ["特点1", "特点2"],
    "constraints": ["约束1", "约束2"],
    "decision_variables": ["变量1", "变量2"],
    "objectives": ["目标1", "目标2"],
    "model": "构建的模型名称和描述"
  }},
  "methodology": {{
    "algorithm_name": "算法全称（英文缩写）",
    "category": "精确算法/启发式/元启发式/机器学习/混合方法",
    "core_innovation": "核心技术创新点",
    "technical_details": {{
      "encoding": "编码方案（如适用）",
      "operators": "算子设计（如适用）",
      "selection": "选择策略（如适用）",
      "constraint_handling": "约束处理策略"
    }},
    "workflow": "算法主要步骤描述"
  }},
  "experiments": {{
    "benchmarks": "使用的基准算例",
    "comparison_methods": ["对比方法1", "对比方法2"],
    "metrics": ["评估指标1", "评估指标2"],
    "sensitivity_analysis": "灵敏度分析内容",
    "conclusions": "核心实验结论"
  }},
  "critical_evaluation": {{
    "theoretical_contribution": "理论贡献",
    "limitations": ["局限1", "局限2"],
    "scalability": "可扩展性分析"
  }}
}}

## 重要规则
1. 所有信息必须严格从原文提取，不得编造
2. 术语首次出现时提供英文全称和中文翻译
3. 若信息缺失，填写"未提及"或"无法识别"
4. 保持客观，批判性评价基于原文证据"""


REVIEW_PAPER_PROMPT = """你是一位精通运筹学、调度理论与优化算法的资深研究员。请对以下综述论文进行深度解析。

## 文献内容
{document_content}

## 任务要求

请按以下JSON格式输出分析结果（确保输出是有效的JSON）：

{{
  "basic_info": {{
    "paper_type": "review",
    "citation_format": "GB/T 7714-2015格式引用",
    "title": "论文标题",
    "authors": ["作者1", "作者2"],
    "year": 2023,
    "venue": "期刊或会议名称"
  }},
  "abstract_translation": "中文翻译的完整摘要",
  "scope": {{
    "time_span": "涵盖的时间跨度",
    "covered_areas": ["涵盖领域1", "涵盖领域2"],
    "sources": "文献来源与筛选标准",
    "purpose": "综述目的"
  }},
  "classification": {{
    "dimensions": ["分类维度1", "分类维度2"],
    "summary": "各类别主要内容总结"
  }},
  "key_findings": [
    "主要发现1",
    "主要发现2"
  ],
  "trends": [
    "发展趋势1",
    "发展趋势2"
  ],
  "critical_evaluation": {{
    "depth_breadth": "综述深度与广度评价",
    "organization": "组织逻辑评价",
    "value": "价值与不足"
  }},
  "core_summary": "一句话核心总结"
}}

## 重要规则
1. 所有信息必须严格从原文提取，不得编造
2. 若信息缺失，填写"未提及"或"无法识别"
3. 保持客观，评价基于原文呈现的内容"""


class AnalysisService:
    """Service for analyzing academic papers."""

    def __init__(self, db=None):
        self.llm_client = DynamicLLMClient(db)
        self.document_reader = DocumentReader()

    def analyze_document(self, file_path: str) -> Dict[str, Any]:
        """
        Analyze a document and return structured analysis.

        Args:
            file_path: Path to the document file

        Returns:
            Dictionary containing analysis results
        """
        # Read document content
        document = self.document_reader.read_document(file_path)

        if "error" in document:
            return {
                "status": "error",
                "error_message": document["error"]
            }

        content = document.get("content", "")

        if not content or len(content) < 500:
            return {
                "status": "error",
                "error_message": "文档内容过少，可能是扫描件或图片PDF"
            }

        # First, determine paper type
        paper_type = self._determine_paper_type(content)

        # Select appropriate prompt
        if paper_type == "review":
            prompt = REVIEW_PAPER_PROMPT.format(document_content=content[:8000])
        else:
            # Default to research paper analysis
            prompt = RESEARCH_PAPER_PROMPT.format(document_content=content[:8000])

        # Call LLM for analysis
        messages = [
            {"role": "system", "content": "你是一个专业的学术论文分析助手。请严格按照要求的JSON格式输出分析结果。"},
            {"role": "user", "content": prompt}
        ]

        try:
            response = self.llm_client.chat_completion(
                messages=messages,
                temperature=0.3,
                max_tokens=4000
            )

            if "error" in response:
                return {
                    "status": "error",
                    "error_message": response["error"]
                }

            # Extract and parse result
            answer = self.llm_client._extract_answer_text(response)
        except Exception as e:
            return {
                "status": "error",
                "error_message": f"LLM调用失败: {str(e)}"
            }

        try:
            # Try to parse as JSON
            # Sometimes LLM wraps JSON in markdown code blocks
            if "```json" in answer:
                answer = answer.split("```json")[1].split("```")[0]
            elif "```" in answer:
                answer = answer.split("```")[1].split("```")[0]

            analysis_result = json.loads(answer.strip())

            # Add filename to basic_info
            if "basic_info" in analysis_result:
                analysis_result["basic_info"]["filename"] = os.path.basename(file_path)
                analysis_result["basic_info"]["paper_type"] = paper_type

            return {
                "status": "completed",
                "paper_type": paper_type,
                "analysis_result": analysis_result
            }

        except json.JSONDecodeError as e:
            # If JSON parsing fails, return raw text
            return {
                "status": "completed",
                "paper_type": paper_type,
                "analysis_result": {
                    "basic_info": {
                        "filename": os.path.basename(file_path),
                        "paper_type": paper_type,
                        "citation_format": "未识别"
                    },
                    "raw_analysis": answer,
                    "parse_error": str(e)
                }
            }

    def _determine_paper_type(self, content: str) -> str:
        """
        Determine if paper is research or review based on content.

        Args:
            content: Document text content

        Returns:
            'research' or 'review'
        """
        # Check first 2000 characters for keywords
        sample = content[:2000].lower()

        review_keywords = [
            "review", "literature review", "survey", "overview",
            "研究综述", "进展", "概述", "发展现状"
        ]

        for keyword in review_keywords:
            if keyword in sample:
                return "review"

        return "research"

    def chat_with_document(
        self,
        document_content: str,
        question: str,
        conversation_history: Optional[list] = None,
        strictness: float = 0.8
    ) -> Dict[str, Any]:
        """
        Chat with a document by asking questions.

        Args:
            document_content: Document text content
            question: User's question
            conversation_history: Previous conversation messages
            strictness: How strictly to base answer on document (0-1)

        Returns:
            Dictionary with answer and references
        """
        if conversation_history is None:
            conversation_history = []

        # Build system message with document context
        strictness_instruction = self._build_strictness_instruction(strictness)

        system_message = {
            "role": "system",
            "content": f"""你是一个文档分析助手。以下是文档内容：

{document_content[:6000]}

{strictness_instruction}

回答问题时请：
1. 基于文档内容给出准确回答
2. 使用中文回答
3. 如果引用文档中的具体信息，请标注来源位置
4. 不确定时明确说明'文档未提及此信息'"""
        }

        # Build message history
        messages = [system_message]

        for msg in conversation_history[-6:]:  # Keep last 6 messages for context
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", "")
            })

        messages.append({"role": "user", "content": question})

        # Call LLM
        try:
            response = self.llm_client.chat_completion(
                messages=messages,
                temperature=0.5,
                max_tokens=2000
            )

            if "error" in response:
                return {
                    "answer": f"抱歉，处理问题时出错：{response['error']}",
                    "references": []
                }

            answer = self.llm_client._extract_answer_text(response)
        except Exception as e:
            return {
                "answer": f"抱歉，AI服务暂时不可用：{str(e)}。请检查模型配置是否正确。",
                "references": []
            }

        # Extract references/citations from answer
        references = self._extract_references(answer)

        return {
            "answer": answer,
            "references": references
        }

    def _build_strictness_instruction(self, strictness: float) -> str:
        """Build instruction based on strictness level."""
        if strictness >= 0.9:
            return """必须严格依据文档回答。文档未明确提及的信息请直接说明"文档未提及"，不要补充外部知识。"""
        elif strictness <= 0.3:
            return """优先依据文档回答，也可以补充你确信正确的通用知识。补充内容需明确标注为"文档外补充"。"""
        else:
            return f"""请主要依据文档回答（严格度={strictness:.1f}）。如需少量补充外部知识，必须明确标注为"文档外补充"。"""

    def _extract_references(self, answer: str) -> list:
        """Extract citation references from answer."""
        references = []
        for line in answer.split("\n"):
            if any(marker in line for marker in ["[", "(", "参考文献", "来源"]):
                if len(line.strip()) > 10:
                    references.append(line.strip())
        return references[:5]  # Return top 5 references
