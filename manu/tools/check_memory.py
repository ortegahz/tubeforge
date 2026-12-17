#!/usr/bin/env python3
'''memory / skill / 零数据 自检闸门（纯标准库）。

用法：python3 manu/tools/check_memory.py
退出码：0 全绿 / 1 有问题

检查项：
  1. 必需文件存在（memory 四层 + 专题档 + records + skill 源 + 部署脚本）
  2. memory.md 导航表引用了全部专题档
  3. 四层 memory 的版本日期一致
  4. manu/memory 下任何 .md 不得出现代码围栏（memory 不写操作步骤）
  5. manu/skills/<name>/SKILL.md frontmatter：name == 目录名，且有 description
  6. 源码里不得出现疑似真实密钥
  7. 零数据：git 已跟踪文件里不得有 outputs/ data/ media/ 与媒体扩展名
'''

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MEMORY = REPO_ROOT / 'manu' / 'memory'
SKILLS = REPO_ROOT / 'manu' / 'skills'
NL = chr(10)
FENCE = chr(96) * 3
VERSION_MARKER = '**版本**：'

REQUIRED_MEMORY = (
    'README.md',
    'memory.md',
    'memory_compact.md',
    '.slim_memory.md',
    'rules.md',
    'project_structure.md',
    'channel_and_monetization.md',
    'decisions.md',
    'platform_rules.md',
    'records/README.md',
)
REQUIRED_SKILL = ('REGISTRY.md', 'install_project_skills.sh')
TOPIC_FILES = (
    'project_structure.md',
    'channel_and_monetization.md',
    'decisions.md',
    'platform_rules.md',
    'records/README.md',
)
FOUR_LAYERS = ('memory.md', 'memory_compact.md', '.slim_memory.md', 'rules.md')

# 虚拟环境是 gitignored 的第三方依赖（不是「源码」），其库代码里的 PRIVATE KEY / sk- 标记属误报
SKIP_DIRS = {'.git', 'outputs', '__pycache__', '.codex', 'node_modules', '.ruff_cache',
             '.venv', '.venv-upload', 'venv'}
TEXT_SUFFIXES = ('.md', '.py', '.toml', '.sh', '.json', '.txt', '.cfg', '.yml', '.yaml', '.example')
MEDIA_SUFFIXES = (
    '.mp4', '.mov', '.webm', '.mkv', '.avi', '.mp3', '.wav', '.flac', '.m4a', '.aac', '.ogg',
    '.srt', '.vtt',
    '.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.bmp', '.tiff', '.ico',
)
ZERO_DATA_PREFIXES = ('outputs/', 'data/', 'media/', 'logs/', 'tmp/', 'cache/')
KEY_MARKERS = (('AIza', 20), ('ya29.', 10), ('sk-', 20))

problems: list[str] = []
checks = 0


def check(ok: bool, label: str, detail: str = '') -> bool:
    global checks
    checks += 1
    if not ok:
        problems.append(label + ((' -> ' + detail) if detail else ''))
    print(('  OK   ' if ok else '  FAIL ') + label + ((' -> ' + detail) if detail and not ok else ''))
    return ok


def read(path: Path) -> str:
    return path.read_text(encoding='utf-8', errors='ignore')


def version_date(text: str) -> str | None:
    idx = text.find(VERSION_MARKER)
    if idx < 0:
        return None
    tail = text[idx + len(VERSION_MARKER): idx + len(VERSION_MARKER) + 10]
    if len(tail) != 10 or tail[4] != '-' or tail[7] != '-':
        return None
    if not (tail[:4].isdigit() and tail[5:7].isdigit() and tail[8:10].isdigit()):
        return None
    return tail


def parse_frontmatter(text: str) -> tuple[str | None, bool] | None:
    if not text.startswith('---'):
        return None
    end = text.find(NL + '---', 3)
    if end < 0:
        return None
    name = None
    has_desc = False
    for line in text[3:end].splitlines():
        if line.startswith('name:'):
            name = line.split(':', 1)[1].strip()
        elif line.startswith('description:'):
            has_desc = True
    return name, has_desc


def looks_like_key(text: str) -> str | None:
    for marker, need in KEY_MARKERS:
        start = 0
        while True:
            idx = text.find(marker, start)
            if idx < 0:
                break
            tail = text[idx + len(marker): idx + len(marker) + need]
            if len(tail) == need and all(ch.isalnum() or ch in '-_' for ch in tail):
                return marker
            start = idx + 1
    if '-----BEGIN' in text and 'PRIVATE KEY' in text:
        return 'PRIVATE KEY'
    return None


def git_tracked() -> list[str] | None:
    try:
        proc = subprocess.run(
            ['git', '-C', str(REPO_ROOT), 'ls-files'],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception:
        return None
    if proc.returncode != 0:
        return None
    return [line for line in proc.stdout.splitlines() if line.strip()]


def main() -> int:
    print('== check_memory ==')
    print('工程根: ' + str(REPO_ROOT))
    print('')

    print('[1] 必需文件')
    for rel in REQUIRED_MEMORY:
        check((MEMORY / rel).is_file(), 'manu/memory/' + rel + ' 存在')
    for rel in REQUIRED_SKILL:
        check((SKILLS / rel).is_file(), 'manu/skills/' + rel + ' 存在')
    print('')

    print('[2] 导航表引用专题档')
    memory_md = MEMORY / 'memory.md'
    if memory_md.is_file():
        text = read(memory_md)
        for rel in TOPIC_FILES:
            check(rel in text, 'memory.md 引用 ' + rel)
    else:
        check(False, 'memory.md 可读')
    print('')

    print('[3] 四层版本日期一致')
    dates = {}
    for rel in FOUR_LAYERS:
        path = MEMORY / rel
        if not path.is_file():
            check(False, rel + ' 可读')
            continue
        date = version_date(read(path))
        dates[rel] = date
        check(date is not None, rel + ' 含版本日期', '找不到 ' + VERSION_MARKER + 'YYYY-MM-DD')
    found = {d for d in dates.values() if d}
    check(len(found) <= 1, '四层版本日期一致', '实际: ' + ', '.join(sorted(found)))
    print('')

    print('[4] memory 不得含代码围栏')
    fenced = []
    if MEMORY.is_dir():
        for path in sorted(MEMORY.rglob('*.md')):
            if FENCE in read(path):
                fenced.append(str(path.relative_to(REPO_ROOT)))
    check(not fenced, 'manu/memory 下无代码围栏', ', '.join(fenced))
    print('')

    print('[5] skill frontmatter')
    skill_dirs = sorted(p for p in SKILLS.iterdir() if p.is_dir()) if SKILLS.is_dir() else []
    check(bool(skill_dirs), 'manu/skills 下至少一个 skill 目录')
    for skill in skill_dirs:
        md = skill / 'SKILL.md'
        if not check(md.is_file(), skill.name + '/SKILL.md 存在'):
            continue
        parsed = parse_frontmatter(read(md))
        if not check(parsed is not None, skill.name + ' frontmatter 可解析'):
            continue
        name, has_desc = parsed
        check(name == skill.name, skill.name + ' frontmatter name 与目录名一致', 'name=' + str(name))
        check(has_desc, skill.name + ' frontmatter 含 description')
    print('')

    print('[6] 疑似密钥扫描')
    self_path = Path(__file__).resolve()
    hits = []
    for path in REPO_ROOT.rglob('*'):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.resolve() == self_path:
            continue
        if path.suffix not in TEXT_SUFFIXES:
            continue
        marker = looks_like_key(read(path))
        if marker:
            hits.append(str(path.relative_to(REPO_ROOT)) + ' (' + marker + ')')
    check(not hits, '源码无疑似真实密钥', ', '.join(hits))
    print('')

    print('[7] 零数据')
    gitignore = REPO_ROOT / '.gitignore'
    if gitignore.is_file():
        ignore_text = read(gitignore)
        for prefix in ZERO_DATA_PREFIXES:
            check(prefix in ignore_text, '.gitignore 排除 ' + prefix)
    else:
        check(False, '.gitignore 存在')
    tracked = git_tracked()
    if tracked is None:
        print('  SKIP git ls-files 不可用（非 git 仓库或无 git）')
    else:
        print('  info git 已跟踪文件数 = ' + str(len(tracked)))
        bad = [
            rel for rel in tracked
            if rel.startswith(ZERO_DATA_PREFIXES) or rel.lower().endswith(MEDIA_SUFFIXES)
        ]
        check(not bad, '已跟踪文件无产物 / 媒体', ', '.join(bad[:10]))
    print('')

    print('== 汇总 ==')
    print('检查项: ' + str(checks))
    if problems:
        print('问题数: ' + str(len(problems)))
        for item in problems:
            print('  - ' + item)
        return 1
    print('全部通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
