#!/usr/bin/env python3
"""
edge-tts 有声书生成 — 将小说 txt 章节转为 MP3。

用法:
  python gen_audiobook.py                     # 全部小说全部章节
  python gen_audiobook.py 1                   # 单章
  python gen_audiobook.py 1 5                 # 1-5 章
  python gen_audiobook.py --novel <书名>       # 指定小说
  python gen_audiobook.py --voice zh-CN-YunxiNeural  # 指定语音

默认语音: zh-CN-XiaoxiaoNeural (晓晓 女声)
其他推荐:
  zh-CN-YunxiNeural       (云希 男声)
  zh-CN-XiaoyiNeural      (晓伊 女声)
  zh-CN-YunjianNeural     (云健 男声)
"""
import argparse
import asyncio
import sys
from pathlib import Path

import config

NOVELS_DIR = config.OUTPUT_DIR
DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"


async def _generate_chapter(txt_path: Path, out_path: Path, voice: str):
    """用 edge-tts 将单个 txt 文件转为 MP3。"""
    import edge_tts

    text = txt_path.read_text(encoding="utf-8").strip()
    if not text:
        print(f"  ⚠ 跳过空文件: {txt_path.name}")
        return False

    communicate = edge_tts.Communicate(text, voice)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    await communicate.save(str(out_path))
    size_kb = out_path.stat().st_size / 1024
    print(f"  ✓ {txt_path.name} → {out_path.name} ({size_kb:.0f} KB)")
    return True


async def generate_audiobook(novel_dir: Path, voice: str,
                              chapters: list[int] | None = None):
    """为指定小说生成有声书。"""
    txt_dir = config.TXT_DIR / novel_dir.name
    if not txt_dir.exists():
        print(f"  ⚠ 未找到 txt 目录: {txt_dir}")
        return

    files = sorted(txt_dir.glob("ch_*.txt"))
    if not files:
        print(f"  ⚠ txt 目录中没有章节文件")
        return

    # 过滤章节
    if chapters is not None:
        matched = []
        for f in files:
            try:
                ch_num = int(f.stem.split("_")[1])
                if ch_num in chapters:
                    matched.append(f)
            except (IndexError, ValueError):
                continue
        files = matched

    if not files:
        print(f"  ⚠ 没有匹配的章节")
        return

    audiobook_dir = config.AUDIOBOOK_DIR / novel_dir.name
    print(f"\n🔊 生成有声书: {novel_dir.name}")
    print(f"   语音: {voice}")
    print(f"   章节: {len(files)} 章 → {audiobook_dir}\n")

    for f in files:
        out = audiobook_dir / f.name.replace(".txt", ".mp3")
        await _generate_chapter(f, out, voice)

    print(f"\n✅ 完成! {len(files)} 个 MP3 已生成到 {audiobook_dir}")


def main():
    parser = argparse.ArgumentParser(description="edge-tts 有声书生成")
    parser.add_argument("chapters", nargs="*",
                        help="章节号，如 1 或 1 5，省略则全部")
    parser.add_argument("--novel", type=str, default=None,
                        help="小说名（不指定则处理全部）")
    parser.add_argument("--voice", type=str, default=DEFAULT_VOICE,
                        help=f"语音名称（默认: {DEFAULT_VOICE}）")
    args = parser.parse_args()

    # 解析章节范围
    chapters = None
    if args.chapters:
        if len(args.chapters) == 1:
            chapters = [int(args.chapters[0])]
        elif len(args.chapters) == 2:
            chapters = list(range(int(args.chapters[0]),
                                  int(args.chapters[1]) + 1))
        else:
            parser.print_help()
            sys.exit(1)

    # 收集要处理的小说目录
    if args.novel:
        novel_dir = NOVELS_DIR / args.novel
        if not novel_dir.exists():
            print(f"未找到小说: {args.novel}")
            sys.exit(1)
        novel_dirs = [novel_dir]
    else:
        # 通过 txt 目录反向查找有 txt 输出的小说
        txt_base = config.TXT_DIR
        novel_dirs = []
        if txt_base.exists():
            for d in sorted(txt_base.iterdir()):
                if d.is_dir() and list(d.glob("ch_*.txt")):
                    src = NOVELS_DIR / d.name
                    if src.exists():
                        novel_dirs.append(src)

    if not novel_dirs:
        print(f"没有找到可处理的小说 (在 {NOVELS_DIR})")
        return

    async def run_all():
        for nd in novel_dirs:
            await generate_audiobook(nd, args.voice, chapters)

    asyncio.run(run_all())


if __name__ == "__main__":
    main()
