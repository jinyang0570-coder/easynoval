"""
flavor_inject.py — 趣味支线注入

功能:
  在写作时，自动为章节注入"无用但有趣"的调味内容：
  配角拌嘴、路人吐槽、内心弹幕、动物萌态、剧情 callback 等。
  这些内容不推动主线，但让世界更鲜活、读者会心一笑。

参考来源: 中文网文"调味"经验
  - 热门网文中 10-15% 篇幅是"不推动主线但好看"的内容
  - 配角互动是读者"二创"和"磕CP"的素材来源
  - 内心弹幕（主角自嘲/吐槽）是男频网文重要爽点

设计思路:
  1. 分析当前章节的剧情类型（紧张/日常/推进）
  2. 根据紧张度选择合适的调味类型
  3. 从角色卡/世界观中提取调味素材
  4. 生成 100-300 字的调味段落
  5. 嵌入章节的合适位置

调味类型:
  - 紧张章后: 搞笑缓解（主角自嘲、配角吐槽）
  - 推进章中: 穿插配角对话（A问B"你觉得主角能行吗"）
  - 日常章中: 加长群像互动（3+角色一起出现更有生活感）
  - 过渡章: 加路人视角（从路人的眼光看这个世界）
  - 任何章: callback（引用前文的梗/名场面）

管线集成点:
  - draft_chapter.py 写章节时
  - 在 prompt 中追加调味素材
"""

from api import call_writer


# ── 调味类型 ────────────────────────────────────────────────────────

FLAVOR_TYPES = {
    "配角拌嘴": "两个关系微妙的配角之间的即兴对话，互相挤兑/吐槽",
    "路人吐槽": "不重要的路人甲对当前事件的看法，侧面反映世界",
    "内心弹幕": "主角的内心OS，自嘲/吐槽/毒舌（适合男频）",
    "动物彩蛋": "小动物的迷之行为（猫/狗/灵兽等）",
    "剧情callback": "引用前文某个场景/台词/梗，制造会心一笑",
    "配角高光": "配角突然展示你不知道的一面（原来他还有这本事）",
}


def select_flavor_type(chapter_tension: int, recent_flavors: list[str]) -> str:
    """
    根据当前紧张度和近期已用的调味类型，选择最合适的调味类型。

    Args:
        chapter_tension: 当前章节紧张度 (1-10)
        recent_flavors: 最近几章已用的调味类型列表

    Returns:
        str: 选中的调味类型名
    """
    raise NotImplementedError("TODO: 实现调味类型选择")


def generate_flavor(chapter_num: int, flavor_type: str,
                    characters: list[dict], world_context: str,
                    recent_plot: str) -> str:
    """
    生成调味段落。

    Args:
        chapter_num: 当前章节号
        flavor_type: 调味类型
        characters: 当前可用的角色列表
        world_context: 世界观文本
        recent_plot: 最近的剧情摘要

    Returns:
        str: 生成的调味段落（100-300字）

    实现要点:
      - 调味内容应该有"人味"——像是作者即兴写着玩的
      - 不要刻意搞笑，要让搞笑自然发生
      - 如果有 callback，确保引用的内容读者能认出来
      - 调味内容不改变任何角色的核心设定
    """
    raise NotImplementedError("TODO: 实现调味段落生成")


def inject_flavor(chapter_text: str, flavor_text: str,
                  position: str = "auto") -> str:
    """
    将调味段落嵌入章节的合适位置。

    Args:
        chapter_text: 章节原始文本
        flavor_text: 调味段落
        position: 插入位置（"auto"自动/"开头"/"中间"/"结尾"）

    Returns:
        str: 嵌入了调味段落的章节文本
    """
    raise NotImplementedError("TODO: 实现调味段落嵌入")
