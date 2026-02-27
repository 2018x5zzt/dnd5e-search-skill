#!/usr/bin/env python3
"""
DND 5e 规则百科 Skill — 数据初始化脚本。

自动完成：
1. 克隆「5e不全书」仓库（如果本地不存在）
2. 将 Word 导出的 HTML 文件转换为 Markdown
3. 生成 resources/ 目录供 Skill 检索使用

仅使用 Python 标准库，无需额外依赖。

用法：
    python3 setup.py                          # 自动克隆并转换
    python3 setup.py --source /path/to/data   # 使用已有数据源
"""

import argparse
import os
import re
import subprocess
import sys
from html.parser import HTMLParser
from html import unescape
from pathlib import Path


# ── 配置 ──────────────────────────────────────────────────────────────

REPO_URL = "https://github.com/Josanshuo/DND5e_chm.git"
SKIP_DIRS = {'.files', 'template', 'template2', 'DNDBeyond', '.git'}
HEADING_MAP = {
    'h1': '# ', 'h2': '## ', 'h3': '### ',
    'h4': '#### ', 'h5': '##### ', 'h6': '###### ',
}
IGNORE_TAGS = {'style', 'script', 'xml', 'head'}


# ── HTML → Markdown 转换器 ────────────────────────────────────────────

class HTMLToMarkdownConverter(HTMLParser):
    """基于 html.parser 的 HTML 转 Markdown 转换器。"""

    def __init__(self):
        super().__init__()
        self.reset_state()

    def reset_state(self):
        self.output = []
        self.ignore_depth = 0
        self.in_body = False
        self.bold_stack = 0
        self.italic_stack = 0
        self.in_table = False
        self.table_rows = []
        self.current_row = []
        self.current_cell = []
        self.in_cell = False
        self.list_stack = []
        self.ol_counters = []
        self.in_li = False
        self.in_heading = False
        self.heading_prefix = ''
        self.heading_text = []

    def convert(self, html_content):
        self.reset_state()
        html_content = self._strip_mso_comments(html_content)
        self.feed(html_content)
        return self._post_process(''.join(self.output))

    def _strip_mso_comments(self, html):
        html = re.sub(
            r'<!--\[if[^\]]*\]>.*?<!\[endif\]-->',
            '', html, flags=re.DOTALL | re.IGNORECASE
        )
        html = re.sub(
            r'<!--\[if[^\]]*\]>.*?$',
            '', html, flags=re.DOTALL | re.IGNORECASE
        )
        html = re.sub(r'<!--.*?-->', '', html, flags=re.DOTALL)
        return html

    def _post_process(self, text):
        text = text.replace('\u00a0', ' ')
        text = re.sub(r'(\*{2,})\s*\1', '', text)
        text = re.sub(r'\*{4,}', '', text)
        text = re.sub(r'\*\*\s*\*\*', '', text)
        text = re.sub(r'(?<!\*)\*\s*\*(?!\*)', '', text)
        text = re.sub(r'(#{1,6} .+)\n([^\n#])', r'\1 \2', text)
        text = re.sub(r'[ \t]+\n', '\n', text)
        text = re.sub(r'\n[ \t]+\n', '\n\n', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def _append_text(self, text):
        self.output.append(text)

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == 'body':
            self.in_body = True
            return
        if not self.in_body:
            return
        if tag in IGNORE_TAGS:
            self.ignore_depth += 1
            return
        if self.ignore_depth > 0:
            return
        if tag in HEADING_MAP:
            self.in_heading = True
            self.heading_prefix = HEADING_MAP[tag]
            self.heading_text = []
            return
        if tag in ('b', 'strong'):
            self.bold_stack += 1
            if self.bold_stack == 1:
                self._append_text('**')
            return
        if tag in ('i', 'em'):
            self.italic_stack += 1
            if self.italic_stack == 1:
                self._append_text('*')
            return
        if tag == 'br':
            self._append_text('\n')
            return
        if tag == 'hr':
            self._append_text('\n\n---\n\n')
            return
        if tag == 'table':
            self.in_table = True
            self.table_rows = []
            return
        if tag == 'tr':
            self.current_row = []
            return
        if tag in ('td', 'th'):
            self.in_cell = True
            self.current_cell = []
            return
        if tag == 'ul':
            self.list_stack.append('ul')
            return
        if tag == 'ol':
            self.list_stack.append('ol')
            self.ol_counters.append(0)
            return
        if tag == 'li':
            self.in_li = True
            indent = '  ' * (len(self.list_stack) - 1)
            if self.list_stack and self.list_stack[-1] == 'ol':
                self.ol_counters[-1] += 1
                self._append_text(f'\n{indent}{self.ol_counters[-1]}. ')
            else:
                self._append_text(f'\n{indent}- ')
            return
        if tag in ('p', 'div'):
            self._append_text('\n\n')
            return

    def handle_endtag(self, tag):
        tag = tag.lower()
        if not self.in_body:
            return
        if tag == 'body':
            self.in_body = False
            return
        if tag in IGNORE_TAGS:
            self.ignore_depth = max(0, self.ignore_depth - 1)
            return
        if self.ignore_depth > 0:
            return
        if tag in HEADING_MAP:
            heading_content = re.sub(r'\s+', ' ', ''.join(self.heading_text).strip())
            if heading_content:
                self._append_text(f'\n\n{self.heading_prefix}{heading_content}\n\n')
            self.in_heading = False
            self.heading_text = []
            return
        if tag in ('b', 'strong'):
            if self.bold_stack == 1:
                self._append_text('**')
            self.bold_stack = max(0, self.bold_stack - 1)
            return
        if tag in ('i', 'em'):
            if self.italic_stack == 1:
                self._append_text('*')
            self.italic_stack = max(0, self.italic_stack - 1)
            return
        if tag in ('td', 'th'):
            self.in_cell = False
            cell_text = re.sub(r'\s+', ' ', ''.join(self.current_cell).strip())
            self.current_row.append(cell_text)
            return
        if tag == 'tr':
            if self.current_row:
                self.table_rows.append(self.current_row)
            return
        if tag == 'table':
            self.in_table = False
            self._flush_table()
            return
        if tag == 'ul':
            if self.list_stack and self.list_stack[-1] == 'ul':
                self.list_stack.pop()
            self._append_text('\n')
            return
        if tag == 'ol':
            if self.list_stack and self.list_stack[-1] == 'ol':
                self.list_stack.pop()
            if self.ol_counters:
                self.ol_counters.pop()
            self._append_text('\n')
            return
        if tag == 'li':
            self.in_li = False
            return
        if tag in ('p', 'div'):
            self._append_text('\n\n')
            return

    def handle_data(self, data):
        if not self.in_body or self.ignore_depth > 0:
            return
        if self.in_heading:
            self.heading_text.append(data)
            return
        if self.in_cell:
            self.current_cell.append(data)
            return
        self._append_text(data)

    def handle_entityref(self, name):
        if not self.in_body or self.ignore_depth > 0:
            return
        try:
            char = unescape(f'&{name};')
        except Exception:
            char = f'&{name};'
        if self.in_heading:
            self.heading_text.append(char)
        elif self.in_cell:
            self.current_cell.append(char)
        else:
            self._append_text(char)

    def handle_charref(self, name):
        if not self.in_body or self.ignore_depth > 0:
            return
        try:
            char = unescape(f'&#{name};')
        except Exception:
            char = f'&#{name};'
        if self.in_heading:
            self.heading_text.append(char)
        elif self.in_cell:
            self.current_cell.append(char)
        else:
            self._append_text(char)

    def _flush_table(self):
        if not self.table_rows:
            return
        max_cols = max(len(row) for row in self.table_rows)
        for row in self.table_rows:
            while len(row) < max_cols:
                row.append('')
        self._append_text('\n\n')
        header = self.table_rows[0]
        self._append_text('| ' + ' | '.join(header) + ' |\n')
        self._append_text('| ' + ' | '.join(['---'] * max_cols) + ' |\n')
        for row in self.table_rows[1:]:
            self._append_text('| ' + ' | '.join(row) + ' |\n')
        self._append_text('\n')


# ── 工具函数 ─────────────────────────────────────────────────────────────

def should_skip(path_parts):
    """判断路径是否应跳过（模板、附件等无用目录）。"""
    return bool(SKIP_DIRS & set(path_parts))


def convert_file(src: Path, dst: Path):
    """将单个 HTML 文件转换为 Markdown 并写入 dst。"""
    converter = HTMLToMarkdownConverter()
    try:
        html = src.read_text(encoding='utf-8', errors='replace')
    except Exception as e:
        print(f"  ⚠ 读取失败: {src} ({e})")
        return False

    md = converter.convert(html)
    if not md.strip():
        return False

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(md, encoding='utf-8')
    return True


# ── 克隆仓库 ─────────────────────────────────────────────────────────────

def clone_repo(target_dir: Path):
    """克隆「5e不全书」仓库到 target_dir。已存在则跳过。"""
    if target_dir.exists() and any(target_dir.iterdir()):
        print(f"✓ 数据源已存在: {target_dir}")
        return
    print(f"⏳ 正在克隆仓库到 {target_dir} ...")
    target_dir.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            ['git', 'clone', '--depth', '1', REPO_URL, str(target_dir)],
            check=True,
        )
        print("✓ 克隆完成")
    except FileNotFoundError:
        print("✗ 未找到 git，请先安装 git 后重试。", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"✗ 克隆失败: {e}", file=sys.stderr)
        sys.exit(1)


# ── 批量转换 ─────────────────────────────────────────────────────────────

def convert_all(source_dir: Path, output_dir: Path):
    """遍历 source_dir 下所有 .htm/.html 文件，转换为 Markdown 写入 output_dir。"""
    html_files = []
    for ext in ('*.htm', '*.html'):
        html_files.extend(source_dir.rglob(ext))

    if not html_files:
        print(f"⚠ 未在 {source_dir} 下找到任何 HTML 文件。")
        return

    total = len(html_files)
    converted = 0
    skipped = 0

    print(f"⏳ 开始转换 {total} 个 HTML 文件 ...")

    for i, src in enumerate(sorted(html_files), 1):
        rel = src.relative_to(source_dir)
        parts = rel.parts

        if should_skip(parts):
            skipped += 1
            continue

        dst = output_dir / rel.with_suffix('.md')
        if convert_file(src, dst):
            converted += 1

        if i % 500 == 0 or i == total:
            print(f"  进度: {i}/{total}")

    print(f"✓ 转换完成: {converted} 个文件, 跳过 {skipped} 个")


# ── 主入口 ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description='DND 5e 规则百科 Skill — 数据初始化',
    )
    parser.add_argument(
        '--source',
        type=str,
        default=None,
        help='已有的「5e不全书」数据目录路径（跳过克隆）',
    )
    args = parser.parse_args()

    skill_dir = Path(__file__).resolve().parent
    output_dir = skill_dir / 'resources'

    # 如果 resources/ 已存在且有内容，提示跳过
    if output_dir.exists() and any(output_dir.rglob('*.md')):
        count = sum(1 for _ in output_dir.rglob('*.md'))
        print(f"✓ resources/ 已包含 {count} 个 MD 文件，无需重新初始化。")
        print(f"  如需重新生成，请先删除 {output_dir}")
        return

    if args.source:
        source_dir = Path(args.source).resolve()
        if not source_dir.exists():
            print(f"✗ 指定的数据源不存在: {source_dir}", file=sys.stderr)
            sys.exit(1)
    else:
        # 默认克隆到 skill 目录同级的 .data-source/
        source_dir = skill_dir.parent / '.data-source' / 'DND5e_chm'
        clone_repo(source_dir)

    convert_all(source_dir, output_dir)
    print(f"\n🎉 初始化完成！数据已生成到: {output_dir}")


if __name__ == '__main__':
    main()
