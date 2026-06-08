#!/usr/bin/env python3
"""
gen_plot_flow.py — 生成小说剧情发展趋势流程图。

读取 outline.md 和各章节内容，生成 Mermaid 格式的趋势流程图，
展示：主角成长线、剧情推进、矛盾升级、伏笔回收等关键信息。

用法:
  uv run python gen_plot_flow.py              # 生成流程图（Markdown + HTML）
  uv run python gen_plot_flow.py --html       # 仅生成 HTML
  uv run python gen_plot_flow.py --md         # 仅生成 Markdown
"""

import argparse
import re
import sys
from pathlib import Path

from api import BASE_DIR
import config

CHAPTERS_DIR = BASE_DIR / "chapters"


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def parse_acts(outline: str) -> list[dict]:
    """从 outline.md 解析幕结构。"""
    acts = []
    lines = outline.split("\n")
    current_act = None
    for line in lines:
        line = line.strip()
        m = re.match(r"^##+\s*(第[一二三四]幕.*?)$", line)
        if m:
            current_act = {"title": m.group(1), "chapters": []}
            acts.append(current_act)
        elif current_act and re.match(r"^###\s+第+\d+章", line):
            current_act["chapters"].append(line)
    return acts


def parse_chapter_outlines(outline: str) -> list[dict]:
    """解析每章大纲的关键信息。"""
    chapters = []
    # 匹配 "### 第N章" 块
    pattern = r"###\s*第(\d+)章[：:]\s*(.*?)(?=\n###\s*第\d+章|\n##\s*伏笔总账|\Z)"
    for m in re.finditer(pattern, outline, re.DOTALL):
        ch_num = int(m.group(1))
        title = m.group(2).strip()
        block = m.group(0)

        # 提取节拍信息
        beats = []
        for beat_m in re.finditer(r"[-*]\s*\d+[.、]\s*(.+?)(?=[-*]\s*\d+[.、]|\Z)", block, re.DOTALL):
            beats.append(beat_m.group(1).strip()[:80])

        # 提取伏笔
        foreshadow = []
        for f_m in re.finditer(r"伏笔[：:]\s*(.+?)$", block, re.MULTILINE):
            foreshadow.append(f_m.group(1).strip())

        # 提取角色进展
        char_progress = ""
        cp_m = re.search(r"角色进展[：:]\s*(.+?)$", block, re.MULTILINE)
        if cp_m:
            char_progress = cp_m.group(1).strip()

        # 提取情感弧线
        emotion = ""
        em_m = re.search(r"情感弧线[：:]\s*(.+?)$", block, re.MULTILINE)
        if em_m:
            emotion = em_m.group(1).strip()

        chapters.append({
            "num": ch_num,
            "title": title,
            "beats": beats[:5],  # 最多5个节拍
            "foreshadow": foreshadow,
            "char_progress": char_progress,
            "emotion": emotion,
        })
    return chapters


def get_novel_title() -> str:
    """获取小说标题。"""
    outline = BASE_DIR / "outline.md"
    if outline.exists():
        first = outline.read_text(encoding="utf-8").split("\n")[0]
        return first.lstrip("# ").strip()
    seed = BASE_DIR / "seed.txt"
    if seed.exists():
        return seed.read_text(encoding="utf-8").split("\n")[0].strip()[:40]
    return "未命名小说"


def get_scale_label() -> str:
    """获取规模标签。"""
    if config.NOVEL_SCALE:
        return config.NOVEL_SCALE
    total = config.CUSTOM_TOTAL_WORDS
    if total:
        return f"{total // 10000}万字级(自定义)"
    return "自定义"


def generate_mermaid(chapters: list[dict], acts: list[dict]) -> str:
    """生成 Mermaid 流程图。"""
    if not chapters:
        return "<!-- 暂无章节数据，无法生成流程图 -->"

    lines = ["```mermaid"]
    lines.append("graph TD")
    lines.append("  %% 小说剧情发展趋势图")
    lines.append(f"  title[\"<b>{get_novel_title()}</b><br/>规模: {get_scale_label()} | {len(chapters)}章\"]")
    lines.append("  style title fill:#1a1a2e,color:#fff,font-size:16px")

    # ── 幕节点 ──
    act_nodes = []
    if acts:
        for i, act in enumerate(acts):
            nid = f"Act{i+1}"
            label = act["title"][:20]
            lines.append(f"  {nid}[\"{label}\"]")
            lines.append(f"  style {nid} fill:#16213e,color:#e94560,font-weight:bold")
            act_nodes.append((nid, act))
    else:
        # 无幕信息时按四幕划分章节
        total = len(chapters)
        act_ranges = [
            (0, int(total * 0.23), "第一幕(开篇)"),
            (int(total * 0.23), int(total * 0.50), "第二幕上(发展)"),
            (int(total * 0.50), int(total * 0.77), "第二幕下(深化)"),
            (int(total * 0.77), total, "第三幕(高潮)"),
        ]
        for i, (start, end, label) in enumerate(act_ranges):
            nid = f"Act{i+1}"
            ch_range = f"第{start+1}-{min(end, total)}章"
            lines.append(f"  {nid}[\"{label}<br/>{ch_range}\"]")
            lines.append(f"  style {nid} fill:#16213e,color:#e94560,font-weight:bold")
            act_nodes.append((nid, {"title": label, "chapters": chapters[start:end]}))

    # 幕之间连线
    for i in range(len(act_nodes) - 1):
        lines.append(f"  {act_nodes[i][0]} -->|剧情推进| {act_nodes[i+1][0]}")

    # ── 关键剧情节点 ──
    node_id = 0
    prev_plot_node = None

    # 选择每幕中的关键章节
    for act_idx, (act_nid, act_data) in enumerate(act_nodes):
        act_chapters = act_data.get("chapters", [])
        if not act_chapters:
            continue

        # 每幕选首、中、尾三章作为关键节点
        key_indices = set()
        if len(act_chapters) > 0:
            key_indices.add(0)
        if len(act_chapters) > 2:
            key_indices.add(len(act_chapters) // 2)
        if len(act_chapters) > 1:
            key_indices.add(len(act_chapters) - 1)

        for idx in sorted(key_indices):
            ch = act_chapters[idx]
            if isinstance(ch, dict):
                ch_num = ch["num"]
                ch_title = ch["title"] or f"第{ch_num}章"
                beats = ch.get("beats", [])
                emotion = ch.get("emotion", "")
            else:
                ch_num = 0
                ch_title = str(ch)[:30]
                beats = []
                emotion = ""

            node_id += 1
            nid = f"N{node_id}"
            beat_str = "<br/>".join(beats[:2]) if beats else ""
            emotion_str = f"<br/><i>{emotion}</i>" if emotion else ""
            label = f"<b>第{ch_num}章</b><br/>{ch_title}{'<br/>---<br/>' + beat_str if beat_str else ''}{emotion_str}"
            lines.append(f"  {nid}[{label}]")
            lines.append(f"  style {nid} fill:#0f3460,color:#fff")

            # 主线连线
            if prev_plot_node:
                lines.append(f"  {prev_plot_node} -->|发展| {nid}")
            else:
                lines.append(f"  {act_nid} -->|展开| {nid}")
            prev_plot_node = nid

    # ── 矛盾/冲突节点 ──
    conflict_labels = []
    for ch in chapters:
        beats = ch.get("beats", [])
        for beat in beats:
            # 识别包含冲突/矛盾关键词的节拍
            if any(kw in beat for kw in ["冲突", "对决", "危机", "背叛", "转折",
                                           "爆发", "决战", "陷阱", "阴谋", "真相",
                                           "对峙", "追杀", "逃亡", "觉醒"]):
                if beat not in conflict_labels:
                    conflict_labels.append(beat)
                    break  # 每章最多一个冲突点

    if conflict_labels:
        conflict_node = "ConflictHub"
        lines.append(f"  {conflict_node}(\"<b>⚔️ 矛盾升级线</b>\")")
        lines.append(f"  style {conflict_node} fill:#e94560,color:#fff,font-weight:bold")

        conflict_id = 0
        for i, ch in enumerate(chapters):
            beats = ch.get("beats", [])
            for beat in beats:
                if any(kw in beat for kw in ["冲突", "对决", "危机", "背叛", "转折",
                                               "爆发", "决战", "陷阱", "阴谋", "真相",
                                               "对峙", "追杀", "逃亡", "觉醒"]):
                    conflict_id += 1
                    cnid = f"C{conflict_id}"
                    lines.append(f"  {cnid}(\"第{ch['num']}章:<br/>{beat[:40]}\")")
                    lines.append(f"  style {cnid} fill:#533483,color:#fff")
                    lines.append(f"  {conflict_node} --> {cnid}")
                    break

    # ── 伏笔回收线 ──
    foreshadow_count = sum(1 for ch in chapters if ch.get("foreshadow"))
    if foreshadow_count > 0:
        fnode = "ForeshadowHub"
        lines.append(f"  {fnode}[\"🔍 伏笔回收追踪\"]")
        lines.append(f"  style {fnode} fill:#0a6e52,color:#fff")

        for ch in chapters:
            if ch.get("foreshadow"):
                fid = f"F{ch['num']}"
                f_text = ch["foreshadow"][0][:40]
                lines.append(f"  {fid}(\"第{ch['num']}章: {f_text}\")")
                lines.append(f"  style {fid} fill:#1b6a4a,color:#fff")
                lines.append(f"  {fnode} --> {fid}")

    lines.append("```")
    return "\n".join(lines)


def generate_html(mermaid_code: str) -> str:
    """生成可独立打开的 HTML 文件。"""
    title = get_novel_title()
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} — 剧情趋势图</title>
<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
<style>
  body {{ background: #0f0f1a; color: #e0e0e0; font-family: system-ui, sans-serif;
          margin: 0; padding: 20px; display: flex; flex-direction: column; align-items: center; }}
  h1 {{ color: #e94560; font-size: 1.5rem; margin-bottom: 5px; }}
  .subtitle {{ color: #888; font-size: 0.9rem; margin-bottom: 20px; }}
  .mermaid {{ background: #1a1a2e; padding: 30px; border-radius: 12px;
              max-width: 1200px; width: 100%; overflow-x: auto; }}
  svg {{ max-width: 100%; height: auto; }}
  .legend {{ margin-top: 20px; display: flex; gap: 20px; flex-wrap: wrap; justify-content: center; }}
  .legend-item {{ display: flex; align-items: center; gap: 6px; font-size: 0.85rem; }}
  .legend-dot {{ width: 14px; height: 14px; border-radius: 4px; display: inline-block; }}
</style>
</head>
<body>
<h1>📖 {title}</h1>
<div class="subtitle">规模: {get_scale_label()} | 剧情发展趋势图</div>
<div class="mermaid">
{mermaid_code.replace('```mermaid', '').replace('```', '')}
</div>
<div class="legend">
  <div class="legend-item"><span class="legend-dot" style="background:#16213e"></span> 幕结构</div>
  <div class="legend-item"><span class="legend-dot" style="background:#0f3460"></span> 章节节点</div>
  <div class="legend-item"><span class="legend-dot" style="background:#e94560"></span> 矛盾冲突</div>
  <div class="legend-item"><span class="legend-dot" style="background:#0a6e52"></span> 伏笔回收</div>
</div>
<script>mermaid.initialize({{startOnLoad:true, theme:'dark', flowchart:{{useMaxWidth:true,htmlLabels:true}}}});</script>
</body>
</html>"""


def main():
    parser = argparse.ArgumentParser(description="生成小说剧情发展趋势流程图")
    parser.add_argument("--html", action="store_true", help="仅生成 HTML")
    parser.add_argument("--md", action="store_true", help="仅生成 Markdown")
    args = parser.parse_args()

    outline = load_text(BASE_DIR / "outline.md")
    if not outline:
        print("❌ outline.md 不存在，请先完成 foundation 阶段。")
        sys.exit(1)

    acts = parse_acts(outline)
    chapters = parse_chapter_outlines(outline)

    if not chapters:
        print("⚠️ 未从大纲中解析到章节信息，尝试从章节文件获取...")
        ch_files = sorted(CHAPTERS_DIR.glob("ch_*.md"))
        for f in ch_files:
            m = re.search(r"ch_(\d+)", f.stem)
            if m:
                chapters.append({"num": int(m.group(1)), "title": "", "beats": [],
                                 "foreshadow": [], "char_progress": "", "emotion": ""})

    if not chapters:
        print("❌ 没有章节数据，无法生成流程图。")
        sys.exit(1)

    mermaid_code = generate_mermaid(chapters, acts)
    title = get_novel_title()

    # 输出 Markdown
    if not args.html:
        md_path = BASE_DIR / "plot_flow.md"
        md_content = f"# {title} — 剧情发展趋势图\n\n"
        md_content += f"**规模**: {get_scale_label()} | **章节**: {len(chapters)} 章\n\n"
        md_content += "---\n\n"
        md_content += mermaid_code
        md_content += "\n\n---\n"
        md_content += "> 💡 此流程图使用 Mermaid 语法生成，可在支持 Mermaid 的 Markdown 预览器中直接查看。\n"
        md_content += "> 也可用 `uv run python gen_plot_flow.py --html` 生成可交互 HTML 版本。\n"
        md_path.write_text(md_content, encoding="utf-8")
        print(f"✅ Markdown 流程图已保存: {md_path}")

    # 输出 HTML
    if not args.md:
        html_path = BASE_DIR / "plot_flow.html"
        html_content = generate_html(mermaid_code)
        html_path.write_text(html_content, encoding="utf-8")
        print(f"✅ HTML 流程图已保存: {html_path}")
        print(f"🌐 在浏览器中打开查看: file:///{html_path.as_posix()}")

    print(f"\n📊 共 {len(chapters)} 章, {len(acts)} 幕")


if __name__ == "__main__":
    main()
