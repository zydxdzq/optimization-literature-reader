# API 调用使用说明（通用 LLM）

本文档对应实现：`core/api/client.py`，核心类：`LLMClient`。

## 1. 初始化

```python
from core.api import LLMClient

client = LLMClient()
```

初始化前请确保配置可用（见 `docs/configuration.md`）。

## 2. 通用对话请求

```python
messages = [
    {"role": "system", "content": "你是助手"},
    {"role": "user", "content": "你好"},
]
response = client.chat_completion(messages)
```

返回规则：

1. 成功：返回原始 JSON
2. 失败：返回 `{"error": "..."}`

## 3. 文档文本问答

```python
content = "这里是文档文本"
questions = ["核心结论是什么？", "有哪些关键指标？"]
results = client.process_document(
    content,
    questions,
    question_mode="sequential",
    web_search_enabled=False,
    strictness=1.0,
)
```

返回示例：

```python
[
    {
        "question": "核心结论是什么？",
        "answer": "...",
        "references": []
    }
]
```

## 4. PDF 多问题问答

```python
result = client.process_pdf_questions(
    pdf_path="sample.pdf",
    questions=["问题1", "问题2"],
    send_mode="text",  # 或 base64
    model="deepseek-reasoner",
    temperature=0.2,
    question_mode="parallel",
    web_search_enabled=True,
    strictness=0.8,
)
```

返回示例：

```python
{
    "file": "sample.pdf",
    "answers": [
        {"question": "问题1", "answer": "..."},
        {"question": "问题2", "answer": "..."}
    ]
}
```

## 5. 输出落盘建议

`LLMClient` 返回的是结构化结果字典/列表，建议由调用方（例如 `ProcessingPipeline`）统一写入 Markdown，
这样可以同时记录运行参数、进度信息和每题参考链接。

## 6. 无文档问答

```python
results = client.process_general_questions(
    questions=["介绍你自己", "你可以做什么？"],
    question_mode="parallel",
    web_search_enabled=True,
)
```

## 7. 多平台响应结构适配

`LLMClient` 内置了常见响应结构提取逻辑，优先支持：

1. `choices[0].message.content`
2. `choices[0].text`
3. `output_text`
4. `output[].content[].text`

如果都不匹配，会返回紧凑 JSON 字符串作为兜底，避免信息丢失。

## 8. 联网检索参考链接

当 `web_search_enabled=True` 时：

1. 每个问题会先做轻量联网检索。
2. 检索到的链接会合并到返回项的 `references` 字段。
3. 输出 Markdown 会显示这些参考链接。
4. `strictness` 仍会生效（联网与严格度是独立开关）。
