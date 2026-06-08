"""
pacing_optimizer.py — 节奏优化器

功能:
  在章节规划阶段，识别当前剧情的紧张程度，
  自动在紧张章节后插入"透气章"（日常/搞笑/配角互动），
  避免读者全程紧绷或全程平淡。

参考来源: 中文网文节奏经验
  - 经典网文节奏: 紧张→放松→再紧张 的波浪式结构
  - "三紧一松"原则: 每 3-4 章紧张剧情后需要一章缓冲
  - 透气章内容: 配角日常、搞笑互动、主角放松、世界观展示

设计思路:
  1. 在 drafting 前分析大纲中每章的情感强度
  2. 标记紧张章节（战斗/冲突/危机）和放松章节（日常/搞笑）
  3. 如果连续多章紧张，提示需要插入透气章
  4. 透气章自动生成建议（基于配角关系和世界观素材）

节奏模型:
  - 动作场景: 高强度 (8-10)
  - 冲突对话: 中高强度 (6-8)
  - 推进剧情: 中等 (4-6)
  - 日常/搞笑: 低强度 (2-4)
  - 过渡/铺垫: 低强度 (1-2)

管线集成点:
  - run_pipeline.py 的 drafting 循环中
  - 在写下一章前评估当前节奏状态
"""


# ── 节奏配置 ────────────────────────────────────────────────────────

# 连续几章高强度后需要插入透气章
MAX_TENSE_CHAPTERS = 4
# 透气章最低占比（每 10 章至少 1-2 章透气）
MIN_BREATHER_RATIO = 0.15


def estimate_tension(chapter_outline: str) -> int:
    """
    根据大纲估算章节的情感强度 (1-10)。

    分析关键词: 战斗、冲突、对决、危机、追杀等。
    参考网文社区的"爽点密度"概念。

    Args:
        chapter_outline: 该章的大纲文本

    Returns:
        int: 紧张度评分 (1=最放松, 10=最紧张)
    """
    raise NotImplementedError("TODO: 实现紧张度估算")


def need_breather(history: list[int]) -> bool:
    """
    判断是否需要在当前插入透气章。

    逻辑:
      - 如果最近 MAX_TENSE_CHAPTERS 章的平均紧张度 > 7
      - 且上一章不是透气章
      - 则返回 True

    Args:
        history: 最近 N 章的紧张度评分列表

    Returns:
        bool: 是否需要透气章
    """
    raise NotImplementedError("TODO: 实现透气判断")


def suggest_breather(chapter_num: int, characters: list[dict],
                     world: str, recent_plot: str) -> str:
    """
    生成透气章的内容建议。

    透气章类型:
      1. 配角日常: 配角A和配角B的互动、支线
      2. 搞笑段落: 主角吃瘪、误会、弹幕式自嘲
      3. 世界观展示: 通过日常场景自然渗透设定
      4. 回忆/铺垫: 借助轻松场景埋下后期伏笔

    Args:
        chapter_num: 当前章节号
        characters: 角色列表
        world: 世界观文本
        recent_plot: 最近的剧情摘要

    Returns:
        str: 透气章写作建议
    """
    raise NotImplementedError("TODO: 实现透气章建议生成")
