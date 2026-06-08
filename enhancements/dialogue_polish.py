"""
dialogue_polish.py — 对话润色

功能:
  章节写完后，对对话部分进行二次润色加工，
  让每个角色的对话更有"人味"而非"书卷气"。

参考来源: 中文网文作者社区经验
  - 口语化技巧: "不是"→"没"、"干什么"→"干嘛"、"不知道"→"不晓得"
  - 对话节奏: 短句、打断、抢话、沉默
  - 潜台词: 嘴上说A实际表达B
  - 小动作: 说话时的手势、表情、眼神、身体姿态

设计思路:
  1. 从章节文本中提取所有对话行
  2. 识别每句对话的说话角色
  3. 加载该角色的角色卡（说话方式特征）
  4. 按角色特征逐句润色
  5. 添加小动作、语气词、打断等口语元素
  6. 检查每段对话的"潜台词"是否清晰

润色规则（参考社区经验）:
  - 规则1: 长句拆短（超过 20 字的对话句拆成短句）
  - 规则2: 加口语词（嗯、啊、嘛、呗、咯、哈）
  - 规则3: 加小动作（说话时同步的身体语言）
  - 规则4: 加打断（两人抢话、话没说完被截断）
  - 规则5: 加沉默（用"..."表示欲言又止）
  - 规则6: 去书面化（"但是"→"可"、"然而"→"不过"）

管线集成点:
  - draft_chapter.py 写完章节后
  - gen_revision.py 重写章节后
"""

import re

from api import call_writer


def extract_dialogue(text: str) -> list[dict]:
    """
    从章节文本中提取所有对话行。

    匹配中文引号内的对话内容，记录说话人和上下文。

    Args:
        text: 章节全文

    Returns:
        list[dict]: 对话行列表
          [
            {"speaker": "角色名或None(未知)", "line": "对话内容",
             "context_before": "前文", "context_after": "后文"}
          ]
    """
    raise NotImplementedError("TODO: 实现对话提取")


def polish_single_line(line: dict, char_card: dict | None) -> str:
    """
    润色单句对话。

    应用口语化、小动作、语气词等规则。

    Args:
        line: 对话行数据
        char_card: 说话角色的角色卡（可为 None）

    Returns:
        str: 润色后的对话行
    """
    raise NotImplementedError("TODO: 实现单句润色")


def polish_chapter(chapter_text: str,
                   character_cards: list[dict]) -> str:
    """
    润色整章的所有对话。

    Args:
        chapter_text: 章节原文
        character_cards: 角色卡列表

    Returns:
        str: 润色后的章节文本

    参考来源: 网文社区"让AI对话像人话"技巧
      - 用短句：正常人说话不会一口气说 30 个字
      - 加打断：真实对话中 30% 以上是未说完就被打断的
      - 加语气词：每 3-5 句对话加一个语气词
      - 加小动作：说话时手的动作、表情变化、身体姿态
      - 加潜台词：嘴上说没关系，表情写满了介意
    """
    raise NotImplementedError("TODO: 实现整章对话润色")


def batch_polish(chapter_files: list[Path]) -> int:
    """
    批量润色多个章节文件的对话。

    Args:
        chapter_files: 章节文件路径列表

    Returns:
        int: 润色的章节数
    """
    raise NotImplementedError("TODO: 实现批量润色")
