示例07：Python API 直接调用

【适用场景】
1) 将项目能力嵌入你自己的 Python 程序。
2) 需要在代码中拿到结构化问答结果。

【前置条件】
1) 你可以运行 Python 脚本。
2) API 配置已完成。

【可复制命令】
python examples/07_python_api_client/run.py

自定义命令：
python examples/07_python_api_client/run.py --text-file "E:\Desktop\data\doc.txt" --question "请总结本文重点"

【命令拆解】
1) `--text-file`：示例文本路径。
2) `--question`：问题文本。
3) `--question-mode`：sequential/parallel。
4) `--web-search`：启用联网检索。
5) `--strictness`：文档严格度。

【预期终端输出片段】
问题: 请总结这段文本的核心信息。
回答: ...
参考链接:
1. https://...

【常见报错】
1) 文本文件不存在。
2) API Key 缺失。
3) 接口请求失败。

【排错步骤】
1) 指定正确的 `--text-file`。
2) 先执行示例00验证密钥。
3) 检查 `.env` 中 API 地址与超时配置。

【成功判定标准】
1) 终端能打印问题与回答。
2) 脚本返回码为 0。
