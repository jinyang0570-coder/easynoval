#!/usr/bin/env python3
"""
make_reader.py — 将生成的小说转为多种阅读格式

用法：
  python make_reader.py                          # 处理所有小说
  python make_reader.py --novel "规则怪谈：地铁12号线"  # 处理指定小说
  python make_reader.py --format txt             # 只生成 txt
"""
import argparse
import re
import shutil
from pathlib import Path

import config

NOVELS_DIR = config.OUTPUT_DIR


# ── 工具函数 ────────────────────────────────────────────────────────

def strip_markdown(text: str) -> str:
    """去掉 Markdown 标记，保留纯文本。"""
    # 去掉 # 标题标记
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    # 去掉 **加粗**
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    # 去掉 *斜体*
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    # 去掉 `行内代码`
    text = re.sub(r'`(.+?)`', r'\1', text)
    # 去掉 --- 分隔线
    text = re.sub(r'\n---+\n', '\n\n', text)
    # 去掉 > 引用
    text = re.sub(r'^>\s+', '', text, flags=re.MULTILINE)
    # 合并多余空行
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def get_novel_title(novel_dir: Path) -> str:
    """从 seed.txt 或目录名获取小说标题。"""
    seed_file = novel_dir / "seed.txt"
    if seed_file.exists():
        first = seed_file.read_text(encoding="utf-8").split("\n")[0].strip()
        for prefix in ["书名：", "书名:", "title:", "Title:"]:
            if first.lower().startswith(prefix.lower()):
                return first[len(prefix):].strip()
    return novel_dir.name


# ── 格式转换 ────────────────────────────────────────────────────────

def generate_txt(novel_dir: Path):
    """生成 .txt 纯文本章节（适合手机APP阅读）。"""
    chapters_dir = novel_dir / "chapters"
    txt_dir = config.TXT_DIR / novel_dir.name
    txt_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(chapters_dir.glob("ch_*.md"))
    for f in files:
        text = f.read_text(encoding="utf-8")
        plain = strip_markdown(text)
        out = txt_dir / f.name.replace(".md", ".txt")
        out.write_text(plain, encoding="utf-8")

    # 生成完整合集 .txt
    novel_title = get_novel_title(novel_dir)
    parts = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        parts.append(strip_markdown(text))
    full = f"{novel_title}\n{'=' * len(novel_title)}\n\n" + "\n\n\n".join(parts)
    (txt_dir / "全集.txt").write_text(full, encoding="utf-8")

    print(f"  ✓ txt: {len(files)} 章 → {txt_dir}")


def generate_html(novel_dir: Path):
    """生成小说阅读网页（适合电脑浏览器）。"""
    chapters_dir = novel_dir / "chapters"
    files = sorted(chapters_dir.glob("ch_*.md"))

    if not files:
        return

    novel_title = get_novel_title(novel_dir)

    # 读取所有章节内容
    chapters = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        # 提取章节标题
        title_match = re.search(r'^#\s+(.+)$', text, re.MULTILINE)
        ch_title = title_match.group(1) if title_match else f.stem
        # 去掉 markdown 标记
        content = strip_markdown(text)
        chapters.append((ch_title, content))

    # 生成 HTML
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{novel_title} - 在线阅读</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: "Microsoft YaHei", "SimSun", serif; background: #f5f0eb; color: #333; }}
  .container {{ max-width: 900px; margin: 0 auto; display: flex; min-height: 100vh; }}
  /* 侧边目录 */
  .sidebar {{ width: 240px; background: #fff; border-right: 1px solid #e0d5c8; padding: 20px 0; position: fixed; top: 0; left: 0; height: 100vh; overflow-y: auto; }}
  .sidebar h2 {{ font-size: 16px; padding: 0 16px 12px; border-bottom: 2px solid #d4a574; margin-bottom: 8px; color: #8b5e3c; }}
  .sidebar a {{ display: block; padding: 6px 16px; color: #555; text-decoration: none; font-size: 14px; transition: 0.2s; }}
  .sidebar a:hover {{ background: #f5f0eb; color: #d4a574; }}
  .sidebar a.active {{ background: #d4a574; color: #fff; }}
  /* 主内容 */
  .content {{ margin-left: 260px; padding: 40px 50px; flex: 1; }}
  .chapter {{ display: none; }}
  .chapter.active {{ display: block; }}
  .chapter h1 {{ font-size: 24px; text-align: center; color: #8b5e3c; margin-bottom: 30px; padding-bottom: 15px; border-bottom: 1px solid #e0d5c8; }}
  .chapter p {{ text-indent: 2em; line-height: 2; font-size: 17px; margin-bottom: 0; }}
  /* 翻页按钮 */
  .nav-buttons {{ margin-top: 40px; display: flex; justify-content: space-between; }}
  .nav-buttons button {{ padding: 8px 24px; background: #d4a574; color: #fff; border: none; border-radius: 4px; cursor: pointer; font-size: 15px; }}
  .nav-buttons button:hover {{ background: #c49464; }}
  .nav-buttons button:disabled {{ background: #ccc; cursor: not-allowed; }}
  /* 阅读设置 */
  .settings {{ position: fixed; bottom: 20px; right: 20px; background: #fff; border: 1px solid #e0d5c8; border-radius: 8px; padding: 10px 14px; font-size: 13px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
  .settings select {{ margin-left: 6px; padding: 2px 6px; }}
</style>
</head>
<body>
<div class="container">
  <nav class="sidebar" id="sidebar">
    <h2>{novel_title}</h2>
"""
    for i, (title, _) in enumerate(chapters):
        html += f'    <a href="#" onclick="showChapter({i})" id="link-{i}">{title}</a>\n'

    html += """  </nav>
  <div class="content" id="content">
"""
    for i, (title, content) in enumerate(chapters):
        active = " active" if i == 0 else ""
        paras = "".join(f"<p>{p}</p>\n" for p in content.split("\n\n") if p.strip())
        html += f'    <div class="chapter{active}" id="chapter-{i}">\n'
        html += f'      <h1>{title}</h1>\n'
        html += f'      {paras}'
        html += f'    </div>\n'

    html += f"""
    <div class="nav-buttons">
      <button onclick="prevChapter()" id="prevBtn">← 上一章</button>
      <button onclick="nextChapter()" id="nextBtn">下一章 →</button>
    </div>
  </div>
</div>
<div class="settings">
  字号 <select onchange="changeFontSize(this.value)">
    <option value="15">小</option>
    <option value="17" selected>中</option>
    <option value="20">大</option>
    <option value="24">超大</option>
  </select>
</div>
<script>
let current = 0;
const total = {len(chapters)};
function showChapter(i) {{
  document.querySelectorAll('.chapter').forEach(c => c.classList.remove('active'));
  document.querySelectorAll('.sidebar a').forEach(a => a.classList.remove('active'));
  document.getElementById('chapter-' + i).classList.add('active');
  document.getElementById('link-' + i).classList.add('active');
  document.getElementById('prevBtn').disabled = (i === 0);
  document.getElementById('nextBtn').disabled = (i === total - 1);
  current = i;
  window.scrollTo({{top: 0, behavior: 'smooth'}});
}}
function nextChapter() {{ if (current < total - 1) showChapter(current + 1); }}
function prevChapter() {{ if (current > 0) showChapter(current - 1); }}
function changeFontSize(size) {{
  document.querySelectorAll('.chapter p').forEach(p => p.style.fontSize = size + 'px');
}}
document.addEventListener('keydown', function(e) {{
  if (e.key === 'ArrowRight') nextChapter();
  if (e.key === 'ArrowLeft') prevChapter();
}});
</script>
</body>
</html>"""

    out_file = novel_dir / "index.html"
    out_file.write_text(html, encoding="utf-8")
    print(f"  ✓ html: index.html → {novel_dir}")


# ── 有声书 ──────────────────────────────────────────────────────

def generate_audiobook(novel_dir: Path, voice: str = "zh-CN-XiaoxiaoNeural"):
    """用 edge-tts 将小说 txt 章节转为 MP3 有声书。"""
    import asyncio
    import edge_tts

    txt_dir = config.TXT_DIR / novel_dir.name
    if not txt_dir.exists():
        print(f"  ⚠ 未找到 txt 目录 ({txt_dir})，跳过有声书")
        return

    files = sorted(txt_dir.glob("ch_*.txt"))
    if not files:
        print(f"  ⚠ 没有 txt 章节文件，跳过有声书")
        return

    audiobook_dir = config.AUDIOBOOK_DIR / novel_dir.name
    audiobook_dir.mkdir(parents=True, exist_ok=True)

    async def _run():
        for f in files:
            text = f.read_text(encoding="utf-8").strip()
            if not text:
                continue
            out = audiobook_dir / f.name.replace(".txt", ".mp3")
            if out.exists():
                continue  # 已生成则跳过
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(str(out))
            size_kb = out.stat().st_size / 1024
            print(f"    ✓ {f.name} → {out.name} ({size_kb:.0f} KB)")

    existing = list(audiobook_dir.glob("ch_*.mp3"))
    if len(existing) == len(files):
        print(f"  ✓ 有声书已是最新 ({len(existing)} 章)")
        return

    print(f"  🎧 生成有声书 (语音: {voice})...")
    asyncio.run(_run())
    print(f"  ✓ 有声书: {len(files)} 章 → {audiobook_dir}")


# ── 主逻辑 ────────────────────────────────────────────────────────

def process_novel(novel_dir: Path):
    """对一部小说生成所有配置的格式。"""
    name = novel_dir.name
    chapters_dir = novel_dir / "chapters"
    if not chapters_dir.exists() or not list(chapters_dir.glob("ch_*.md")):
        return

    print(f"\n📖 {name}")
    for fmt in config.OUTPUT_FORMATS:
        if fmt == "txt":
            generate_txt(novel_dir)
        elif fmt == "html":
            generate_html(novel_dir)
        elif fmt == "audiobook":
            generate_audiobook(novel_dir)
        # "md" 格式不需要转换，原本就是 .md


def main():
    parser = argparse.ArgumentParser(description="生成阅读格式")
    parser.add_argument("--novel", type=str, default=None,
                        help="指定小说名（不指定则处理全部）")
    args = parser.parse_args()

    if not NOVELS_DIR.exists():
        print(f"输出目录不存在: {NOVELS_DIR}")
        return

    if args.novel:
        novel_dir = NOVELS_DIR / args.novel
        if novel_dir.exists():
            process_novel(novel_dir)
        else:
            print(f"未找到小说: {args.novel}")
    else:
        for novel_dir in sorted(NOVELS_DIR.iterdir()):
            if novel_dir.is_dir():
                process_novel(novel_dir)

    print("\n✅ 全部完成")


if __name__ == "__main__":
    main()
