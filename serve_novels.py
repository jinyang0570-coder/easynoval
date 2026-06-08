"""
EasyReader WiFi 导入 — PC 端小说文件服务器 & Web 控制台
用法: python serve_novels.py [端口号]
默认端口 8000，在手机上打开 EasyReader → WiFi 导入 → 输入本机 IP:端口
Web 控制台: 浏览器打开 http://localhost:8000
"""

import sys
import json
import os
import socket
import urllib.parse
import threading
import subprocess
import time
import uuid
import re
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

# 确保项目根目录在 sys.path 中
_PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(_PROJECT_ROOT))

import config
NOVEL_DIRS = [
    Path(__file__).parent / "output" / "novels",
    Path(__file__).parent / "novels",
    Path("E:/my-novel"),            # 原始数据
]

# 导入配置以获取独立存储路径
import config
TXT_BASE = config.TXT_DIR           # E:/my-novel/_txt
AUDIO_BASE = config.AUDIOBOOK_DIR   # E:/my-novel/_audiobook

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000

# ── 后台任务管理 ──────────────────────────────────────────────────
_tasks: dict[str, dict] = {}
_tasks_lock = threading.Lock()

def _run_script_task(task_id: str, script: str, cwd: Path):
    """在后台线程中运行脚本，收集日志。"""
    try:
        proc = subprocess.Popen(
            f"python -u {script}",
            shell=True, cwd=str(cwd),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace",
        )
        lines = []
        for line in iter(proc.stdout.readline, ""):
            line = line.rstrip("\n\r")
            if line:
                lines.append(line)
                with _tasks_lock:
                    if task_id in _tasks:
                        _tasks[task_id]["logs"] = lines[-100:]  # keep last 100
        proc.wait()
        with _tasks_lock:
            if task_id in _tasks:
                _tasks[task_id]["status"] = "completed" if proc.returncode == 0 else "failed"
                _tasks[task_id]["exit_code"] = proc.returncode
                _tasks[task_id]["logs"] = lines[-100:]
    except Exception as e:
        with _tasks_lock:
            if task_id in _tasks:
                _tasks[task_id]["status"] = "failed"
                _tasks[task_id]["error"] = str(e)


class NovelAPIHandler(SimpleHTTPRequestHandler):
    """提供小说列表和下载的 HTTP 服务器"""

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        # Dashboard
        if path == "/" or path == "/dashboard":
            self._serve_dashboard()
        elif path == "/api/novels":
            self._list_novels()
        elif path == "/api/audiobooks":
            self._list_audiobooks()
        elif path.startswith("/api/audiobook/"):
            self._list_novel_audiobook(path)
        elif path.startswith("/api/pipeline/state"):
            self._pipeline_state()
        elif path.startswith("/api/pipeline/task/"):
            self._get_task(path)
        elif path.startswith("/api/chapters/"):
            self._list_chapters(path)
        elif path.startswith("/api/chapter/"):
            self._get_chapter(path)
        elif path == "/api/seeds":
            self._list_seeds()
        elif path == "/api/config":
            self._get_config()
        elif path == "/api/enhancements":
            self._get_enhancements()
        elif path == "/api/plot/flow":
            self._serve_plot_flow()
        elif path.startswith("/audio/"):
            self._serve_audio(path)
        elif path.startswith("/download/"):
            self._download_file(path)
        else:
            self._serve_help_page()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/pipeline/run":
            self._run_pipeline()
        elif path == "/api/seeds/generate":
            self._generate_seeds()
        elif path == "/api/seeds/riff":
            self._riff_seeds()
        elif path == "/api/seeds/use":
            self._use_seed()
        elif path == "/api/config":
            self._save_config()
        elif path == "/api/enhancements/toggle":
            self._toggle_enhancement()

    def _list_novels(self):
        """JSON API: 列出所有可用的小说"""
        novels = []
        seen = set()  # dedup by name

        for entry in NOVEL_DIRS:
            if not entry.exists():
                continue

            if entry.is_file() and entry.suffix == ".txt":
                name = entry.stem
                if name not in seen:
                    seen.add(name)
                    novels.append(self._make_novel_info(
                        name=name, novel_dir=entry.parent,
                        source_dir=entry.parent, is_fulltext=True,
                    ))
                continue

            if not entry.is_dir():
                continue

            for sub in sorted(entry.iterdir()):
                if not sub.is_dir():
                    if sub.suffix == ".txt" and sub.stem not in seen:
                        seen.add(sub.stem)
                        novels.append(self._make_novel_info(
                            name=sub.stem, novel_dir=entry,
                            source_dir=entry, is_fulltext=True,
                        ))
                    continue

                name = sub.name
                if name in seen:
                    continue
                seen.add(name)

                # 检查原始数据是否有 chapters/
                chapters_dir = sub / "chapters"
                has_chapters = chapters_dir.is_dir() and any(
                    f.suffix in (".txt", ".md") for f in chapters_dir.iterdir()
                )

                # 检查独立 txt 目录
                txt_dir = TXT_BASE / name
                has_txt = txt_dir.is_dir() and any(
                    f.suffix == ".txt" for f in txt_dir.iterdir()
                )

                # 检查独立有声书目录
                audio_dir = AUDIO_BASE / name
                has_audiobook = audio_dir.is_dir() and any(
                    f.suffix == ".mp3" for f in audio_dir.iterdir()
                )

                if has_chapters or has_txt:
                    source_dir = txt_dir if has_txt else chapters_dir
                    info = self._make_novel_info(
                        name=name, novel_dir=sub,
                        source_dir=source_dir, is_fulltext=False,
                    )
                    info["hasAudiobook"] = has_audiobook
                    if has_audiobook:
                        info["audiobookChapters"] = sorted(
                            f.name for f in audio_dir.glob("ch_*.mp3")
                        )
                    novels.append(info)

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(novels, ensure_ascii=False, indent=2).encode("utf-8"))

    # ── 有声书 API ──────────────────────────────────────────────

    def _list_audiobooks(self):
        """JSON API: 列出所有有声书"""
        result = []
        if AUDIO_BASE.is_dir():
            for sub in sorted(AUDIO_BASE.iterdir()):
                if not sub.is_dir():
                    continue
                mp3_files = sorted(sub.glob("ch_*.mp3"))
                if mp3_files:
                    result.append({
                        "name": sub.name,
                        "chapterCount": len(mp3_files),
                        "size": sum(f.stat().st_size for f in mp3_files),
                    })
        self._send_json(result)

    def _list_novel_audiobook(self, path):
        """JSON API: 列出指定小说的有声章节"""
        novel_name = urllib.parse.unquote(path.lstrip("/api/audiobook/"))
        audio_dir = AUDIO_BASE / novel_name
        if not audio_dir.is_dir():
            self.send_error(404, "Not Found")
            return
        chapters = []
        for f in sorted(audio_dir.glob("ch_*.mp3")):
            chapters.append({
                "filename": f.name,
                "size": f.stat().st_size,
            })
        self._send_json({
            "name": novel_name,
            "chapters": chapters,
        })

    def _serve_audio(self, path):
        """提供 MP3 音频文件流式播放"""
        relative = urllib.parse.unquote(path.lstrip("/audio/"))
        if ".." in relative:
            self.send_error(403, "Forbidden")
            return

        parts = relative.split("/", 1)
        if len(parts) != 2:
            self.send_error(400, "Bad Request")
            return
        novel_name, filename = parts

        audio_file = AUDIO_BASE / novel_name / filename
        if audio_file.exists() and audio_file.suffix == ".mp3":
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Content-Disposition",
                             f'inline; filename="{filename}"')
            self.send_header("Content-Length", str(audio_file.stat().st_size))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            with open(audio_file, "rb") as f:
                self.wfile.write(f.read())
            return

        self.send_error(404, "Not Found")

    def _send_json(self, data):
        """发送 JSON 响应"""
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def _read_body(self) -> dict:
        """读取 POST 请求体 JSON"""
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(body)
        except json.JSONDecodeError:
            return {}

    # ── 种子库 API ──────────────────────────────────────────────

    def _list_seeds(self):
        """GET /api/seeds — 列出种子库"""
        try:
            from seed import load_index
            index = load_index()
            # 转为前端友好格式
            seeds = []
            for i, entry in enumerate(index):
                seeds.append({
                    "id": i + 1,
                    "title": entry.get("title", "未命名"),
                    "used": entry.get("used", False),
                    "created_at": entry.get("created_at", ""),
                    "content": entry.get("content", "")[:200],
                })
            self._send_json({"total": len(seeds), "seeds": seeds})
        except Exception as e:
            self._send_json({"total": 0, "seeds": [], "error": str(e)})

    def _generate_seeds(self):
        """POST /api/seeds/generate — 生成种子"""
        try:
            import seed as seed_mod
            from api import check_api_key
            check_api_key()
            from seed import GENERATE_PROMPT, RIFF_PROMPT, save_seeds_to_stash, load_index, ensure_stash
            from api import call_writer

            body = self._read_body()
            count = body.get("count", 10)
            riff = body.get("riff", None)

            ensure_stash()
            index = load_index()

            if riff:
                prompt = RIFF_PROMPT.format(idea=riff)
            else:
                prompt = GENERATE_PROMPT.format(count=count)

            result = call_writer(prompt, max_tokens=8000, temperature=1.0,
                                 system="你是一位深谙2026年中文网文市场的资深编辑/作家。...全部用中文输出。")
            new_entries = save_seeds_to_stash(result, index)
            self._send_json({"status": "ok", "new_count": len(new_entries), "output": result[:500]})
        except Exception as e:
            self._send_json({"status": "error", "error": str(e)})

    def _riff_seeds(self):
        """POST /api/seeds/riff — 基于想法发散"""
        body = self._read_body()
        idea = body.get("idea", "")
        self._generate_seeds_riff(idea)

    def _generate_seeds_riff(self, idea):
        """辅助: 基于想法生成种子"""
        try:
            from seed import ensure_stash, load_index, RIFF_PROMPT, save_seeds_to_stash
            from api import call_writer, check_api_key
            check_api_key()
            ensure_stash()
            index = load_index()
            prompt = RIFF_PROMPT.format(idea=idea)
            result = call_writer(prompt, max_tokens=8000, temperature=1.0,
                                 system="你是一位深谙中文网文的作家。全部用中文输出。")
            new_entries = save_seeds_to_stash(result, index)
            self._send_json({"status": "ok", "new_count": len(new_entries)})
        except Exception as e:
            self._send_json({"status": "error", "error": str(e)})

    def _use_seed(self):
        """POST /api/seeds/use — 选用种子写入 seed.txt"""
        body = self._read_body()
        idx = body.get("index", -1)
        try:
            from seed import load_index, save_index
            index = load_index()
            if 0 <= idx < len(index):
                seed = index[idx]
                seed["used"] = True
                save_index(index)
                # 写入 seed.txt
                seed_path = _PROJECT_ROOT / "seed.txt"
                seed_path.write_text(seed.get("content", ""), encoding="utf-8")
                self._send_json({"status": "ok", "title": seed.get("title", "")})
            else:
                self._send_json({"status": "error", "error": "索引超出范围"})
        except Exception as e:
            self._send_json({"status": "error", "error": str(e)})

    # ── 配置 API ────────────────────────────────────────────────

    def _get_config(self):
        """GET /api/config — 获取当前配置"""
        self._send_json({
            "novel_scale": getattr(config, "NOVEL_SCALE", "长篇"),
            "presets": getattr(config, "NOVEL_SCALE_PRESETS", {}),
            "custom_total_words": getattr(config, "CUSTOM_TOTAL_WORDS", None),
            "custom_chapters": getattr(config, "CUSTOM_CHAPTERS", None),
            "custom_wpc": getattr(config, "CUSTOM_WORDS_PER_CHAPTER", None),
        })

    def _save_config(self):
        """POST /api/config — 保存配置"""
        body = self._read_body()
        # 只支持运行时修改的部分，config.py 文件本身不改
        # 实际应写入 config.py，但简单实现：返回期望值让前端确认
        scale = body.get("novel_scale")
        if scale and scale in getattr(config, "NOVEL_SCALE_PRESETS", {}):
            config.NOVEL_SCALE = scale
        for key in ["CUSTOM_TOTAL_WORDS", "CUSTOM_CHAPTERS", "CUSTOM_WORDS_PER_CHAPTER"]:
            val = body.get(key.lower())
            if val is not None:
                setattr(config, key, val)
        self._send_json({"status": "ok"})

    # ── 增强模块 API ────────────────────────────────────────────

    def _get_enhancements(self):
        """GET /api/enhancements — 列出增强模块"""
        enh = getattr(config, "ENHANCEMENTS", {})
        module_info = {
            "char_card": {"label": "🎭 角色卡引擎", "desc": "为每个角色建独立人设卡，对话按角色特征生成"},
            "interact_sim": {"label": "🎪 幕间推演", "desc": "每5-10章让角色自主互动，生成支线素材"},
            "char_check": {"label": "✅ 角色一致性检查", "desc": "评审阶段验证角色行为是否脱离人设"},
            "pacing_optimizer": {"label": "📈 节奏优化", "desc": "紧张章节后自动插入透气章（日常/搞笑）"},
            "dialogue_polish": {"label": "💬 对话润色", "desc": "加口语感、打断、小动作、潜台词"},
            "anti_ai_filter": {"label": "🚫 反AI套话过滤", "desc": "禁用/限用高频AI表达（一股X感等）"},
            "flavor_inject": {"label": "🎨 趣味支线注入", "desc": "配角拌嘴、路人吐槽、内心弹幕等调味内容"},
            "world_detail_inject": {"label": "🌍 世界观渗透", "desc": "感官细节自然嵌入场景描写，避免整段说明"},
        }
        modules = {}
        for key, enabled in enh.items():
            info = module_info.get(key, {"label": key, "desc": ""})
            modules[key] = {"enabled": enabled, **info}
        self._send_json({"modules": modules})

    def _toggle_enhancement(self):
        """POST /api/enhancements/toggle — 切换增强模块"""
        body = self._read_body()
        key = body.get("key", "")
        enh = getattr(config, "ENHANCEMENTS", {})
        if key in enh:
            enh[key] = not enh[key]
            config.ENHANCEMENTS = enh
            self._send_json({"status": "ok", key: enh[key]})
        else:
            self._send_json({"status": "error", "error": f"未知模块: {key}"})

    # ── 剧情流程图 API ──────────────────────────────────────────

    def _serve_plot_flow(self):
        """GET /api/plot/flow — 生成并返回剧情流程图"""
        try:
            import importlib
            # 尝试运行 gen_plot_flow.py 生成流程图
            result = subprocess.run(
                [sys.executable, str(_PROJECT_ROOT / "gen_plot_flow.py"), "--html"],
                cwd=str(_PROJECT_ROOT), capture_output=True, text=True, timeout=120,
            )
            flow_html = _PROJECT_ROOT / "plot_flow.html"
            if flow_html.exists():
                html = flow_html.read_text(encoding="utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(html.encode("utf-8"))
            else:
                self._send_json({"error": "流程图生成失败", "log": result.stderr[:500]})
        except Exception as e:
            self._send_json({"error": str(e)})

    # ── 仪表盘 ──────────────────────────────────────────────────

    def _serve_dashboard(self):
        """提供 Web 控制台界面"""
        dashboard_path = Path(__file__).parent / "landing" / "dashboard.html"
        if dashboard_path.exists():
            html = dashboard_path.read_text(encoding="utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))
        else:
            self.send_error(404, "dashboard.html not found")

    # ── 管线 API ────────────────────────────────────────────────

    def _pipeline_state(self):
        """GET /api/pipeline/state?novel=<name> 读取管线状态"""
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        novel_name = qs.get("novel", [None])[0]

        # 查找 state.json
        novel_dir = self._find_novel_dir(novel_name) if novel_name else None
        state_file = None
        if novel_dir:
            # 尝试在 easynoval 项目根目录找 state.json
            state_file = Path(__file__).parent / "state.json"
        if not state_file or not state_file.exists():
            # 返回基础信息
            self._send_json(self._default_pipeline_state(novel_name))
            return

        try:
            data = json.loads(state_file.read_text(encoding="utf-8"))
            data["phase_order"] = ["foundation", "drafting", "revision", "export"]
            self._send_json(data)
        except Exception:
            self._send_json(self._default_pipeline_state(novel_name))

    def _default_pipeline_state(self, novel_name=None):
        return {
            "phase": "idle",
            "iteration": 0,
            "foundation_score": 0,
            "chapters_drafted": 0,
            "chapters_total": self._count_chapters(novel_name) if novel_name else 0,
            "novel_score": 0,
            "revision_cycle": 0,
            "phase_order": ["foundation", "drafting", "revision", "export"],
        }

    def _count_chapters(self, novel_name):
        txt_dir = TXT_BASE / novel_name
        if txt_dir.exists():
            return len(list(txt_dir.glob("ch_*.txt")))
        for entry in NOVEL_DIRS:
            if not entry.is_dir():
                continue
            ch_dir = entry / novel_name / "chapters"
            if ch_dir.exists():
                return len(list(ch_dir.glob("ch_*.md")))
        return 0

    def _find_novel_dir(self, novel_name):
        for entry in NOVEL_DIRS:
            if not entry.is_dir():
                continue
            nd = entry / novel_name
            if nd.is_dir():
                return nd
        return None

    def _run_pipeline(self):
        """POST /api/pipeline/run 启动管线任务"""
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b"{}"
        try:
            req = json.loads(body)
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
            return

        novel = req.get("novel", "")
        script = req.get("script", "")
        phase = req.get("phase", "")

        if not script:
            self._send_json({"error": "no script specified"})
            return

        task_id = str(uuid.uuid4())[:8]
        cwd = Path(__file__).parent  # easynoval 项目根目录

        with _tasks_lock:
            _tasks[task_id] = {
                "id": task_id,
                "novel": novel,
                "phase": phase,
                "script": script,
                "status": "running",
                "started_at": time.time(),
                "logs": [],
                "exit_code": None,
                "error": None,
            }

        t = threading.Thread(target=_run_script_task, args=(task_id, script, cwd), daemon=True)
        t.start()

        self._send_json({"task_id": task_id, "status": "running"})

    def _get_task(self, path):
        """GET /api/pipeline/task/<id> 查询任务状态"""
        task_id = path.rstrip("/").split("/")[-1]
        with _tasks_lock:
            task = _tasks.get(task_id)
        if not task:
            self._send_json({"status": "not_found"})
            return
        self._send_json(task)

    # ── 章节 API ────────────────────────────────────────────────

    def _list_chapters(self, path):
        """GET /api/chapters/<novel> 列出章节"""
        novel_name = urllib.parse.unquote(path.lstrip("/api/chapters/"))

        # 优先从独立 txt 目录读取
        txt_dir = TXT_BASE / novel_name
        if txt_dir.is_dir():
            files = sorted(txt_dir.glob("ch_*.txt"))
            chapters = [{"filename": f.name, "size": f.stat().st_size} for f in files]
            if chapters:
                self._send_json({"name": novel_name, "chapters": chapters})
                return

        # 回退到原始数据的 chapters/
        novel_dir = self._find_novel_dir(novel_name)
        if novel_dir:
            ch_dir = novel_dir / "chapters"
            if ch_dir.is_dir():
                files = sorted(ch_dir.glob("ch_*.md"))
                chapters = [{"filename": f.name, "size": f.stat().st_size} for f in files]
                self._send_json({"name": novel_name, "chapters": chapters})
                return

        self._send_json({"name": novel_name, "chapters": []})

    def _get_chapter(self, path):
        """GET /api/chapter/<novel>/<filename> 获取章节内容"""
        relative = urllib.parse.unquote(path.lstrip("/api/chapter/"))
        if ".." in relative:
            self.send_error(403, "Forbidden")
            return
        parts = relative.split("/", 1)
        if len(parts) != 2:
            self.send_error(400, "Bad Request")
            return
        novel_name, filename = parts

        # 尝试多种路径和扩展名
        candidates = []
        # 独立 txt 目录
        candidates.append(TXT_BASE / novel_name / filename)
        if not filename.endswith(('.txt', '.md')):
            candidates.append(TXT_BASE / novel_name / (filename + '.txt'))
            candidates.append(TXT_BASE / novel_name / (filename + '.md'))
        # 原始数据 chapters/
        novel_dir = self._find_novel_dir(novel_name)
        if novel_dir:
            ch_dir = novel_dir / "chapters"
            candidates.append(ch_dir / filename)
            if not filename.endswith(('.txt', '.md')):
                candidates.append(ch_dir / (filename + '.md'))
                candidates.append(ch_dir / (filename + '.txt'))
        # 项目根目录 chapters/
        proj_ch = _PROJECT_ROOT / "chapters"
        candidates.append(proj_ch / filename)
        if not filename.endswith(('.txt', '.md')):
            candidates.append(proj_ch / (filename + '.md'))

        for fp in candidates:
            if fp.exists():
                content = fp.read_text(encoding="utf-8", errors="replace")
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(content.encode("utf-8"))
                return

        self._send_json({"error": "file not found"})

    def _make_novel_info(self, name, novel_dir, source_dir, is_fulltext):
        """构造小说信息字典"""
        # 读取简介：从 seed.txt（中文简介）或 outline.md
        description = ""
        # 优先从 easynoval 项目的 seed.txt 读取中文简介
        seed_candidates = [
            novel_dir / ".." / ".." / "seed.txt",  # E:/my-novel/../easynoval/seed.txt → 不对
            Path(__file__).parent / "seed.txt",       # E:/study/easynoval/seed.txt
            novel_dir / "seed.txt",
        ]
        if is_fulltext:
            seed_candidates.insert(0, source_dir / f"{name}.txt")
        for desc_file in seed_candidates:
            desc_file = desc_file.resolve()
            if desc_file.exists():
                text = desc_file.read_text(encoding="utf-8", errors="ignore").strip()
                lines = text.split("\n")
                desc_lines = [l for l in lines if l.strip() and not l.startswith("#") and not l.startswith("=")]
                description = "\n".join(desc_lines[:5])[:500]
                if description:
                    break

        if is_fulltext:
            # 单个 txt 文件模式
            target = source_dir / f"{name}.txt"
            if not target.exists():
                # 尝试找全集.txt
                candidates = list(source_dir.glob("*.txt"))
                target = candidates[0] if candidates else None
            size = target.stat().st_size if target and target.exists() else 0
            return {
                "name": name,
                "description": description,
                "chapterCount": 1,
                "size": size,
                "type": "fulltext",
                "filename": target.name if target else f"{name}.txt",
            }
        else:
            # 分章模式：统计 .txt 文件数（排除 全集.txt）
            txt_files = sorted(f for f in source_dir.glob("*.txt") if f.name != "全集.txt")
            total_size = sum(f.stat().st_size for f in txt_files)

            # 从第一章内容提取简介（如果没有 seed.txt）
            if not description and txt_files:
                first_ch = txt_files[0].read_text(encoding="utf-8", errors="ignore").strip()
                desc_lines = [l for l in first_ch.split("\n")[:8] if l.strip() and not l.startswith("#")]
                description = "\n".join(desc_lines[:3])[:300]

            # 计算相对路径用于下载 — 指向 txt/ 子目录
            # source_dir 可能是 E:/my-novel/规则怪谈：地铁12号线/txt
            # filename 应为 规则怪谈：地铁12号线/txt（相对于 novel 仓库根目录）
            rel_to = source_dir.parent.parent  # E:/my-novel/
            try:
                rel_path = str(source_dir.relative_to(rel_to)).replace("\\", "/")
            except ValueError:
                rel_path = source_dir.name

            return {
                "name": name,
                "description": description,
                "chapterCount": len(txt_files),
                "size": total_size,
                "type": "folder",
                "filename": rel_path,
            }

    def _download_file(self, path):
        """下载小说文件（ZIP 压缩文件夹 或 单个 txt）"""
        filepath = urllib.parse.unquote(path.lstrip("/download/"))
        # 安全检查：禁止路径穿越
        if ".." in filepath or filepath.startswith("/"):
            self.send_error(403, "Forbidden")
            return

        # 查找文件 — 遍历所有可能的基础路径
        search_bases = []
        for entry in NOVEL_DIRS:
            if not entry.exists():
                continue
            if entry.is_dir():
                search_bases.append(entry)
                # 也搜索子目录（小说目录本身）
                for sub in entry.iterdir():
                    if sub.is_dir():
                        for txt_sub in [sub / "txt", sub / "chapters"]:
                            if txt_sub.is_dir():
                                search_bases.append(txt_sub)
            else:
                search_bases.append(entry.parent)

        for base in search_bases:
            target = base / filepath
            if target.exists():
                if target.is_dir():
                    # 打包文件夹为 ZIP（递归搜索子目录中的 .txt 文件）
                    import io
                    import zipfile
                    buf = io.BytesIO()
                    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                        for tf in sorted(f for f in target.rglob("*.txt") if f.name != "全集.txt"):
                            # 相对于 target 的路径
                            arcname = str(tf.relative_to(target))
                            zf.write(tf, arcname)
                    buf.seek(0)
                    self.send_response(200)
                    self.send_header("Content-Type", "application/zip")
                    self.send_header("Content-Disposition", f'attachment; filename="{target.name}.zip"')
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(buf.getvalue())
                    return
                else:
                    # 单个文件
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Disposition", f'attachment; filename="{target.name}"')
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    with open(target, "rb") as f:
                        self.wfile.write(f.read())
                    return

        # 如果没找到，尝试找 txt/ 子目录
        for base in search_bases:
            txt_sub = base / "txt"
            if txt_sub.is_dir():
                target = txt_sub / filepath
                if target.exists():
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Disposition", f'attachment; filename="{target.name}"')
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    with open(target, "rb") as f:
                        self.wfile.write(f.read())
                    return

        self.send_error(404, "Not Found")

    def _serve_help_page(self):
        """返回使用说明页面"""
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>EasyReader WiFi 导入</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {{ font-family: sans-serif; max-width: 600px; margin: 40px auto; padding: 0 16px; }}
code {{ background: #f0f0f0; padding: 2px 6px; border-radius: 3px; }}
</style>
</head>
<body>
<h2>📖 EasyReader 小说服务器</h2>
<p>服务器运行中 ✅</p>
<p>在手机上打开 EasyReader → <strong>WiFi 导入</strong> → 输入以下地址：</p>
<p><code>http://{self._get_local_ip()}:{PORT}</code></p>
<hr>
<p>API 接口：</p>
<ul>
<li><a href="/api/novels">/api/novels</a> — 查看小说列表</li>
<li><a href="/api/audiobooks">/api/audiobooks</a> — 查看有声书列表</li>
</ul>
</body>
</html>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def _get_local_ip(self):
        """获取本机局域网 IP"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def log_message(self, format, *args):
        """精简日志输出"""
        try:
            if len(args) >= 3:
                sys.stderr.write(f"[EasyReader] {args[0]} {args[1]} {args[2]}\n")
            elif len(args) >= 1:
                sys.stderr.write(f"[EasyReader] {args[0]}\n")
        except Exception:
            pass


if __name__ == "__main__":
    ip = "0.0.0.0"
    host = socket.gethostbyname(socket.gethostname())
    print(f"""
╔══════════════════════════════════════════╗
║      EasyReader WiFi 导入 & 控制台       ║
║──────────────────────────────────────────║
║  📖 小说服务器: http://{host}:{PORT}       ║
║  🖥️  Web 控制台: http://localhost:{PORT}   ║
║  手机导入: 打开 EasyReader → WiFi 导入    ║
╚══════════════════════════════════════════╝
    """)
    server = HTTPServer((ip, PORT), NovelAPIHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务器已停止")
        server.server_close()
