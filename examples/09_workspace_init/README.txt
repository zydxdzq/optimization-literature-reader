示例09：工作目录初始化

【适用场景】
1) 你希望创建一个独立目录来运行项目。
2) 你希望把配置、问题与运行脚本放在同一处。

【前置条件】
1) 对目标目录有写入权限。
2) 项目根目录可访问。

【可复制命令】
python examples/09_workspace_init/run.py --workspace "E:\Desktop\my_workspace"

【命令拆解】
1) `--workspace`：目标目录路径。
2) 脚本本质调用：`python main.py --init-workspace <路径>`。
3) 目录初始化策略：不覆盖已有文件，仅补齐缺失项。

【预期终端输出片段】
工作目录初始化完成: E:\Desktop\my_workspace
.env: E:\Desktop\my_workspace\.env
questions: E:\Desktop\my_workspace\questions.txt
run.py: E:\Desktop\my_workspace\run.py
README.md: E:\Desktop\my_workspace\README.md
requirements.txt: E:\Desktop\my_workspace\requirements.txt

【输出文件示例片段】
初始化后目录包含：`.env`、`questions.txt`、`run.py`、`README.md`、`requirements.txt`。

【常见报错】
1) 目标目录权限不足。
2) 初始化后 run.py 默认参数中的目录不存在。

【排错步骤】
1) 换到用户目录下初始化。
2) 编辑生成后的 `run.py` 参数或执行时手动传入真实参数。

【成功判定标准】
1) 5 个基础文件全部存在。
2) 进入该目录后可执行 `python run.py`。
