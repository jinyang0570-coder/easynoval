# easynoval 使用指南

## 快速开始

### 1. 安装依赖
```bash
cd e:\study\easynoval
pip install uv  # 如果还没安装 uv
uv sync         # 安装项目依赖
```

### 2. 配置 API 密钥
```bash
copy .env.example .env
# 编辑 .env，填入你的 DeepSeek API Key
```

### 3. 生成种子概念
```bash
uv run python seed.py
```
选择你喜欢的概念，复制到 `seed.txt`。

### 4. 跑完整流水线
```bash
uv run python run_pipeline.py --from-scratch
```

## 单独运行各阶段

```bash
# 只跑 Foundation 阶段
uv run python run_pipeline.py --phase foundation

# 只跑 Drafting 阶段
uv run python run_pipeline.py --phase drafting

# 只跑 Revision 阶段
uv run python run_pipeline.py --phase revision

# 只跑 Export 阶段
uv run python run_pipeline.py --phase export
```

## 单独运行单个脚本

```bash
# 生成世界观
uv run python gen_world.py > world.md

# 生成角色
uv run python gen_characters.py > characters.md

# 写第 5 章
uv run python draft_chapter.py 5

# 评估第 5 章
uv run python evaluate.py --chapter=5

# 深度审稿
uv run python review.py

# 对抗编辑（找冗余）
uv run python adversarial_edit.py all

# 应用剪切
uv run python apply_cuts.py all --dry-run
```

## 架构说明

核心文件 `api.py` 是所有 LLM 调用的统一入口。支持任何 OpenAI 兼容的 API。

详细架构见 `README.md`。
