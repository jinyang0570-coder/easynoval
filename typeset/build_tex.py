#!/usr/bin/env python3
"""Build LaTeX content from chapter files."""

import re
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from api import BASE_DIR

CHAPTERS_DIR = BASE_DIR / "chapters"
TYPESET_DIR = BASE_DIR / "typeset"


def chapter_to_latex(ch_num, text):
    """Convert a markdown chapter to LaTeX."""
    lines = text.split('\n')
    title = ""
    content_lines = []

    for line in lines:
        if line.startswith('# '):
            title = line.lstrip('# ').strip()
            content_lines.append(f"\\chapter{{{title}}}")
        elif line.startswith('## '):
            content_lines.append(f"\\section{{{line.lstrip('## ').strip()}}}")
        elif line.startswith('### '):
            content_lines.append(f"\\subsection{{{line.lstrip('### ').strip()}}}")
        elif line.strip() == '---':
            content_lines.append("\\medskip\\hrule\\medskip")
        elif line.strip():
            # Escape LaTeX special chars
            escaped = line.replace('\\', '\\textbackslash ')
            escaped = escaped.replace('_', '\\_')
            escaped = escaped.replace('&', '\\&')
            escaped = escaped.replace('%', '\\%')
            escaped = escaped.replace('$', '\\$')
            escaped = escaped.replace('#', '\\#')
            escaped = escaped.replace('{', '\\{')
            escaped = escaped.replace('}', '\\}')
            escaped = escaped.replace('~', '\\textasciitilde ')
            escaped = escaped.replace('^', '\\textasciicircum ')
            # Italic and bold
            escaped = re.sub(r'\*\*(.+?)\*\*', r'\\textbf{\1}', escaped)
            escaped = re.sub(r'\*(.+?)\*', r'\\textit{\1}', escaped)
            # Em dash
            escaped = escaped.replace('—', '---')
            content_lines.append(escaped)
        else:
            content_lines.append('')

    return '\n'.join(content_lines)


def main():
    chapter_files = sorted(CHAPTERS_DIR.glob("ch_*.md"))
    if not chapter_files:
        print("No chapter files found.")
        return

    latex_parts = []
    for ch_file in chapter_files:
        ch_num = int(re.search(r'(\d+)', ch_file.stem).group(1))
        text = ch_file.read_text(encoding="utf-8")
        latex = chapter_to_latex(ch_num, text)
        latex_parts.append(latex)
        print(f"  Ch {ch_num}: converted ({len(text.split())} words)")

    content = '\n\n'.join(latex_parts)

    out_path = TYPESET_DIR / "chapters_content.tex"
    TYPESET_DIR.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
