示例总览（新手友好版）

【先做这两件事】
1) 安装依赖：`pip install -r requirements.txt`
2) 配置 API：参考 `docs/configuration.md`

【建议执行顺序】
1) `examples/00_getting_started`：检查密钥读取
2) `examples/01_cli_single_document`：单文档最小闭环
3) `examples/03_cli_pdf_folder`：重点批处理场景
4) 再按业务需要选择 02/04/05/06/07/08/09

【教程与示例映射】
1) docs/tutorials/00_新手必读.txt -> examples/00_getting_started
2) docs/tutorials/01_单文档问答教程.txt -> examples/01_cli_single_document
3) docs/tutorials/02_多文档批量问答教程.txt -> examples/02_cli_batch_documents
4) docs/tutorials/03_PDF文件夹批量问答教程.txt -> examples/03_cli_pdf_folder
5) docs/tutorials/04_文件夹通用文档处理教程.txt -> examples/04_cli_folder_documents
6) docs/tutorials/05_跨文档_无文档统一问答教程.txt -> examples/05_cli_aggregate_qa
7) docs/tutorials/06_交互模式教程.txt -> examples/06_interactive_mode
8) docs/tutorials/07_API模块直接调用教程.txt -> examples/07_python_api_client
9) docs/tutorials/08_进度条批处理教程.txt -> examples/08_cli_progress_batch
10) docs/tutorials/09_工作目录初始化教程.txt -> examples/09_workspace_init

【统一说明】
1) 每个示例目录都包含 `run.py` 与 `README.txt`。
2) 示例 `run.py` 会先打印“即将执行命令：...”，再调用 `main.py`。
3) 大多数示例在未传问题参数时会自动使用示例目录内 `questions.txt`。
4) 问题来源合并顺序固定为：
   `--question` -> `--question-file` -> `--questions` -> `--questions-file`。
5) `--question-file` 是整文件单题；`--questions-file` 是按行多题。
