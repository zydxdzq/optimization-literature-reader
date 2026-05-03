示例03：CLI PDF 文件夹批量问答

【适用场景】
1) 处理一个目录下的全部 PDF。
2) 重点验证批量 PDF 流程。

【前置条件】
1) `--pdf-dir` 目录真实存在。
2) 目录内有 `.pdf` 文件。

【可复制命令】
python examples/03_cli_pdf_folder/run.py --pdf-dir "E:\Desktop\pdf_data"

【命令拆解】
1) `--pdf-dir`：PDF 目录（必填）。
2) 可选问题参数与示例01一致。
3) 可选增强参数：`--web-search`、`--strictness`、`--output`。

【预期终端输出片段】
[PDF 批量问答] 启动，任务总数: 5
...
已输出到: conversation_history.md
已处理 PDF 数量: 5

【输出文件示例片段】
## 文件 #1/5：paper_a.pdf
### 问题 1
**回答**:
...

【常见报错】
1) PDF 目录不存在。
2) 目录下未找到 PDF 文件。
3) 文档无可提取文本（扫描件）。

【排错步骤】
1) 检查目录路径与权限。
2) 确认后缀是 `.pdf`。
3) 扫描件先做 OCR 再重试。

【成功判定标准】
1) 终端显示 `已处理 PDF 数量: N`。
2) 输出文件包含 N 个文件小节（或对应错误记录）。
