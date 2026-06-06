#!/usr/bin/env python3
"""Generate remaining chapters + foreshadowing ledger."""

import sys
from pathlib import Path

from api import call_writer, BASE_DIR


def main():
    mystery_path = BASE_DIR / "MYSTERY.md"
    if not mystery_path.exists():
        print("ERROR: MYSTERY.md not found")
        sys.exit(1)

    mystery = mystery_path.read_text(encoding="utf-8")

    # Read from temp file (written by gen_outline.py)
    part1_path = Path("/tmp/outline_output.md")
    if not part1_path.exists():
        part1_path = BASE_DIR / ".outline_part1.md"
    if not part1_path.exists():
        print("ERROR: outline part 1 not found (run gen_outline.py first)")
        sys.exit(1)

    part1 = part1_path.read_text(encoding="utf-8")

    prompt = f"""以下是 24 章大纲的前 17 章。
大纲在第 17 章中断了。请继续从断点开始，完成第 18-24 章，
然后写伏笔总账。

已有大纲：
{part1}

核心谜题：
{mystery}

然后写：

## 伏笔总账

| # | 线索 | 埋下(章) | 加强(章) | 回收(章) | 类型 |

全部用中文写作。至少包含 15 条伏笔线索。
"""

    print("Calling writer model...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.5,
                         system="你是一位中文网文大纲架构师，继续完善已有大纲。全部用中文写作。")
    print(result)


if __name__ == "__main__":
    main()
