"""工作目录初始化工具。

提供 `--init-workspace` 初始化能力：
1. 生成开箱可跑的独立目录；
2. 已存在文件不覆盖，只补齐缺失项；
3. 为新手提供最小闭环的默认模板与说明。
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Dict, List

from app_config.env_config import PROJECT_ROOT

DEFAULT_PDF_DIR = r"E:\Desktop\pdf_data"
DEFAULT_MULTI_FILE = "questions.txt"
DEFAULT_SINGLE_FILE = "question.txt"


def _normalize_non_empty(value: str, field_name: str) -> str:
    """标准化非空字符串，空值时抛出友好错误。"""
    normalized = (value or "").strip()
    if not normalized:
        raise ValueError(f"{field_name} 不能为空。")
    return normalized


def _resolve_workspace_path(target_dir: str) -> Path:
    """解析并校验工作目录路径。"""
    raw = _normalize_non_empty(target_dir, "--init-workspace 目标目录")
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        candidate = (Path.cwd() / candidate)
    if candidate.exists() and candidate.is_file():
        raise ValueError(f"--init-workspace 指向的是文件，不是目录：{candidate}")
    return candidate.resolve()


def _ensure_dir(path: Path) -> None:
    """确保目录存在。"""
    path.mkdir(parents=True, exist_ok=True)


def _write_if_missing(
    path: Path,
    content: str,
    created: List[str],
    skipped: List[str],
    root: Path,
) -> None:
    """仅在文件不存在时写入内容。"""
    if path.exists():
        skipped.append(str(path.relative_to(root)))
        return
    _ensure_dir(path.parent)
    path.write_text(content, encoding="utf-8")
    created.append(str(path.relative_to(root)))


def _copy_if_missing(
    src: Path,
    dst: Path,
    created: List[str],
    skipped: List[str],
    root: Path,
) -> None:
    """仅在目标文件不存在时复制。"""
    if dst.exists():
        skipped.append(str(dst.relative_to(root)))
        return
    _ensure_dir(dst.parent)
    shutil.copy2(src, dst)
    created.append(str(dst.relative_to(root)))


def _build_full_env_template(default_questions_file: str = DEFAULT_MULTI_FILE) -> str:
    """生成完整 `.env` 模板。"""
    questions_file = _normalize_non_empty(default_questions_file, "默认多问题文件名")
    lines = [
        "# ===== API 基础 =====",
        "# 可选：显式指定环境文件路径",
        "# 示例：LLM_ENV_FILE=.\\.env",
        "LLM_API_URL=https://api.deepseek.com/v1/chat/completions",
        "LLM_MODEL=deepseek-reasoner",
        "# LLM_CONFIG_DEBUG：是否打印生效配置来源（true/false）",
        "LLM_CONFIG_DEBUG=false",
        "",
        "# ===== 密钥来源（四选一） =====",
        "LLM_API_KEY=",
        "# 示例：LLM_API_KEY_FILE=C:\\secure\\llm_api_key.txt",
        "# 示例：LLM_KEYRING_SERVICE=your_service_name",
        "# 示例：LLM_KEYRING_USERNAME=your_username",
        "# 示例：LLM_API_KEY_COMMAND=your_secret_cli_command",
        "",
        "# ===== 鉴权与扩展 =====",
        "LLM_AUTH_HEADER_NAME=Authorization",
        "LLM_AUTH_HEADER_PREFIX=Bearer",
        "LLM_EXTRA_HEADERS_JSON={}",
        "LLM_EXTRA_BODY_JSON={}",
        "",
        "# ===== 请求参数 =====",
        "# DeepSeek temperature 建议：",
        "# 代码生成/数学解题：0.0",
        "# 数据抽取/分析：1.0",
        "# 通用对话：1.3",
        "# 翻译：1.3",
        "# 创意类写作/诗歌创作：1.5",
        "LLM_TEMPERATURE=1.0",
        "LLM_TIMEOUT=60",
        "LLM_MAX_TOKENS=20000",
        "",
        "# ===== 执行与问答行为 =====",
        "# MAX_WORKERS：留空时默认使用系统可用最大逻辑线程数",
        "MAX_WORKERS=",
        "EXECUTOR_TYPE=threading",
        "QUESTION_EXECUTION_MODE=sequential",
        "WEB_SEARCH_ENABLED=false",
        "WEB_SEARCH_TOP_K=5",
        "WEB_SEARCH_TIMEOUT=15",
        "STRICTNESS=1.0",
        "SEND_MODE=text",
        "MAX_CONTEXT_CHARS=60000",
        "MAX_BASE64_BYTES=2000000",
        "MAX_CONTENT_LENGTH=5000",
        "AGGREGATE_CONTEXT_CHARS=200000",
        "",
        "# ===== 输入与输出 =====",
        "# QUESTIONS_FILE：默认问题输入文件（按行多问题）",
        "# 若需“整文件单问题”，运行时可改用 --question-file",
        f"QUESTIONS_FILE={questions_file}",
        "# OUTPUT_FILE：统一默认输出文件",
        "OUTPUT_FILE=conversation_history.md",
        "",
    ]
    return "\n".join(lines)


def _build_run_py(
    main_py_abs: Path,
    default_pdf_dir: str = DEFAULT_PDF_DIR,
    default_multi_file: str = DEFAULT_MULTI_FILE,
    default_single_file: str = DEFAULT_SINGLE_FILE,
) -> str:
    """生成可直接执行的 `run.py` 包装脚本。"""
    pdf_dir = _normalize_non_empty(default_pdf_dir, "默认 PDF 目录")
    multi_file = _normalize_non_empty(default_multi_file, "默认多问题文件名")
    single_file = _normalize_non_empty(default_single_file, "默认单问题文件名")

    lines = [
        "# 自动生成的启动脚本（建议新手优先使用）。",
        "# 直接运行：python run.py",
        f"# 默认等价：python run.py --pdf-dir {pdf_dir} --questions-file {multi_file}",
        "# 传参运行：python run.py --pdf-dir 你的目录 --questions-file 你的问题文件",
        "",
        "from __future__ import annotations",
        "",
        "import subprocess",
        "import sys",
        "from pathlib import Path",
        "",
        "_workspace = Path(__file__).resolve().parent",
        f"_main = Path({str(main_py_abs)!r})",
        "_args = sys.argv[1:]",
        f"_default_pdf_dir = {pdf_dir!r}",
        f"_default_multi_file = {multi_file!r}",
        f"_default_single_file = {single_file!r}",
        "",
        "if not _main.exists():",
        "    print(f'错误：未找到主程序 main.py：{_main}')",
        "    print('可能是项目目录已移动。请重新执行 --init-workspace，或手动更新 run.py 中 _main 路径。')",
        "    raise SystemExit(1)",
        "",
        "if not _args:",
        "    _multi_path = _workspace / _default_multi_file",
        "    _single_path = _workspace / _default_single_file",
        "    if (not _multi_path.exists()) and _single_path.exists():",
        "        print('提示：未找到 questions.txt，但检测到 question.txt。')",
        "        print('将自动使用整文件单问题模式（--question-file question.txt）。')",
        "        _args = ['--pdf-dir', _default_pdf_dir, '--question-file', _default_single_file]",
        "    else:",
        "        _args = ['--pdf-dir', _default_pdf_dir, '--questions-file', _default_multi_file]",
        "",
        "if '--pdf-dir' in _args:",
        "    _index = _args.index('--pdf-dir')",
        "    if _index + 1 < len(_args):",
        "        _pdf_dir = Path(_args[_index + 1]).expanduser()",
        "        if not _pdf_dir.exists():",
        "            print(f'提示：--pdf-dir 指定目录不存在：{_pdf_dir}')",
        "            print('请先创建目录并放入 PDF，或改为你本地真实目录后重试。')",
        "            raise SystemExit(1)",
        "        if not _pdf_dir.is_dir():",
        "            print(f'提示：--pdf-dir 不是目录：{_pdf_dir}')",
        "            raise SystemExit(1)",
        "",
        "_cmd = [sys.executable, str(_main), *_args]",
        "print('即将执行命令：')",
        "print(' '.join(_cmd))",
        "raise SystemExit(subprocess.run(_cmd, cwd=str(_workspace), check=False).returncode)",
        "",
    ]
    return "\n".join(lines)


def _build_workspace_readme(
    default_pdf_dir: str = DEFAULT_PDF_DIR,
    default_multi_file: str = DEFAULT_MULTI_FILE,
    default_single_file: str = DEFAULT_SINGLE_FILE,
) -> str:
    """生成工作目录 `README.md` 内容。"""
    pdf_dir = _normalize_non_empty(default_pdf_dir, "默认 PDF 目录")
    multi_file = _normalize_non_empty(default_multi_file, "默认多问题文件名")
    single_file = _normalize_non_empty(default_single_file, "默认单问题文件名")

    lines = [
        "# LLM-Doc-QA 工作目录（新手快速版）",
        "",
        "这个目录已经准备好“配置 + 问题 + 启动脚本”的最小闭环。",
        "初始化采用“只补齐、不覆盖”策略：已有文件不会被改写。",
        "",
        "## 包含文件",
        "1. `.env`：运行配置（至少填写 API Key）",
        f"2. `{multi_file}`：按行多问题文件（默认问题输入）",
        "3. `run.py`：推荐启动脚本（支持参数透传）",
        "4. `README.md`：当前说明文档",
        "5. `requirements.txt`：依赖清单",
        "",
        "## 首次使用（建议严格按顺序）",
        "1. 编辑 `.env`，至少填写：",
        "",
        "```env",
        "LLM_API_KEY=你的密钥",
        "LLM_API_URL=https://api.deepseek.com/v1/chat/completions",
        "LLM_MODEL=deepseek-reasoner",
        "```",
        "",
        "2. 安装依赖：",
        "",
        "```bash",
        "pip install -r requirements.txt",
        "```",
        "",
        f"3. 准备文档目录（默认：`{pdf_dir}`）并放入 PDF。",
        f"4. 检查问题文件 `{multi_file}`（每行一个问题）。",
        "5. 运行：",
        "",
        "```bash",
        "python run.py",
        "```",
        "",
        "## 默认行为（不传参数时）",
        f"1. 默认文档目录：`--pdf-dir {pdf_dir}`",
        f"2. 默认问题文件：`--questions-file {multi_file}`",
        f"3. 若 `{multi_file}` 不存在但 `{single_file}` 存在，自动切换为：`--question-file {single_file}`",
        "4. 若默认 PDF 目录不存在，`run.py` 会先提示并退出，不会继续提交请求。",
        "",
        "## 常用命令（可直接复制）",
        "1. 使用默认多问题文件：",
        "",
        "```bash",
        f"python run.py --pdf-dir \"{pdf_dir}\" --questions-file \"{multi_file}\"",
        "```",
        "",
        "2. 使用整文件单问题：",
        "",
        "```bash",
        f"python run.py --pdf-dir \"{pdf_dir}\" --question-file \"{single_file}\"",
        "```",
        "",
        "3. 直接写单条问题：",
        "",
        "```bash",
        f"python run.py --pdf-dir \"{pdf_dir}\" --question \"介绍你自己\"",
        "```",
        "",
        "4. 指定输出文件：",
        "",
        "```bash",
        f"python run.py --pdf-dir \"{pdf_dir}\" --questions-file \"{multi_file}\" --output \"my_result.md\"",
        "```",
        "",
        "## 输出说明",
        "1. 不传 `--output` 时，默认写入 `.env` 中 `OUTPUT_FILE`（默认 `conversation_history.md`）。",
        "2. 输出文件为 Markdown，可直接打开查看。",
        "3. 问题来源支持混合传入，合并顺序固定为：",
        "   `--question` -> `--question-file` -> `--questions` -> `--questions-file`。",
        "",
        "## 常见问题与排错",
        "1. `未找到 API Key`：检查 `.env` 中 `LLM_API_KEY` 或其他密钥来源配置。",
        "2. `--pdf-dir 指定目录不存在`：创建目录并放入 PDF，或改为你的真实路径。",
        "3. `问题文件没有有效问题`：确认问题文件至少有一行非空文本。",
        "4. `API 请求失败（404/超时）`：检查 `LLM_API_URL`，并适当调大 `LLM_TIMEOUT`。",
        "",
        "## 成功判定标准",
        "1. 终端出现 `已输出到:`。",
        "2. 输出文件中存在“运行信息”和至少一个“问题/回答”小节。",
        "",
    ]
    return "\n".join(lines)


def init_workspace(
    target_dir: str,
    _default_pdf_dir: str = DEFAULT_PDF_DIR,
    _default_multi_file: str = DEFAULT_MULTI_FILE,
    _default_single_file: str = DEFAULT_SINGLE_FILE,
) -> Dict[str, str | List[str] | int]:
    """初始化极简独立工作目录（不覆盖已有文件）。"""
    workspace = _resolve_workspace_path(target_dir)
    default_pdf_dir = _normalize_non_empty(_default_pdf_dir, "默认 PDF 目录")
    default_multi_file = _normalize_non_empty(_default_multi_file, "默认多问题文件名")
    default_single_file = _normalize_non_empty(_default_single_file, "默认单问题文件名")

    _ensure_dir(workspace)
    created_files: List[str] = []
    skipped_files: List[str] = []

    questions_path = workspace / default_multi_file

    _write_if_missing(
        workspace / ".env",
        _build_full_env_template(default_multi_file),
        created_files,
        skipped_files,
        workspace,
    )
    _write_if_missing(
        questions_path,
        "一句话总结本文档的核心内容\n总结本文档的要点\n若文档包含数据或指标，简要说明它们的意义\n",
        created_files,
        skipped_files,
        workspace,
    )
    _write_if_missing(
        workspace / "run.py",
        _build_run_py(
            (PROJECT_ROOT / "main.py").resolve(),
            default_pdf_dir=default_pdf_dir,
            default_multi_file=default_multi_file,
            default_single_file=default_single_file,
        ),
        created_files,
        skipped_files,
        workspace,
    )
    _write_if_missing(
        workspace / "README.md",
        _build_workspace_readme(
            default_pdf_dir=default_pdf_dir,
            default_multi_file=default_multi_file,
            default_single_file=default_single_file,
        ),
        created_files,
        skipped_files,
        workspace,
    )

    requirements_src = PROJECT_ROOT / "requirements.txt"
    requirements_dst = workspace / "requirements.txt"
    if requirements_src.exists():
        _copy_if_missing(
            requirements_src,
            requirements_dst,
            created_files,
            skipped_files,
            workspace,
        )
    else:
        _write_if_missing(
            requirements_dst,
            "requests\npython-dotenv\n",
            created_files,
            skipped_files,
            workspace,
        )

    return {
        "workspace": str(workspace),
        "env_file": str(workspace / ".env"),
        "questions_file": str(questions_path),
        "run_file": str(workspace / "run.py"),
        "readme_file": str(workspace / "README.md"),
        "requirements_file": str(requirements_dst),
        "created_files": created_files,
        "skipped_files": skipped_files,
        "created_count": len(created_files),
        "skipped_count": len(skipped_files),
    }
