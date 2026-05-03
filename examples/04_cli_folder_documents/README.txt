示例04：CLI 文件夹通用文档处理

【适用场景】
1) 目录内混合多种格式文档。
2) 想一条命令统一处理。

【前置条件】
1) 目录存在且包含支持的格式文件。
2) 已配置 API。

【可复制命令】
python examples/04_cli_folder_documents/run.py --folder "E:\Desktop\data\mixed_docs"

【命令拆解】
1) `--folder`：递归读取目录（必填）。
2) `--files`：可选追加单文件。
3) 其余问题与增强参数同示例01。

【预期终端输出片段】
即将执行命令：
python ... main.py --folder E:\Desktop\data\mixed_docs ...
...
已输出到: conversation_history.md
处理完成: x/y

【输出文件示例片段】
## 文件 #2/6：plan.docx
- **处理状态**: 成功
...

【常见报错】
1) 目录下未找到支持格式文档。
2) 某些 Office 文件读取失败。

【排错步骤】
1) 检查目录内后缀是否为 txt/md/pdf/docx/xlsx/pptx。
2) 用原软件打开异常文件，确认文件未损坏。

【成功判定标准】
1) 终端出现 `处理完成: x/y`。
2) 输出文件记录数量与处理结果一致。
