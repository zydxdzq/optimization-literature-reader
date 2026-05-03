"""命令行入口模块。"""

from __future__ import annotations

import argparse
from typing import List, Optional

from app.questions import load_questions
from app.pipeline import ProcessingPipeline
from app.interactive import run_interactive
from app.workspace import init_workspace
from app_config import Config


def _is_api_error_answer(answer_text: str) -> bool:
    """判断回答内容是否属于 API 失败类文本。"""
    if not answer_text:
        return False
    markers = (
        "API 请求失败",
        "JSON 解析失败",
        "并行处理异常",
        "HTTP 404",
        "404",
    )
    return any(marker in answer_text for marker in markers)


def _count_api_error_answers(qa_items: List[dict]) -> int:
    """统计问答列表中 API 失败项数量。"""
    count = 0
    for qa in qa_items or []:
        answer = qa.get("answer", "")
        if isinstance(answer, str) and _is_api_error_answer(answer):
            count += 1
    return count


def _print_api_error_hint(count: int) -> None:
    """输出 API 失败类提示。"""
    if count <= 0:
        return
    print(f"警告：检测到 {count} 条问答包含 API 错误信息。")
    print("建议检查：LLM_API_URL 是否正确、接口是否支持 chat-completions、超时/网络是否正常。")


def _parse_args() -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description=(
            "统一文档处理入口：支持普通文档、PDF 文件夹、跨文档/无文档统一问答、"
            "交互模式与工作目录初始化。"
        )
    )
    parser.add_argument("--interactive", action="store_true", help="启用交互模式")
    parser.add_argument("--init-workspace", default=None, help="初始化独立工作目录模板")

    parser.add_argument("--files", nargs="*", default=[], help="文档路径列表")
    parser.add_argument("--folder", default=None, help="文档目录路径（递归读取支持格式）")
    parser.add_argument("--pdf-dir", default=None, help="PDF 目录（PDF 批处理模式）")
    parser.add_argument("--aggregate", action="store_true", help="跨文档/无文档统一回答问题")

    parser.add_argument("--question", default=None, help="单条问题文本（作为一个问题）")
    parser.add_argument(
        "--question-file",
        default=None,
        help="单问题文件路径（整文件内容作为一个问题）",
    )
    parser.add_argument("--questions", nargs="*", default=None, help="多问题列表（可多个）")
    parser.add_argument(
        "--questions-file",
        default=None,
        help="多问题文件路径（按行读取；仅在未提供任何问题参数时回退 .env 中 QUESTIONS_FILE）",
    )
    parser.add_argument(
        "--question-mode",
        choices=["sequential", "parallel"],
        default=Config.QUESTION_EXECUTION_MODE,
        help="多问题处理模式：sequential（串行）或 parallel（并行）",
    )
    parser.add_argument(
        "--web-search",
        action=argparse.BooleanOptionalAction,
        default=Config.WEB_SEARCH_ENABLED,
        help="启用联网检索（回答中会附参考链接）",
    )
    parser.add_argument(
        "--strictness",
        type=float,
        default=Config.STRICTNESS,
        help="文档严格度，范围 0-1，默认 1（可与 --web-search 同时使用）",
    )

    parser.add_argument("--session-id", default=None, help="会话 ID（普通文档模式可选）")
    parser.add_argument(
        "--output",
        default=None,
        help="输出文件路径（不传则默认写入 .env 中 OUTPUT_FILE）",
    )
    return parser.parse_args()


def _merge_file_inputs(cli_files: List[str], folder_files: List[str]) -> List[str]:
    """合并并去重文件路径，保持输入顺序稳定。"""
    merged: List[str] = []
    seen = set()
    for file_path in list(cli_files) + list(folder_files):
        if file_path in seen:
            continue
        merged.append(file_path)
        seen.add(file_path)
    return merged


def _resolve_single_question_display_mode(
    args: argparse.Namespace,
    questions: List[str],
) -> tuple[bool, Optional[str]]:
    """解析是否启用“单题去重展示”。"""
    has_single_question_arg = bool((args.question or "").strip()) or args.question_file is not None
    dedupe_question_display = has_single_question_arg and len(questions) == 1
    shared_question = questions[0] if dedupe_question_display else None
    return dedupe_question_display, shared_question


def run_cli() -> None:
    """统一 CLI 调度入口。"""
    args = _parse_args()
    if args.strictness < 0 or args.strictness > 1:
        raise SystemExit("--strictness 取值范围必须是 0 到 1。")

    if args.init_workspace:
        try:
            created = init_workspace(args.init_workspace)
        except (ValueError, OSError) as error:
            raise SystemExit(f"初始化失败：{error}") from error

        print(f"工作目录初始化完成: {created['workspace']}")
        print(f".env: {created['env_file']}")
        print(f"questions: {created['questions_file']}")
        print(f"run.py: {created['run_file']}")
        print(f"README.md: {created['readme_file']}")
        print(f"requirements.txt: {created['requirements_file']}")
        print("默认输出文件: .env 中 OUTPUT_FILE（默认 conversation_history.md）")
        print(f"已创建文件: {created.get('created_count', 0)}")
        print(f"已跳过文件: {created.get('skipped_count', 0)}")

        created_files = list(created.get("created_files") or [])
        skipped_files = list(created.get("skipped_files") or [])
        if created_files:
            print("新增文件列表：")
            for item in created_files:
                print(f"  + {item}")
        if skipped_files:
            print("已存在（未覆盖）文件列表：")
            for item in skipped_files:
                print(f"  - {item}")

        print("下一步建议：")
        print(f"1) cd \"{created['workspace']}\"")
        print("2) 编辑 .env，至少填写 LLM_API_KEY")
        print("3) pip install -r requirements.txt")
        print("4) python run.py")
        return

    if args.interactive:
        run_interactive()
        return

    pipeline = ProcessingPipeline()

    try:
        questions = load_questions(
            question=args.question,
            question_file=args.question_file,
            questions=args.questions,
            questions_file=args.questions_file,
        )
    except (FileNotFoundError, ValueError) as error:
        raise SystemExit(
            f"问题输入错误：{error}\n"
            "参数说明：--question-file=整文件单题，--questions-file=按行多题。"
        ) from error
    dedupe_question_display, shared_question = _resolve_single_question_display_mode(args, questions)

    folder_files: List[str] = []
    if args.folder:
        folder_files = pipeline.collect_folder_documents(args.folder)
        if not folder_files:
            print(f"提示：目录 {args.folder} 下未找到支持格式文档。")

    merged_files = _merge_file_inputs(args.files, folder_files)

    if args.aggregate:
        try:
            result = pipeline.run_aggregate_mode(
                file_paths=merged_files,
                questions=questions,
                output_path=args.output,
                question_mode=args.question_mode,
                web_search_enabled=args.web_search,
                strictness=args.strictness,
            )
        except SystemExit as error:
            raise SystemExit(f"运行失败（aggregate 模式）：{error}") from error
        print(f"已输出到: {result['output']}")
        aggregate_result = result["result"]
        print(f"参考文档数量: {len(aggregate_result.get('source_files', []))}")
        print(f"回答问题数量: {len(aggregate_result.get('results', []))}")
        api_error_count = _count_api_error_answers(aggregate_result.get("results", []))
        _print_api_error_hint(api_error_count)
        return

    if args.pdf_dir:
        try:
            result = pipeline.run_pdf_mode(
                pdf_dir=args.pdf_dir,
                questions=questions,
                output_path=args.output,
                question_mode=args.question_mode,
                web_search_enabled=args.web_search,
                strictness=args.strictness,
                dedupe_question_display=dedupe_question_display,
                shared_question=shared_question,
            )
        except SystemExit as error:
            raise SystemExit(f"运行失败（PDF 模式）：{error}") from error
        print(f"已输出到: {result['output']}")
        print(f"已处理 PDF 数量: {len(result['results'])}")
        api_error_count = sum(
            _count_api_error_answers(item.get("answers", []))
            for item in result.get("results", [])
            if isinstance(item, dict)
        )
        _print_api_error_hint(api_error_count)
        return

    if not merged_files:
        raise SystemExit(
            "请提供 --files 或 --folder（普通文档模式），或提供 --pdf-dir，或使用 --aggregate，或使用 --interactive。"
        )

    try:
        result = pipeline.run_documents(
            file_paths=merged_files,
            questions=questions,
            session_id=args.session_id,
            output_path=args.output,
            question_mode=args.question_mode,
            web_search_enabled=args.web_search,
            strictness=args.strictness,
            dedupe_question_display=dedupe_question_display,
            shared_question=shared_question,
        )
    except SystemExit as error:
        raise SystemExit(f"运行失败（文档模式）：{error}") from error
    success = sum(1 for item in result["results"] if "error" not in item)
    print(f"已输出到: {result['output']}")
    print(f"处理完成: {success}/{len(result['results'])}")
    api_error_count = sum(
        _count_api_error_answers(item.get("results", []))
        for item in result.get("results", [])
        if isinstance(item, dict)
    )
    _print_api_error_hint(api_error_count)
