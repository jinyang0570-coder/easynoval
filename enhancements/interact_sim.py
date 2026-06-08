"""
interact_sim.py — 幕间推演

功能:
  每 5-10 章之间运行一次角色自主互动推演，让多个角色 agent
  根据当前剧情状态独立产生反应，生成支线素材、丰富世界观。

参考来源: Generative Agents (Smallville) 架构论文
  - 记忆流架构: 事件 → 记忆 → 反思 → 规划 的管道设计
  - 通信成本控制: 不是所有 agent 同时对话，而是按相关性触发
  - 记忆机制: 最近记忆、重要记忆、相关记忆的检索优先级

设计思路:
  1. 管线每写 N 章后暂停，运行一次幕间推演
  2. 收集当前剧情摘要 + 各角色卡状态
  3. 选择与当前剧情最相关的 3-5 个角色参与推演
  4. 每个角色独立产生"反应"：怎么想？会做什么？
  5. 角色之间按关系网络交叉影响反应
  6. 汇总推演结果作为"支线素材"，供后续 drafting 参考

记忆流架构（参考 Generative Agents）:
  推演: 观察(当前剧情) → 记忆(检索相关过往) → 反思(产生新想法)
                                                      ↓
  行动: 规划(短期目标调整) → 执行(产生支线建议)

管线集成点:
  - run_pipeline.py 的 drafting 循环中
  - 每 CHAPTERS_PER_INTERLUDE 章调用一次

配置参数:
  - CHAPTERS_PER_INTERLUDE: 多少章运行一次推演（默认 5）
  - MAX_INTERLUDE_AGENTS: 每次参与推演的最大角色数（默认 5）
"""

from api import BASE_DIR, call_writer

# 每多少章运行一次推演
CHAPTERS_PER_INTERLUDE = 5
# 每次参与推演的最大角色数
MAX_INTERLUDE_AGENTS = 5


def should_run(chapter_num: int) -> bool:
    """
    判断当前章节是否需要运行幕间推演。

    Args:
        chapter_num: 当前章节号

    Returns:
        bool: 是否应该运行
    """
    if chapter_num <= 0:
        return False
    return chapter_num % CHAPTERS_PER_INTERLUDE == 0


def select_participants(chapter_num: int, all_characters: list[dict],
                        story_state: dict) -> list[str]:
    """
    选择参与推演的角色。

    参考 Generative Agents 的"相关性触发"机制:
      - 不是所有角色同时参与
      - 选择与当前剧情最相关的角色
      - 优先选择: 最近出现过、关系紧密、有未完成目标

    Args:
        chapter_num: 当前章节号
        all_characters: 所有角色列表
        story_state: 当前故事状态

    Returns:
        list[str]: 参与推演的角色名列表
    """
    raise NotImplementedError("TODO: 实现角色选择")


def run_interlude(chapter_num: int, story_summary: str,
                  participants: list[str]) -> dict:
    """
    执行一次幕间推演。

    参考 Generative Agents 的记忆流架构:
      1. 观察: 每个角色接收当前剧情摘要
      2. 记忆检索: 从角色卡中查找相关过往
      3. 反思: 角色独立产生对当前局势的看法
      4. 互动: 角色之间交叉影响（按关系网络）
      5. 产出: 每个角色的潜在行为建议

    Args:
        chapter_num: 当前章节号
        story_summary: 截止当前的剧情摘要
        participants: 参与推演的角色名列表

    Returns:
        dict: 推演结果，包含每个角色的反应和建议
              {
                "interactions": [
                  {"character": "甲", "reaction": "...", "suggestion": "..."},
                  ...
                ],
                "new_conflicts": ["新矛盾线索1", ...],
                "world_changes": ["世界观变化1", ...]
              }

    注意:
      - 推演结果只是"建议"，主模型决定是否采纳
      - 这就是"剧情护栏"——角色可以提建议但不能决定剧情走向
    """
    raise NotImplementedError("TODO: 实现幕间推演")


def merge_suggestions(suggestions: dict, chapter_prompt: str) -> str:
    """
    将推演结果融入下一阶段的写作 prompt。

    参考 Generative Agents 的"规划"阶段:
      - 角色的建议被转化为可选的剧情走向
      - 主模型在写后续章节时可以参考这些建议

    Args:
        suggestions: run_interlude 的返回结果
        chapter_prompt: 原始的章节写作 prompt

    Returns:
        str: 增强后的 prompt（追加了支线素材）
    """
    raise NotImplementedError("TODO: 实现推演结果融合")
