#!/usr/bin/env python3
"""
将 DND5e_chm 仓库中的 Word 导出 HTML 文件转换为 Markdown 格式。
仅使用 Python 标准库（html.parser）。
"""

import os
import re
import sys
from html.parser import HTMLParser
from html import unescape
from pathlib import Path


# 需要跳过的目录
SKIP_DIRS = {'.files', 'template', 'template2', 'DNDBeyond', '.git'}

# 块级标签（需要换行处理）
BLOCK_TAGS = {'p', 'div', 'br', 'li', 'ul', 'ol', 'blockquote', 'hr'}

# 标题标签映射
HEADING_MAP = {
    'h1': '# ', 'h2': '## ', 'h3': '### ',
    'h4': '#### ', 'h5': '##### ', 'h6': '###### ',
}

# 需要完全忽略内容的标签
IGNORE_TAGS = {'style', 'script', 'xml', 'head'}


class HTMLToMarkdownConverter(HTMLParser):
    """基于 html.parser 的 HTML 转 Markdown 转换器。"""

    def __init__(self):
        super().__init__()
        self.reset_state()

    def reset_state(self):
        """重置转换器状态。"""
        self.output = []          # 最终输出片段
        self.ignore_depth = 0     # 忽略标签嵌套深度
        self.in_body = False      # 是否在 body 内
        self.bold_stack = 0       # 加粗嵌套计数
        self.italic_stack = 0     # 斜体嵌套计数
        # 表格状态
        self.in_table = False
        self.table_rows = []      # [[cell1, cell2, ...], ...]
        self.current_row = []
        self.current_cell = []
        self.in_cell = False
        # 列表状态
        self.list_stack = []      # 'ul' 或 'ol'
        self.ol_counters = []
        self.in_li = False
        # 标题状态
        self.in_heading = False
        self.heading_prefix = ''
        self.heading_text = []

    def convert(self, html_content):
        """将 HTML 字符串转换为 Markdown。"""
        self.reset_state()
        # 移除 MSO 条件注释
        html_content = self._strip_mso_comments(html_content)
        self.feed(html_content)
        return self._post_process(''.join(self.output))

    def _strip_mso_comments(self, html):
        """移除 <!--[if ...]>...<![endif]--> 条件注释块。"""
        html = re.sub(
            r'<!--\[if[^\]]*\]>.*?<!\[endif\]-->',
            '', html, flags=re.DOTALL | re.IGNORECASE
        )
        html = re.sub(
            r'<!--\[if[^\]]*\]>.*?$',
            '', html, flags=re.DOTALL | re.IGNORECASE
        )
        # 移除普通 HTML 注释
        html = re.sub(r'<!--.*?-->', '', html, flags=re.DOTALL)
        return html

    def _post_process(self, text):
        """后处理：清理多余空行和空白。"""
        # 将 &nbsp; 替换为空格
        text = text.replace('\u00a0', ' ')
        # 清理空的加粗/斜体标记（如 ****** → 空）
        # 先处理加粗斜体组合
        text = re.sub(r'(\*{2,})\s*\1', '', text)
        # 清理连续的星号（超过3个的连续星号块）
        text = re.sub(r'\*{4,}', '', text)
        # 清理空的加粗标记 ** **
        text = re.sub(r'\*\*\s*\*\*', '', text)
        # 清理空的斜体标记 * *
        text = re.sub(r'(?<!\*)\*\s*\*(?!\*)', '', text)
        # 标题行内换行合并为空格
        text = re.sub(r'(#{1,6} .+)\n([^\n#])', r'\1 \2', text)
        # 去除行尾空白（必须在合并空行之前，将纯空格行变为空行）
        text = re.sub(r'[ \t]+\n', '\n', text)
        # 清理纯空白行（只含空格/制表符的行）
        text = re.sub(r'\n[ \t]+\n', '\n\n', text)
        # 合并连续空行为最多两个换行
        text = re.sub(r'\n{3,}', '\n\n', text)
        # 去除开头和结尾空白
        text = text.strip()
        return text

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        attrs_dict = dict(attrs)

        # 进入 body
        if tag == 'body':
            self.in_body = True
            return

        if not self.in_body:
            return

        # 忽略标签
        if tag in IGNORE_TAGS:
            self.ignore_depth += 1
            return

        if self.ignore_depth > 0:
            return

        # 标题
        if tag in HEADING_MAP:
            self.in_heading = True
            self.heading_prefix = HEADING_MAP[tag]
            self.heading_text = []
            return

        # 加粗
        if tag in ('b', 'strong'):
            self.bold_stack += 1
            if self.bold_stack == 1:
                self._append_text('**')
            return

        # 斜体
        if tag in ('i', 'em'):
            self.italic_stack += 1
            if self.italic_stack == 1:
                self._append_text('*')
            return

        # 换行
        if tag == 'br':
            self._append_text('\n')
            return

        # 水平线
        if tag == 'hr':
            self._append_text('\n\n---\n\n')
            return

        # 表格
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

        # 列表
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

        # 段落和 div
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

        # 忽略标签结束
        if tag in IGNORE_TAGS:
            self.ignore_depth = max(0, self.ignore_depth - 1)
            return

        if self.ignore_depth > 0:
            return

        # 标题结束
        if tag in HEADING_MAP:
            heading_content = ''.join(self.heading_text).strip()
            # 合并标题内的换行为空格
            heading_content = re.sub(r'\s+', ' ', heading_content)
            if heading_content:
                self._append_text(f'\n\n{self.heading_prefix}{heading_content}\n\n')
            self.in_heading = False
            self.heading_text = []
            return

        # 加粗结束
        if tag in ('b', 'strong'):
            if self.bold_stack == 1:
                self._append_text('**')
            self.bold_stack = max(0, self.bold_stack - 1)
            return

        # 斜体结束
        if tag in ('i', 'em'):
            if self.italic_stack == 1:
                self._append_text('*')
            self.italic_stack = max(0, self.italic_stack - 1)
            return

        # 表格结束
        if tag in ('td', 'th'):
            self.in_cell = False
            cell_text = ''.join(self.current_cell).strip()
            # 清理单元格内的换行
            cell_text = re.sub(r'\s+', ' ', cell_text)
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

        # 列表结束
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

        # 段落和 div 结束
        if tag in ('p', 'div'):
            self._append_text('\n\n')
            return

    def handle_data(self, data):
        if not self.in_body or self.ignore_depth > 0:
            return

        # 标题内文本
        if self.in_heading:
            self.heading_text.append(data)
            return

        # 表格单元格内文本
        if self.in_cell:
            self.current_cell.append(data)
            return

        self._append_text(data)

    def handle_entityref(self, name):
        """处理 HTML 实体引用如 &nbsp;"""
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
        """处理数字字符引用如 &#45;"""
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

    def _append_text(self, text):
        """追加文本到输出。"""
        self.output.append(text)

    def _flush_table(self):
        """将收集的表格行转换为 Markdown 表格。"""
        if not self.table_rows:
            return

        # 统一列数
        max_cols = max(len(row) for row in self.table_rows)
        for row in self.table_rows:
            while len(row) < max_cols:
                row.append('')

        self._append_text('\n\n')

        # 第一行作为表头
        header = self.table_rows[0]
        self._append_text('| ' + ' | '.join(header) + ' |\n')
        self._append_text('| ' + ' | '.join(['---'] * max_cols) + ' |\n')

        # 其余行
        for row in self.table_rows[1:]:
            self._append_text('| ' + ' | '.join(row) + ' |\n')

        self._append_text('\n')


def should_skip_path(path_parts):
    """检查路径中是否包含需要跳过的目录。"""
    for part in path_parts:
        if part in SKIP_DIRS:
            return True
        if part.endswith('.files'):
            return True
    return False


def convert_file(input_path, output_path):
    """转换单个 HTML 文件为 Markdown。"""
    # 尝试多种编码读取
    content = None
    for encoding in ('utf-8', 'gbk', 'gb2312', 'latin-1'):
        try:
            with open(input_path, 'r', encoding=encoding) as f:
                content = f.read()
            break
        except (UnicodeDecodeError, UnicodeError):
            continue

    if content is None:
        print(f"  [跳过] 无法读取: {input_path}")
        return False

    converter = HTMLToMarkdownConverter()
    markdown = converter.convert(content)

    # 跳过空内容
    if not markdown.strip():
        print(f"  [跳过] 空内容: {input_path}")
        return False

    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(markdown + '\n')

    return True


def main():
    # 路径配置
    base_dir = Path(__file__).resolve().parent.parent
    source_dir = base_dir / 'data-source' / 'DND5e_chm'
    output_dir = base_dir / 'dnd5e-search' / 'resources'

    if not source_dir.exists():
        print(f"错误: 源目录不存在: {source_dir}")
        sys.exit(1)

    print(f"源目录: {source_dir}")
    print(f"输出目录: {output_dir}")
    print()

    # 收集所有 HTML 文件
    html_files = []
    for ext in ('*.htm', '*.html'):
        html_files.extend(source_dir.rglob(ext))

    # 过滤和转换
    total = 0
    converted = 0
    skipped = 0

    for html_path in sorted(html_files):
        rel_path = html_path.relative_to(source_dir)
        path_parts = rel_path.parts

        # 检查是否需要跳过
        if should_skip_path(path_parts):
            skipped += 1
            continue

        total += 1

        # 构建输出路径（扩展名改为 .md）
        md_rel_path = rel_path.with_suffix('.md')
        md_path = output_dir / md_rel_path

        if convert_file(str(html_path), str(md_path)):
            converted += 1
            if converted % 50 == 0:
                print(f"  已转换 {converted} 个文件...")

    print()
    print(f"转换完成!")
    print(f"  总计 HTML 文件: {total + skipped}")
    print(f"  跳过（排除目录）: {skipped}")
    print(f"  成功转换: {converted}")
    print(f"  跳过（空内容/读取失败）: {total - converted}")


if __name__ == '__main__':
    main()
