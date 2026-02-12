"""
AI Game Dev Studio — 可视化 Dashboard 服务器
=============================================
启动一个本地 HTTP 服务器，提供实时可视化工作流仪表板。

使用方式:
  python dashboard.py                     # 打开仪表板，手动输入主题
  python dashboard.py --theme "太空塔防"   # 打开仪表板并自动启动
  python dashboard.py --port 8050         # 指定端口
"""

from __future__ import annotations

import argparse
import http.server
import json
import os
import queue
import sys
import threading
import time
import webbrowser
from socketserver import ThreadingMixIn

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from event_bus import EventBus

# ── 静态文件路径 ──────────────────────────────────────────────
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
DASHBOARD_HTML_PATH = os.path.join(STATIC_DIR, "dashboard.html")

# 全局变量: 自动启动的主题
_auto_theme = None


class DashboardHandler(http.server.BaseHTTPRequestHandler):
    """HTTP 请求处理器 — 提供 Dashboard 页面、SSE 事件流和 API"""

    def do_GET(self):
        if self.path == "/":
            self._serve_dashboard()
        elif self.path == "/events":
            self._serve_sse()
        elif self.path == "/api/status":
            self._serve_status()
        elif self.path == "/api/auto-theme":
            self._serve_auto_theme()
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/api/start":
            self._handle_start()
        else:
            self.send_error(404)

    # ── 页面 ──────────────────────────────────────────────────

    def _serve_dashboard(self):
        try:
            with open(DASHBOARD_HTML_PATH, "r", encoding="utf-8") as f:
                html = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))
        except FileNotFoundError:
            self.send_error(500, "dashboard.html not found")

    # ── SSE ───────────────────────────────────────────────────

    def _serve_sse(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()

        bus = EventBus()
        q = bus.subscribe()

        try:
            while True:
                try:
                    event = q.get(timeout=2)
                    data = json.dumps(event, ensure_ascii=False)
                    self.wfile.write(f"data: {data}\n\n".encode("utf-8"))
                    self.wfile.flush()
                except queue.Empty:
                    # 心跳保活
                    self.wfile.write(b": heartbeat\n\n")
                    self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            bus.unsubscribe(q)

    # ── API ───────────────────────────────────────────────────

    def _serve_status(self):
        bus = EventBus()
        state = bus.get_state()
        self._json_response(state)

    def _serve_auto_theme(self):
        """返回自动启动的主题（如果有）"""
        self._json_response({"theme": _auto_theme})

    def _handle_start(self):
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len) if content_len else b""
        data = json.loads(body) if body else {}
        theme = data.get("theme", "太空塔防")

        # 在后台线程启动工作流
        t = threading.Thread(target=_run_workflow, args=(theme,), daemon=True)
        t.start()

        self._json_response({"status": "started", "theme": theme})

    # ── 工具方法 ──────────────────────────────────────────────

    def _json_response(self, data: dict, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        """静默 HTTP 请求日志"""
        pass


class ThreadedHTTPServer(ThreadingMixIn, http.server.HTTPServer):
    """多线程 HTTP 服务器"""
    daemon_threads = True
    allow_reuse_address = True


# ── 工作流执行 ────────────────────────────────────────────────

def _run_workflow(theme: str):
    """在后台线程中执行完整工作流"""
    bus = EventBus()
    bus.reset()
    bus.theme = theme
    bus.start_time = time.time()
    bus.set_workflow_status("running")

    try:
        from orchestrator import Orchestrator

        orch = Orchestrator(auto_approve=True)
        state = orch.run(theme)

        # 记录产物
        for art in state.all_artifacts:
            bus.add_artifact(art.filename, art.language, art.agent)

        if state.phase == "published":
            bus.set_workflow_status("done")
        else:
            bus.set_workflow_status(state.phase)

    except Exception as e:
        bus.set_workflow_status("error")
        bus.agent_log("System", f"❌ 工作流异常: {e}")
        import traceback
        traceback.print_exc()


# ── 入口 ──────────────────────────────────────────────────────

def main():
    global _auto_theme

    parser = argparse.ArgumentParser(description="AI Game Dev Studio — Dashboard")
    parser.add_argument("--theme", "-t", type=str, default=None, help="自动启动的游戏主题")
    parser.add_argument("--port", "-p", type=int, default=8050, help="HTTP 服务器端口 (默认 8050)")
    args = parser.parse_args()

    port = args.port
    _auto_theme = args.theme

    # 启动 HTTP 服务器
    server = ThreadedHTTPServer(("", port), DashboardHandler)

    print()
    print("╔══════════════════════════════════════════════════╗")
    print("║  🎮 AI Game Dev Studio — Dashboard              ║")
    print("╠══════════════════════════════════════════════════╣")
    print(f"║  🌐 地址: http://localhost:{port}".ljust(51) + "║")
    if _auto_theme:
        print(f"║  🎯 主题: {_auto_theme}".ljust(49) + "║")
    print("║  📌 按 Ctrl+C 停止服务器                        ║")
    print("╚══════════════════════════════════════════════════╝")
    print()

    # 打开浏览器
    webbrowser.open(f"http://localhost:{port}")

    # 如果指定了主题，延迟 1.5 秒自动启动（等浏览器加载）
    if _auto_theme:
        def auto_start():
            time.sleep(1.5)
            _run_workflow(_auto_theme)
        threading.Thread(target=auto_start, daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  👋 Dashboard 服务器已停止。")
        server.shutdown()


if __name__ == "__main__":
    main()
