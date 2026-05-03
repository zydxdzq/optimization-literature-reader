# 快速上手（分层教学版）

本指南面向混合读者：
1. 第 1 层帮你 10 分钟跑通。
2. 第 2 层解释核心概念。
3. 第 3 层给常见参数与排错方法。

## 第 1 层：10 分钟快速跑通

### 1) 环境准备

在 Windows 终端执行：

```bash
python --version
pip --version
```

建议：
1. Python 版本为 3.10 或更高。
2. 若提示找不到 `python`，请重新安装并勾选 “Add Python to PATH”。

### 2) 安装依赖

在项目根目录执行：

```bash
pip install -r requirements.txt
```

### 3) 配置 `.env`

把 `.env.example` 复制为 `.env`，至少填这三项：

```env
LLM_API_KEY=你的密钥
LLM_API_URL=https://api.deepseek.com/v1/chat/completions
LLM_MODEL=deepseek-reasoner
```

### 4) 验证密钥是否可读

```bash
python examples/00_getting_started/run.py
```

预期看到：

```text
API Key 读取成功。
密钥长度: 64
提示：程序不会输出密钥原文。
```

### 5) 运行首个文档任务

```bash
python main.py --files "E:\Desktop\data\sample.pdf" --question "请总结文档核心观点"
```

预期看到：

```text
[普通文档问答] 启动，任务总数: 1
[普通文档问答] 完成处理 #1 sample.pdf | 完成 1/1 | 正在处理 无 | 未处理 0
已输出到: conversation_history.md
处理完成: 1/1
```

## 第 2 层：核心概念（先理解这 4 件事）

### 1) 问题来源有 4 种

可同时传入，并按固定顺序合并：
`--question` -> `--question-file` -> `--questions` -> `--questions-file`

区别：
1. `--question-file`：整文件作为一个问题（保留换行）。
2. `--questions-file`：按行读取多个问题（支持空行与 `#` 注释行）。

### 2) 问题执行模式

1. `sequential`：串行，后一个问题可继承前一个回答上下文。
2. `parallel`：并行，适合互不依赖的问题，速度更快。

### 3) 联网与严格度

1. `--web-search`：是否联网检索。
2. `--strictness 0-1`：文档约束强度。
3. 两者相互独立，可同时使用。

### 4) 输出位置

1. 不传 `--output` 时，默认写入 `.env` 的 `OUTPUT_FILE`（默认 `conversation_history.md`）。
2. 输出为 Markdown，支持持续追加。

## 第 3 层：参数入门（常用命令清单）

### 单文档

```bash
python main.py --files "E:\Desktop\data\sample.pdf" --questions-file "E:\Desktop\data\questions.txt"
```

### 多文档

```bash
python main.py --files "E:\Desktop\data\a.pdf" "E:\Desktop\data\b.docx" --questions-file "E:\Desktop\data\questions.txt"
```

### PDF 文件夹批量

```bash
python main.py --pdf-dir "E:\Desktop\pdf_data" --questions-file "E:\Desktop\data\questions.txt"
```

### 文件夹混合文档

```bash
python main.py --folder "E:\Desktop\data\mixed_docs" --questions-file "E:\Desktop\data\questions.txt"
```

### 跨文档 / 无文档统一问答

```bash
python main.py --aggregate --folder "E:\Desktop\data\docs" --questions-file "E:\Desktop\data\questions.txt"
```

### 交互模式

```bash
python main.py --interactive
```

## 第 4 层：输出文件怎么读

输出 Markdown 通常包含：
1. `## 运行信息`：开始时间、模型、temperature、timeout、并发等。
2. 每个文档（或聚合结果）的小节。
3. 每个问题的提问与回答。
4. 开启联网时的参考线索。

示例片段：

```markdown
## 文件 #1/2：sample.pdf

- **处理状态**: 成功

### 问题 1

**提问**: 请总结文档主旨

**回答**:
...
```

## 第 5 层：常见错误与排错

### 1) `未找到 API Key`

排查：
1. `.env` 是否存在且包含 `LLM_API_KEY` 或其他密钥来源配置。
2. 是否在正确目录执行命令。
3. 先运行 `python examples/00_getting_started/run.py` 验证。

### 2) `文件不存在` 或 `目录不存在`

排查：
1. Windows 路径是否写对（建议用双引号）。
2. 后缀名是否正确。
3. 对目录参数使用实际存在的目录路径。

### 3) `API 请求失败（404）`

说明：
1. 程序会自动尝试常见兼容路径。
2. 若仍失败，重点检查 `LLM_API_URL` 是否是 chat-completions 接口。

### 4) 超时

排查：
1. 在 `.env` 调大 `LLM_TIMEOUT`，例如改为 `120`。
2. 网络不稳定时先关闭 `--web-search` 复测。

## 第 6 层：下一步学习路径

建议按顺序阅读：
1. [教程目录](./tutorials/README.txt)
2. [配置说明](./configuration.md)
3. [API 调用说明](./api_usage.md)
4. `examples/README.txt`

如果你是第一次接触命令行，先跑 `examples/00 -> 01 -> 03` 三个示例，成功率最高。
