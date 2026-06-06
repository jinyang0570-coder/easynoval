"""Quick test for seed generation with adjusted params."""
from api import call_writer, check_api_key

check_api_key()

prompt = """Generate 3 仙侠 novel seed concepts. Each should be a complete premise.

For EACH concept, provide (write ALL output in Chinese):

编号. 书名
开篇钩子: 一句话。
世界观: 一句话。
核心设定/代价: 一句话。
核心冲突: 一句话。
主题: 一句话。

请避免套路：龙傲天、无脑开后宫、穿越老套开场。
"""

result = call_writer(prompt, max_tokens=2000, temperature=0.8,
                     system="你是一位深谙东方仙侠小说精髓的作家。你生成的概念具体、出人意料、不落俗套。")
print(result)
