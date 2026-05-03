示例01：CLI 单文档问答

【适用场景】
1) 第一次跑文档问答。
2) 想验证单文档输出格式。

【前置条件】
1) 已完成示例00。
2) 准备一个可读取文档，例如 `E:\Desktop\data\sample.pdf`。

【可复制命令】
python examples/01_cli_single_document/run.py --file "E:\Desktop\data\sample.pdf"

【命令拆解】
1) `--file`：待处理文档路径（必填）。
2) 可选问题参数：
   - `--question "问题"`
   - `--question-file "question.txt"`
   - `--questions "问题1" "问题2"`
   - `--questions-file "questions.txt"`
3) 可选增强参数：
   - `--question-mode sequential|parallel`
   - `--web-search`
   - `--strictness 0-1`
   - `--output "result.md"`

【预期终端输出片段】
即将执行命令：
python ... main.py --files E:\Desktop\data\sample.pdf ...
...
已输出到: conversation_history.md
处理完成: 1/1

【输出文件示例片段】
## 文件 #1/1：sample.pdf
- **处理状态**: 成功
### 问题 1
**回答**:
...

【常见报错】
1) 文件不存在。
2) 问题文件为空。
3) API 请求失败（404/超时）。

【排错步骤】
1) 用绝对路径并确认文件存在。
2) 确保问题文件至少有一行有效问题。
3) 检查 `.env` 中 `LLM_API_URL`、`LLM_TIMEOUT`、`LLM_API_KEY`。

【成功判定标准】
1) 终端出现 `处理完成: 1/1`。
2) 输出文件中有该文档的小节与回答内容。
