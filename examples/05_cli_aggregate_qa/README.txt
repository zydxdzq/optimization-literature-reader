示例05：CLI 跨文档 / 无文档统一问答

【适用场景】
1) 同一组问题需要统一结论。
2) 或者直接做无文档问答。

【前置条件】
1) API 可用。
2) 至少提供一个问题来源。

【可复制命令】
1) 跨文档：
   python examples/05_cli_aggregate_qa/run.py --files "E:\Desktop\data\a.pdf" "E:\Desktop\data\b.docx"
2) 无文档：
   python examples/05_cli_aggregate_qa/run.py --question "介绍你自己"

【命令拆解】
1) `--files` / `--folder` 可选，不传即无文档模式。
2) 问题参数支持四类来源。
3) 可选增强参数：`--question-mode`、`--web-search`、`--strictness`、`--output`。

【预期终端输出片段】
已输出到: conversation_history.md
参考文档数量: 2
回答问题数量: 3

【输出文件示例片段】
## 跨文档/无文档统一问答结果
### 问题 1
**回答**:
...

【常见报错】
1) 误以为必须传文档。
2) 问题为空或问题文件无有效行。

【排错步骤】
1) 无文档场景直接传 `--question` 或 `--questions`。
2) 检查问题文件内容，至少保留一行有效文本。

【成功判定标准】
1) 终端显示“参考文档数量”和“回答问题数量”。
2) 输出文件存在聚合结果小节。
