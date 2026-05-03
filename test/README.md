# LLM-Doc-QA 工作目录（新手快速版）

这个目录已经准备好“配置 + 问题 + 启动脚本”的最小闭环。
初始化采用“只补齐、不覆盖”策略：已有文件不会被改写。

## 包含文件
1. `.env`：运行配置（至少填写 API Key）
2. `questions.txt`：按行多问题文件（默认问题输入）
3. `run.py`：推荐启动脚本（支持参数透传）
4. `README.md`：当前说明文档
5. `requirements.txt`：依赖清单

## 首次使用（建议严格按顺序）
1. 编辑 `.env`，至少填写：

```env
LLM_API_KEY=你的密钥
LLM_API_URL=https://api.deepseek.com/v1/chat/completions
LLM_MODEL=deepseek-reasoner
```

2. 安装依赖：

```bash
pip install -r requirements.txt
```

3. 准备文档目录（默认：`E:\Desktop\pdf_data`）并放入 PDF。
4. 检查问题文件 `questions.txt`（每行一个问题）。
5. 运行：

```bash
python run.py
```

## 默认行为（不传参数时）
1. 默认文档目录：`--pdf-dir E:\Desktop\pdf_data`
2. 默认问题文件：`--questions-file questions.txt`
3. 若 `questions.txt` 不存在但 `question.txt` 存在，自动切换为：`--question-file question.txt`
4. 若默认 PDF 目录不存在，`run.py` 会先提示并退出，不会继续提交请求。

## 常用命令（可直接复制）
1. 使用默认多问题文件：

```bash
python run.py --pdf-dir "E:\Desktop\pdf_data" --questions-file "questions.txt"
```

2. 使用整文件单问题：

```bash
python run.py --pdf-dir "E:\Desktop\pdf_data" --question-file "question.txt"
```

3. 直接写单条问题：

```bash
python run.py --pdf-dir "E:\Desktop\pdf_data" --question "介绍你自己"
```

4. 指定输出文件：

```bash
python run.py --pdf-dir "E:\Desktop\pdf_data" --questions-file "questions.txt" --output "my_result.md"
```

## 输出说明
1. 不传 `--output` 时，默认写入 `.env` 中 `OUTPUT_FILE`（默认 `conversation_history.md`）。
2. 输出文件为 Markdown，可直接打开查看。
3. 问题来源支持混合传入，合并顺序固定为：
   `--question` -> `--question-file` -> `--questions` -> `--questions-file`。

## 常见问题与排错
1. `未找到 API Key`：检查 `.env` 中 `LLM_API_KEY` 或其他密钥来源配置。
2. `--pdf-dir 指定目录不存在`：创建目录并放入 PDF，或改为你的真实路径。
3. `问题文件没有有效问题`：确认问题文件至少有一行非空文本。
4. `API 请求失败（404/超时）`：检查 `LLM_API_URL`，并适当调大 `LLM_TIMEOUT`。

## 成功判定标准
1. 终端出现 `已输出到:`。
2. 输出文件中存在“运行信息”和至少一个“问题/回答”小节。
