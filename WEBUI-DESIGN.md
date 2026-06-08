# easynoval Web 可视化控制台 — 设计方案

> 评估日期: 2026-06-07
> 可行性评估: **> 98%** ✅

## 可行性分析

### ✅ 已有的基础设施

| 组件 | 状态 | 说明 |
|------|------|------|
| HTTP 服务器 | ✅ 已有 | `serve_novels.py`，基于 Python HTTPServer |
| SPA 前端 | ✅ 雏形 | `landing/dashboard.html`，已实现小说列表/管线控制 |
| 后台任务管理 | ✅ 已实现 | threading + subprocess + 轮询 |
| 管线 API | ✅ 已实现 | 状态查询/任务启动/日志流 |
| 文件 API | ✅ 已有 | 章节列表/内容读取/有声书播放 |
| 管线状态管理 | ✅ 已有 | `state.json` |
| 环境 | ✅ | Python 3.12 + edge-tts + 现有依赖 |

### ⚠️ 需要扩展的模块

| 模块 | 复杂度 | 方案 |
|------|--------|------|
| 管道编排 UI | 中 | DAG 可视化 + 阶段卡片 |
| 章节编辑器 | 中 | 浏览器内编辑 + 自动保存 |
| 配置编辑 | 低 | 表单映射 config.py |
| 实时日志 | 低 | SSE 替代轮询 |
| 文件监视 | 低 | watchfiles 自动刷新 |
| 角色/世界观管理 | 中 | 列表 + 编辑 + 版本对比 |

### 🔮 技术选型建议

```
后端:   Python (扩展 serve_novels.py，零额外框架)
前端:   Vanilla JS (无构建步骤，零依赖)
日志:   轮询 → 后续升级为 SSE
部署:   python serve_novels.py（已有）
```

**为什么不用框架？**
- 这是单用户本地工具，不需要鉴权/路由/SSR
- 零构建步骤意味着修改 HTML 立刻生效，开发体验最佳
- 当前 `dashboard.html` 已证明 Vanilla JS 足够胜任

---

## 框架结构

### 目录结构

```
easynoval/
├── serve_novels.py         ← HTTP 服务器（入口）
├── landing/
│   ├── dashboard.html      ← 主控制台 SPA（已创建）
│   ├── css/                ← 样式拆分（可选）
│   │   └── dashboard.css
│   └── js/                 ← JS 模块化（可选）
│       ├── app.js          ← 主应用/路由
│       ├── api.js          ← API 客户端
│       ├── pipeline.js     ← 管线控制
│       ├── chapters.js     ← 章节管理
│       ├── audiobook.js    ← 有声书管理
│       └── settings.js     ← 配置管理
├── config.py               ← 全局配置
└── *.py                    ← 各管线脚本（不变）
```

### 前端页面结构

```
┌─────────────────────────────────────────────┐
│  Header: easynoval · 状态指示器 · 服务器IP    │
├──────────┬──────────────────────────────────┤
│ Sidebar  │  Main Content                     │
│          │                                   │
│ 📚 小说列表 │  ┌─ Tab Bar ─────────────────┐   │
│  ├ 规则怪谈 │  │ 管线 │ 章节 │ 有声书 │ 配置 │   │
│  ├ 另一个   │  └──────────────────────────┘   │
│  └ ...     │                                   │
│           │  ┌─ Pipeline Tab ──────────────┐  │
│ 📊 总览    │  │ 📊 统计卡片                  │  │
│           │  │   阶段 · 迭代 · 章节 · 评分    │  │
│           │  ├────────────────────────────┤  │
│           │  │ 🏗️ Pipeline DAG            │  │
│           │  │   seed → outline → world   │  │
│           │  │   → characters → draft →   │  │
│           │  │   → revise → export → audio│  │
│           │  ├────────────────────────────┤  │
│           │  │ 🎮 阶段控制按钮             │  │
│           │  ├────────────────────────────┤  │
│           │  │ 📋 实时日志面板             │  │
│           │  └────────────────────────────┘  │
│           │                                   │
│           │  ┌─ Chapters Tab ─────────────┐  │
│           │  │ 章节列表（可点击展开预览）    │  │
│           │  │ 编辑按钮 → 内嵌编辑器        │  │
│           │  │ 评分/状态标记                │  │
│           │  └────────────────────────────┘  │
│           │                                   │
│           │  ┌─ Audiobook Tab ────────────┐  │
│           │  │ 🎧 生成按钮 · 语音选择      │  │
│           │  │ MP3 列表 + 音频播放器       │  │
│           │  └────────────────────────────┘  │
└──────────┴──────────────────────────────────┘
```

### 后端 API 设计

```
# ── 小说管理 ──
GET    /api/novels                  # 列出所有小说（已实现）

# ── 管线控制 ──
GET    /api/pipeline/state?novel=X  # 获取管线状态（已实现）
POST   /api/pipeline/run            # 启动管线任务（已实现）
  body: { novel, script, phase }
GET    /api/pipeline/task/<id>      # 轮询任务状态（已实现）

# ── 章节管理 ──
GET    /api/chapters/<novel>        # 列出章节（已实现）
GET    /api/chapter/<novel>/<file>  # 获取章节内容（已实现）
PUT    /api/chapter/<novel>/<file>  # 保存章节编辑 ← 新增
POST   /api/chapter/<novel>         # 创建新章节 ← 新增

# ── 有声书 ──
GET    /api/audiobook/<novel>       # 列出有声章节（已实现）
GET    /audio/<novel>/<file>        # 流式播放 MP3（已实现）
POST   /api/audiobook/generate      # 触发有声书生成 ← 新增

# ── 配置 ──
GET    /api/config                  # 读取配置 ← 新增
POST   /api/config                  # 保存配置 ← 新增

# ── 世界观/角色 ──
GET    /api/world/<novel>           # 读取世界观文档 ← 新增
GET    /api/characters/<novel>      # 读取角色文档 ← 新增
```

### 数据流

```
浏览器                    serve_novels.py                   管线脚本
  │                           │                                │
  │  POST /api/pipeline/run    │                                │
  │ ─────────────────────────→│                                │
  │  { task_id: "abc123" }    │   threading.Thread(target=     │
  │ ←─────────────────────────│     _run_script_task)           │
  │                           │        │                       │
  │  GET /api/pipeline/task/   │        │  subprocess.Popen     │
  │    abc123 (每1s轮询)       │        │──────────────────────→│
  │ ←─────────────────────────│        │  python gen_xxx.py     │
  │  { status, logs, ... }    │        │←──────────────────────│
  │                           │        │  stdout → logs[]       │
  │                           │        │                       │
  │  status: "completed"      │        │                       │
  │ ←─────────────────────────│        │                       │
```

### 实施路线图

| 阶段 | 内容 | 工作量 |
|------|------|--------|
| **Phase 0** ✅ 已完成 | Web 控制台雏形 (小说列表 + 管线控制 + 章节预览 + 有声书播放) | ~1 天 |
| **Phase 1** | 章节编辑器 + 自动保存 + 配置表单 | ~1 天 |
| **Phase 2** | Pipeline DAG 可视化 + 世界观/角色管理 | ~1 天 |
| **Phase 3** | SSE 实时日志 + 自动文件监视刷新 | ~0.5 天 |
| **Phase 4** | 界面美化 + 响应式 + 暗色主题完善 | ~0.5 天 |

**总计: ~4 天即可完成完整可视化操作界面**

---

## 结论

**可行性: > 98%** — 核心基础设施已全部就绪：

1. ✅ HTTP 服务器已运行且可扩展
2. ✅ 后台任务执行 + 日志收集已实现
3. ✅ 前端 SPA 框架已搭建
4. ✅ 所有管线脚本可独立调用
5. ✅ 状态管理通过 state.json 统一

唯一需要确认的是：是否需要**保持单页应用（当前方案）**，还是转向 **FastAPI + React/Vue + 构建工具** 的更重型方案。推荐保持当前轻量方案，零构建步骤 + 零额外依赖，对单用户本地工具而言是最优解。
