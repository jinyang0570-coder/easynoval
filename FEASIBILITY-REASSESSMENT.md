# easynoval 可视化 App — 可行性重评估

> 评估日期: 2026-06-07
> 版本: v2（新增有声书分离存储 + Windows/Android 双端）

---

## 一、需求梳理

### 1.1 有声书存储架构

```
当前:   E:/my-novel/<书名>/audiobook/ch_XX.mp3        ← 和文本混在一起
新方案: E:/my-novel-audiobook/<书名>/ch_XX.mp3         ← 独立根目录
        E:/my-novel/<书名>/txt/ch_XX.txt               ← 纯文本不变
```

| 需求 | 说明 |
|------|------|
| 默认只生成文本 | 有声书可选，不默认勾选 |
| 生成时勾选一起生成 | 在 UI 上添加复选框 |
| 后续单独生成 | 在小说详情页提供"生成有声书"按钮 |
| 独立存储根目录 | `config.py` 新增 `AUDIOBOOK_DIR` 配置项 |

### 1.2 双端 App

| 平台 | 方案 | 说明 |
|------|------|------|
| **Windows** | **Tauri v2** | Rust + Webview，包装 Web 仪表盘，~5MB 安装包 |
| **Android** | **Flutter** 或 **Kotlin (扩展 easy-reader)** | 二选一 |

### 1.3 功能矩阵

| 功能 | Windows | Android |
|------|---------|---------|
| 仪表盘（管线状态/统计） | ✅ | ✅ |
| 小说列表 + 预览（书名/简介/目录） | ✅ | ✅ |
| 章节内容阅读 | ✅ | ✅ |
| 有声书生成控制 | ✅ | ✅ |
| 有声书在线播放 | ✅ | ✅ |
| 有声书下载到本地 | — | ✅（离线播放） |
| 管线阶段执行 | ✅（本地运行） | ✅（远程触发） |

---

## 二、现有基础设施盘点

### ✅ 已完成 (可直接复用)

```
serve_novels.py  (HTTP 服务器)
├── GET  /api/novels              → 小说列表（含 hasAudiobook 字段）
├── GET  /api/pipeline/state      → 管线状态
├── POST /api/pipeline/run        → 后台执行脚本 + 日志收集
├── GET  /api/pipeline/task/<id>  → 任务轮询
├── GET  /api/chapters/<novel>    → 章节列表
├── GET  /api/chapter/<novel>/<f> → 章节内容
├── GET  /api/audiobook/<novel>   → 有声章节列表
├── GET  /audio/<novel>/<file>    → MP3 流式播放
└── GET  /dashboard               → Web 控制台 UI
```

### 🔧 需要修改

| 文件 | 改动 | 工作量 |
|------|------|--------|
| `config.py` | 新增 `AUDIOBOOK_DIR` 独立根目录 | ~5 分钟 |
| `gen_audiobook.py` | 支持 `--output-dir` 参数写入独立目录 | ~10 分钟 |
| `serve_novels.py` | `NOVEL_DIRS` 增加有声书目录扫描 | ~10 分钟 |
| `serve_novels.py` | 修改 `/api/novels` 返回 `description` 字段 | ~5 分钟 |

### 🆕 需要新建

| 组件 | 技术选型 | 工作量估计 |
|------|----------|-----------|
| **Windows App** | Tauri v2 (Rust + HTML/JS/CSS) | ~3 天 |
| **Android App** | 见下方方案对比 | ~5-7 天 |
| **有声书独立存储** | config.py + gen_audiobook.py 修改 | ~0.5 天 |

---

## 三、技术方案对比

### 3.1 Windows App 方案

| 方案 | 安装包 | 开发语言 | 学习成本 | 推荐度 |
|------|--------|----------|----------|--------|
| **Tauri v2** ⭐ | ~5MB | Rust + Web | 低（前端复用） | ⭐⭐⭐⭐⭐ |
| Electron | ~150MB | JS/TS | 低 | ⭐⭐⭐ |
| Python + Flet | ~50MB | Python | 中 | ⭐⭐⭐ |
| Flutter Desktop | ~15MB | Dart | 中 | ⭐⭐⭐⭐ |

**推荐: Tauri v2**
- 可直接复用 `landing/dashboard.html` 作为 UI
- Rust 后端可调用 Python 子进程（通过 `Command` API）
- 安装包极小
- 天然安全（无 Node.js 攻击面）

### 3.2 Android App 方案

| 方案 | 代码复用 | 开发周期 | 维护成本 | 推荐度 |
|------|----------|----------|----------|--------|
| **扩展 easy-reader** ⭐ | 高（已有阅读器） | ~3 天 | 低 | ⭐⭐⭐⭐⭐ |
| 新建 Flutter 项目 | 可同时构建 Windows | ~7 天 | 中 | ⭐⭐⭐⭐ |
| 新建 Kotlin 项目 | 低 | ~10 天 | 中 | ⭐⭐⭐ |

**推荐: 扩展现有 easy-reader (Kotlin + Jetpack Compose)**
- 已具备：书架管理、章节阅读器、WiFi 导入、本地存储
- 需新增：仪表盘页面（WebView 或原生）、管线控制 API、有声书播放器
- 用户已有 Android 开发环境（有 setup_local_env.ps1）

---

## 四、系统架构总览

```
┌─────────────────────────────────────────────────────┐
│                  PC (本地)                            │
│                                                      │
│  ┌──────────────────┐    ┌──────────────────────┐   │
│  │  easynoval 管线    │    │  serve_novels.py     │   │
│  │  (Python 脚本)    │───→│  HTTP API 服务器      │   │
│  │  seed.py          │    │                      │   │
│  │  gen_outline.py   │    │  /api/novels         │   │
│  │  draft_chapter.py │    │  /api/pipeline/*     │   │
│  │  gen_audiobook.py │    │  /api/chapters/*     │   │
│  │  ...              │    │  /audio/*            │   │
│  └──────────────────┘    └────────┬─────────────┘   │
│                                   │                  │
│  ┌──────────────────┐             │                  │
│  │  存储              │             │                  │
│  │  E:/my-novel/     │             │                  │
│  │  E:/my-novel-     │             │                  │
│  │    audiobook/     │             │                  │
│  └──────────────────┘             │                  │
└───────────────────────────────────┼──────────────────┘
                                    │ HTTP
                    ┌───────────────┼───────────────┐
                    │               │                │
         ┌──────────▼───┐   ┌──────▼────────┐
         │  Windows App  │   │  Android App   │
         │  (Tauri)      │   │  (easy-reader  │
         │               │   │   扩展)         │
         │  · 仪表盘      │   │               │
         │  · 管线控制    │   │  · 仪表盘      │
         │  · 章节阅读    │   │  · 管线控制    │
         │  · 有声书播放  │   │  · 章节阅读    │
         │  · 有声书生成  │   │  · 有声书播放  │
         └───────────────┘   │  · 离线缓存    │
                              └───────────────┘
```

---

## 五、数据流

### 5.1 有声书生成流程（新）

```
用户勾选/点击"生成有声书"
       │
       ▼
serve_novels.py POST /api/pipeline/run
  body: { novel: "xx", phase: "audiobook",
          output_dir: "E:/my-novel-audiobook" }
       │
       ▼
后台线程: python gen_audiobook.py --novel "xx"
         --output-dir "E:/my-novel-audiobook"
       │
       ▼
遍历 E:/my-novel/<书名>/txt/ch_XX.txt
       │
       ▼
edge-tts 生成 MP3
       │
       ▼
输出到 E:/my-novel-audiobook/<书名>/ch_XX.mp3
```

### 5.2 有声书播放流程

```
Windows App                     serve_novels.py
   │                                  │
   │ GET /api/audiobook/<书名>         │
   │─────────────────────────────────→│
   │ { chapters: [{filename,size}] }  │
   │←─────────────────────────────────│
   │                                  │
   │ <audio src="/audio/<书名>/       │
   │   ch_01.mp3" controls>           │
   │─────────────────────────────────→│
   │ ← MP3 stream ──────────────────│
```

### 5.3 离线下载（Android 独有）

```
Android App                     serve_novels.py
   │                                  │
   │ GET /audio/<书名>/ch_01.mp3      │
   │─────────────────────────────────→│
   │ ← MP3 binary ──────────────────│
   │                                  │
   │ 保存到:                           │
   │ Android/data/.../audiobook/      │
   │ <书名>/ch_01.mp3                 │
   │                                  │
   │ (下次离线时从本地播放)             │
```

---

## 六、可行性结论

| 维度 | 评估 | 说明 |
|------|------|------|
| **后端就绪度** | ✅ **100%** | serve_novels.py 已实现全部所需 API |
| **有声书分离** | ✅ **100%** | 仅需新增配置项 + 修改输出路径 |
| **Windows App** | ✅ **> 95%** | Tauri 包装现有 Web UI，已有可工作的 dashboard.html |
| **Android App** | ✅ **> 95%** | 已有完整的 Kotlin/Compose 项目，只需新增页面 |
| **双端协同** | ✅ **100%** | 同一套 HTTP API，两端调用方式一致 |
| **有声书离线** | ✅ **100%** | 标准 HTTP 文件下载，Android 端存本地即可 |
| **章节预览** | ✅ **100%** | `/api/chapter/` API 已实现 |
| **技术风险** | ✅ **极低** | 无新技术栈探索，全是成熟方案 |

### 综合可行性评估: **> 97%** ✅

仅有的不确定性：
1. **Tauri v2** 对 Windows WebView2 的依赖（Win10+ 自带，Win10 以下需安装）— 风险极低
2. Android 端仪表盘用 WebView 加载本地 HTML vs 原生 Compose 实现的选择 — 两种方案都可行

### 预估工作量

| 模块 | 工时 | 说明 |
|------|------|------|
| 有声书独立存储改造 | 0.5 天 | config.py + gen_audiobook.py |
| Windows Tauri App | 2 天 | 初始化项目 + 包装 dashboard + 原生功能 |
| Android APP (扩展) | 3 天 | 仪表盘页面 + 管线控制 + 有声书播放器 + 离线下载 |
| 集成测试 + 调优 | 1 天 | 双端联调 |
| **总计** | **~6.5 天** | |

---

## 七、推荐实施路线

```
Phase 0: 有声书存储改造 (0.5天)
  ├── config.py 新增 AUDIOBOOK_DIR
  ├── gen_audiobook.py 支持独立输出
  └── serve_novels.py 扫描独立目录

Phase 1: Windows App — Tauri (2天)
  ├── npx create-tauri-app
  ├── 嵌入 dashboard.html 作为主界面
  ├── 添加窗口菜单、系统托盘
  └── 打包为 MSI 安装包

Phase 2: Android App — 扩展 easy-reader (3天)
  ├── 新增 PipelineScreen (Compose)
  │   ├── 仪表盘（统计卡片 + 阶段按钮）
  │   ├── 管线日志面板
  │   └── 小说详情（简介/目录/预览）
  ├── 新增 AudiobookPlayerScreen
  │   ├── 章节列表 + 播放器
  │   └── 下载到本地离线播放
  ├── NovelServerClient 扩展
  │   ├── fetchPipelineState()
  │   ├── runPipeline(phase)
  │   └── pollTask(taskId)
  └── 更新导航 (NavGraph)

Phase 3: 集成测试 + 细节打磨 (1天)
  ├── Windows ↔ Android 联调
  ├── 有声书全流程测试
  └── 边界情况处理
```

---

**请确认是否按此方案实施？确认后我将从 Phase 0 开始编码。**
