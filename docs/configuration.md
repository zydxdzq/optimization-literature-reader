# 配置说明（通用 LLM 版本）

本文档是“从零可用”的配置手册。你只需要按顺序做，就能跑通项目。

## 1. 必须知道的 3 个文件

1. `.env`：运行时配置（你自己本地使用）
2. `.env.example`：配置模板（可复制生成 `.env`）
3. `requirements.txt`：Python 依赖列表

## 1.1 `.env` 生效优先级（重要）

程序会按以下优先级加载配置（高 -> 低）：

1. `LLM_ENV_FILE` 指定的 `.env`
2. 当前运行目录下的 `.env`
3. 项目根目录下的 `.env`
4. 系统环境变量

这意味着：只要你在工作目录里配置了 `.env`，它会覆盖同名系统环境变量，避免出现“同一命令在不同目录结果不一致”。

## 2. 最低可用配置

只要配置下面两项，项目就能启动：

```env
LLM_API_KEY=你的密钥
LLM_API_URL=https://api.deepseek.com/v1/chat/completions
```

`LLM_MODEL` 建议也一起配置，例如：

```env
LLM_MODEL=deepseek-reasoner
```

## 3. 推荐的安全密钥方案（避免明文写在 .env）

### 方案 A：密钥文件（最易落地）

1. 在项目外创建文件，例如 `C:\secure\llm_api_key.txt`
2. 文件中只写一行 API Key
3. 在 `.env` 写：

```env
LLM_API_KEY_FILE=C:\secure\llm_api_key.txt
```

### 方案 B：系统钥匙串（更安全）

1. 安装 `keyring`：`pip install keyring`
2. 把密钥保存到系统钥匙串
3. 在 `.env` 写：

```env
LLM_KEYRING_SERVICE=your_service
LLM_KEYRING_USERNAME=your_username
```

### 方案 C：外部命令（密码管理器 CLI）

如果你有密码管理器命令行工具，可以在 `.env` 写：

```env
LLM_API_KEY_COMMAND=your_secret_cli_command
```

程序会执行命令并读取标准输出作为密钥。

## 4. 全量配置项说明

### API 与模型

- `LLM_API_KEY`：直接提供 API Key（不推荐长期明文）
- `LLM_API_KEY_FILE`：密钥文件路径（推荐）
- `LLM_KEYRING_SERVICE`：系统钥匙串服务名
- `LLM_KEYRING_USERNAME`：系统钥匙串用户名
- `LLM_API_KEY_COMMAND`：外部命令获取密钥
- `LLM_API_URL`：模型平台 chat-completions 接口地址
- `LLM_MODEL`：模型名称
- `LLM_CONFIG_DEBUG`：是否打印配置来源调试信息（`true/false`）
- `LLM_AUTH_HEADER_NAME`：鉴权请求头名称，默认 `Authorization`
- `LLM_AUTH_HEADER_PREFIX`：鉴权前缀，默认 `Bearer`
- `LLM_EXTRA_HEADERS_JSON`：额外请求头（JSON 字符串）
- `LLM_EXTRA_BODY_JSON`：额外请求体字段（JSON 字符串）

### 推理与请求参数

- `LLM_TEMPERATURE`：温度系数，默认 `1.0`
  - DeepSeek 推荐：代码生成/数学解题 `0.0`
  - DeepSeek 推荐：数据抽取/分析 `1.0`
  - DeepSeek 推荐：通用对话 `1.3`
  - DeepSeek 推荐：翻译 `1.3`
  - DeepSeek 推荐：创意类写作/诗歌创作 `1.5`
- `LLM_TIMEOUT`：请求超时秒数，默认 `60`
- `LLM_MAX_TOKENS`：最大输出 token，默认 `20000`（设为 `0` 可不传该字段）

### 处理行为

- `MAX_WORKERS`：并发工作线程数，默认使用系统可用最大逻辑线程数（留空即自动）
- `EXECUTOR_TYPE`：当前仅支持 `threading`
- `QUESTION_EXECUTION_MODE`：多问题执行模式，`sequential` 或 `parallel`
- `WEB_SEARCH_ENABLED`：是否默认开启联网检索（默认 `false`）
- `WEB_SEARCH_TOP_K`：联网检索每题最多抓取的候选链接数
- `WEB_SEARCH_TIMEOUT`：联网检索请求超时（秒）
- `STRICTNESS`：文档严格度，范围 `0-1`，默认 `1.0`（可与联网检索同时生效）
  - `1.0`：严格依据文档，不补充外部知识
  - `0.0`：可在文档基础上补充你确信正确的外部理解
- `SEND_MODE`：`text` 或 `base64`
- `MAX_CONTEXT_CHARS`：文档文本最大上下文长度
- `MAX_BASE64_BYTES`：PDF Base64 发送模式下的最大字节
- `MAX_CONTENT_LENGTH`：读取文档后的统一截断长度
- `AGGREGATE_CONTEXT_CHARS`：跨文档聚合上下文最大长度（默认 `200000`）

### 输出与路径

- `QUESTIONS_FILE`：默认问题输入文件路径（按行读取多个问题；仅在未传任何问题参数时使用）
- `OUTPUT_FILE`：统一默认输出文件路径（结果与历史合并）
- `LLM_ENV_FILE`：可选，显式指定 `.env` 文件路径

### 问题参数说明（CLI）

- `--question`：单条问题
- `--question-file`：整文件作为一个问题（保留换行，仅去首尾空白）
- `--questions`：多条问题
- `--questions-file`：按行读取多条问题（支持空行与 `#` 注释行）
- 多来源可同时使用，合并顺序固定为：
  `--question` -> `--question-file` -> `--questions` -> `--questions-file`
- 当以上参数都未提供时，才回退读取 `QUESTIONS_FILE`

### API 404 自动兜底

- 当 `LLM_API_URL` 返回 `404` 时，程序会自动尝试有限的 chat-completions 兼容路径。
- 若全部失败，错误信息会包含尝试过的 URL 列表、状态码和响应片段，便于快速定位。

## 5. 建议的 .env 模板（可直接复制）

```env
# ===== API 基础 =====
LLM_API_URL=https://api.deepseek.com/v1/chat/completions
LLM_MODEL=deepseek-reasoner
LLM_CONFIG_DEBUG=false

# ===== 密钥（四选一即可）=====
LLM_API_KEY=
# LLM_API_KEY_FILE=C:\secure\llm_api_key.txt
# LLM_KEYRING_SERVICE=your_service
# LLM_KEYRING_USERNAME=your_username
# LLM_API_KEY_COMMAND=your_secret_cli_command

# ===== 请求参数 =====
# DeepSeek temperature 建议：
# 代码生成/数学解题：0.0
# 数据抽取/分析：1.0
# 通用对话：1.3
# 翻译：1.3
# 创意类写作/诗歌创作：1.5
LLM_TEMPERATURE=1.0
LLM_TIMEOUT=60
LLM_MAX_TOKENS=20000

# ===== 可选扩展 =====
LLM_AUTH_HEADER_NAME=Authorization
LLM_AUTH_HEADER_PREFIX=Bearer
LLM_EXTRA_HEADERS_JSON={}
LLM_EXTRA_BODY_JSON={}

# ===== 处理参数 =====
MAX_WORKERS=
EXECUTOR_TYPE=threading
QUESTION_EXECUTION_MODE=sequential
WEB_SEARCH_ENABLED=false
WEB_SEARCH_TOP_K=5
WEB_SEARCH_TIMEOUT=15
STRICTNESS=1.0
SEND_MODE=text
MAX_CONTEXT_CHARS=60000
MAX_BASE64_BYTES=2000000
MAX_CONTENT_LENGTH=5000
AGGREGATE_CONTEXT_CHARS=200000

# ===== 输入与输出 =====
QUESTIONS_FILE=questions.txt
OUTPUT_FILE=conversation_history.md
```
