# 自动生成的启动脚本（建议新手优先使用）。
# 直接运行：python run.py
# 默认等价：python run.py --pdf-dir E:\Desktop\pdf_data --questions-file questions.txt
# 传参运行：python run.py --pdf-dir 你的目录 --questions-file 你的问题文件

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_workspace = Path(__file__).resolve().parent
_main = Path('C:\\Users\\24734\\OneDrive - u201515962\\OneDrive - alumni.hust.edu.cn\\LLM-Doc-QA\\main.py')
_args = sys.argv[1:]
_default_pdf_dir = 'E:\\Desktop\\pdf_data'
_default_multi_file = 'questions.txt'
_default_single_file = 'question.txt'

if not _main.exists():
    print(f'错误：未找到主程序 main.py：{_main}')
    print('可能是项目目录已移动。请重新执行 --init-workspace，或手动更新 run.py 中 _main 路径。')
    raise SystemExit(1)

if not _args:
    _multi_path = _workspace / _default_multi_file
    _single_path = _workspace / _default_single_file
    if (not _multi_path.exists()) and _single_path.exists():
        print('提示：未找到 questions.txt，但检测到 question.txt。')
        print('将自动使用整文件单问题模式（--question-file question.txt）。')
        _args = ['--pdf-dir', _default_pdf_dir, '--question-file', _default_single_file]
    else:
        _args = ['--pdf-dir', _default_pdf_dir, '--questions-file', _default_multi_file]

if '--pdf-dir' in _args:
    _index = _args.index('--pdf-dir')
    if _index + 1 < len(_args):
        _pdf_dir = Path(_args[_index + 1]).expanduser()
        if not _pdf_dir.exists():
            print(f'提示：--pdf-dir 指定目录不存在：{_pdf_dir}')
            print('请先创建目录并放入 PDF，或改为你本地真实目录后重试。')
            raise SystemExit(1)
        if not _pdf_dir.is_dir():
            print(f'提示：--pdf-dir 不是目录：{_pdf_dir}')
            raise SystemExit(1)

_cmd = [sys.executable, str(_main), *_args]
print('即将执行命令：')
print(' '.join(_cmd))
raise SystemExit(subprocess.run(_cmd, cwd=str(_workspace), check=False).returncode)
