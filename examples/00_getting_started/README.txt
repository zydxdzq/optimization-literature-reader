示例00：新手环境与密钥检查

【适用场景】
1) 先验证 `.env` 是否生效。
2) 确认程序能读取 API Key。

【前置条件】
1) 已安装依赖：`pip install -r requirements.txt`
2) 已配置 `.env`（至少包含 API Key 相关配置）

【可复制命令】
python examples/00_getting_started/run.py

【命令拆解】
1) 此脚本会调用 `Config.validate()`。
2) 仅打印密钥长度，不打印密钥原文。

【预期终端输出片段】
API Key 读取成功。
密钥长度: 64
提示：程序不会输出密钥原文。

【常见报错】
1) 未找到 API Key。
2) Python 环境未安装依赖。

【排错步骤】
1) 检查 `.env`：`LLM_API_KEY` 或 `LLM_API_KEY_FILE` 是否已设置。
2) 重装依赖：`pip install -r requirements.txt`。
3) 重新执行本示例，成功后再跑其它示例。

【成功判定标准】
1) 命令退出码为 0。
2) 终端出现“API Key 读取成功”。
