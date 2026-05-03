教程总入口（分层教学版）

本目录面向混合读者：
1) 主线步骤尽量直给命令，帮助你快速跑通。
2) 每篇都补充新手常见错误与排错动作。
3) 每篇都提供“成功判定标准”，方便自检。

建议阅读顺序：
1) ../quickstart.md
2) 00_新手必读.txt
3) 按业务场景阅读 01-09

模块 A：CLI 文档问答
1. 01_单文档问答教程.txt
2. 02_多文档批量问答教程.txt
3. 03_PDF文件夹批量问答教程.txt
4. 04_文件夹通用文档处理教程.txt
5. 05_跨文档_无文档统一问答教程.txt

模块 B：交互与 API
6. 06_交互模式教程.txt
7. 07_API模块直接调用教程.txt

模块 C：运行增强
8. 08_进度条批处理教程.txt
9. 09_工作目录初始化教程.txt

统一规则（所有教程通用）：
1) 问题来源支持四类：`--question`、`--question-file`、`--questions`、`--questions-file`。
2) 合并顺序固定：`--question` -> `--question-file` -> `--questions` -> `--questions-file`。
3) `--question-file` 是“整文件单问题”，`--questions-file` 是“按行多问题”。
4) 四类来源都未提供时，回退读取 `.env` 中 `QUESTIONS_FILE`（默认 `questions.txt`）。
5) 不传 `--output` 时，默认写入 `.env` 中 `OUTPUT_FILE`（默认 `conversation_history.md`）。
6) 默认不联网；如需联网加 `--web-search`。
7) `--strictness` 与 `--web-search` 相互独立，可同时设置。

教程模板说明（本次统一结构）：
1) 适用场景
2) 前置条件
3) 最小命令
4) 参数拆解
5) 预期输出
6) 常见错误
7) 排错步骤
8) 成功判定标准
9) 继续学习
