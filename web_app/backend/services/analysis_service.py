"""Document analysis service with prompt-based structured output."""

import json
from typing import Dict, Any, Optional, List
from datetime import datetime

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.documents import DocumentReader
from services.dynamic_llm import DynamicLLMClient


# Prompt manager instance for loading templates
_prompt_manager = None

def get_prompt_manager_instance():
    """Get or create prompt manager instance."""
    global _prompt_manager
    if _prompt_manager is None:
        from prompts import PromptManager
        prompts_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "prompts")
        _prompt_manager = PromptManager(prompts_dir)
    return _prompt_manager


def build_dynamic_prompt(document_content: str, analysis_types: List[str], paper_type: str = "research") -> str:
    """
    根据选择的分析维度动态构建Prompt

    Args:
        document_content: 文档内容
        analysis_types: 要分析的维度列表
        paper_type: 论文类型 (research/review)

    Returns:
        动态生成的Prompt字符串
    """

    # 确定基础模块（默认必须包含）
    base_modules = ["basic_info"]

    # 如果没有指定分析类型，使用默认全部分析
    prompt_manager = get_prompt_manager_instance()
    if not analysis_types or len(analysis_types) == 0:
        selected_modules = prompt_manager.get_default_modules(paper_type)
    else:
        # 将前端的analysis_types映射到模块
        type_mapping = {
            # 基础信息类
            "basic_info": "basic_info",
            "citation": "basic_info",
            "abstract_translation": "abstract_translation",
            "innovations": "innovations",
            "core_summary": "core_summary",
            # 核心分析类
            "problem_definition": "problem_definition",
            "mathematical_model": "mathematical_model",
            "methodology": "methodology",
            "experiments": "experiments",
            "critical_evaluation": "critical_evaluation",
            # 综述论文
            "review_scope": "review_scope",
            "classification": "classification",
            "trends": "trends",
            "critical_evaluation_review": "critical_evaluation_review"
        }

        selected_modules = []
        for t in analysis_types:
            mapped = type_mapping.get(t)
            if mapped and mapped not in selected_modules:
                selected_modules.append(mapped)

        # 确保至少包含basic_info
        if "basic_info" not in selected_modules:
            selected_modules.insert(0, "basic_info")

    # 构建JSON模板
    prompt_manager = get_prompt_manager_instance()
    json_parts = []
    for module_key in selected_modules:
        template = prompt_manager.get_module_template(module_key, use_custom=True)
        if template:
            json_parts.append(template)

    json_template = "{\n" + ",\n".join(json_parts) + "\n}"

    # 构建完整Prompt
    prompt = f"""你是一位精通运筹学、调度理论与优化算法的资深研究员。请对以下研究论文进行深度解析。

## 文献内容
{document_content[:12000]}

## 任务要求

请按以下JSON格式输出分析结果（确保输出是有效的JSON）：

{json_template}

## 深度提取指导

1. **问题定义模块**：不要只说"VRP问题"，要具体说明是什么变种（如MDVRPTW、PDPTW等），列出至少3-5个具体约束条件

2. **数学模型模块**：尽可能提取完整的数学表达式，包括：
   - 目标函数的数学公式（用LaTeX格式或清晰文本表示）
   - 每个约束的数学表达和文字解释
   - 变量的定义域

3. **方法论模块**：
   - 如果是元启发式算法，详细描述编码方案、初始化策略、邻域结构、参数设置
   - 如果是精确算法，描述分支定界策略、松弛方法、剪枝规则
   - 说明算法的时间复杂度和空间复杂度（如果有提及）

4. **实验模块**：
   - 列出具体的算例名称（如Solomon数据集、Taillard数据集等）
   - 提取数值结果（如gap百分比、计算时间、解的质量等）
   - 说明统计检验方法（如t-test、ANOVA等）

## 重要规则
1. 所有信息必须严格从原文提取，不得编造
2. 术语首次出现时提供英文全称和中文翻译
3. **优先原则**：
   - 如果原文有明确信息，必须详细提取
   - 如果原文有多个相关描述，全部列出
   - 只有当原文确实没有相关信息时，才填写"未提及"
4. 保持客观，批判性评价基于原文证据
5. 只输出JSON格式，不要输出其他说明文字"""

    return prompt


class AnalysisService:
    """Service for analyzing academic papers."""

    def __init__(self, db=None):
        self.llm_client = DynamicLLMClient(db)
        self.document_reader = DocumentReader()

    def analyze_document(self, file_path: str, analysis_types: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Analyze a document and return structured analysis.

        Args:
            file_path: Path to the document file
            analysis_types: List of analysis dimensions to include (optional)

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

        # Determine paper type
        paper_type = self._determine_paper_type(content)

        # Build dynamic prompt based on selected analysis types
        prompt = build_dynamic_prompt(content[:8000], analysis_types or [], paper_type)

        # Call LLM for analysis
        messages = [
            {"role": "system", "content": "你是一个专业的学术论文分析助手。请严格按照要求的JSON格式输出分析结果。"},
            {"role": "user", "content": prompt}
        ]

        try:
            response = self.llm_client.chat_completion(
                messages=messages,
                temperature=0.2,
                max_tokens=6000
            )

            if "error" in response:
                return {
                    "status": "error",
                    "error_message": response["error"]
                }

            # Extract and parse result
            answer = self.llm_client._extract_answer_text(response)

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

        except Exception as e:
            return {
                "status": "error",
                "error_message": f"LLM调用失败: {str(e)}"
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
