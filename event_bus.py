"""
Event Bus — 全局事件总线 (线程安全 Singleton)
===============================================
用于 Agent 向 Dashboard 推送实时状态和日志。
所有 Agent 通过此总线广播事件，Dashboard 通过 SSE 订阅实时消费。
"""

from __future__ import annotations

import queue
import threading
import time
from typing import Any


class EventBus:
    """线程安全的全局事件总线"""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                obj = super().__new__(cls)
                obj._initialized = False
                cls._instance = obj
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._data_lock = threading.Lock()
        self.agents: dict[str, dict[str, Any]] = {}
        self.workflow_phase = "idle"
        self.workflow_status = "idle"  # idle | running | done | error
        self.theme = ""
        self.start_time: float | None = None
        self.logs: list[dict] = []
        self.retry_count = 0
        self.artifacts: list[dict] = []
        self._subscribers: list[queue.Queue] = []

    # ── 重置 ──────────────────────────────────────────────────

    def reset(self):
        with self._data_lock:
            for name in self.agents:
                self.agents[name]["status"] = "waiting"
                self.agents[name]["logs"] = []
                self.agents[name]["progress"] = 0
            self.workflow_phase = "idle"
            self.workflow_status = "idle"
            self.logs = []
            self.retry_count = 0
            self.artifacts = []
            self.start_time = None

    # ── Agent 注册 & 状态 ─────────────────────────────────────

    def register_agent(self, name: str, icon: str, role: str, phase: int):
        with self._data_lock:
            self.agents[name] = {
                "name": name,
                "icon": icon,
                "role": role,
                "phase": phase,
                "status": "waiting",
                "logs": [],
                "progress": 0,
            }

    def agent_start(self, name: str):
        with self._data_lock:
            if name in self.agents:
                self.agents[name]["status"] = "working"
                self.agents[name]["progress"] = 50
        self._emit({"type": "agent_start", "agent": name})

    def agent_log(self, name: str, message: str):
        ts = time.strftime("%H:%M:%S")
        icon = ""
        with self._data_lock:
            if name in self.agents:
                entry = {"time": ts, "msg": message}
                self.agents[name]["logs"].append(entry)
                icon = self.agents[name].get("icon", "")
            self.logs.append({"time": ts, "agent": name, "icon": icon, "msg": message})
        self._emit({"type": "log", "agent": name, "icon": icon, "time": ts, "msg": message})

    def agent_done(self, name: str):
        with self._data_lock:
            if name in self.agents:
                self.agents[name]["status"] = "done"
                self.agents[name]["progress"] = 100
        self._emit({"type": "agent_done", "agent": name})

    def agent_error(self, name: str, error: str):
        with self._data_lock:
            if name in self.agents:
                self.agents[name]["status"] = "error"
        self._emit({"type": "agent_error", "agent": name, "error": error})

    # ── 工作流级事件 ──────────────────────────────────────────

    def set_phase(self, phase: str, label: str = ""):
        with self._data_lock:
            self.workflow_phase = phase
        self._emit({"type": "phase", "phase": phase, "label": label})

    def set_workflow_status(self, status: str):
        with self._data_lock:
            self.workflow_status = status
        self._emit({"type": "workflow_status", "status": status})

    def set_retry(self, count: int):
        with self._data_lock:
            self.retry_count = count
        self._emit({"type": "retry", "count": count})

    def add_artifact(self, filename: str, language: str, agent: str):
        with self._data_lock:
            self.artifacts.append({"filename": filename, "language": language, "agent": agent})
        self._emit({"type": "artifact", "filename": filename})

    # ── SSE 订阅机制 ──────────────────────────────────────────

    def subscribe(self) -> queue.Queue:
        q: queue.Queue = queue.Queue()
        self._subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue):
        try:
            self._subscribers.remove(q)
        except ValueError:
            pass

    def _emit(self, event: dict):
        dead = []
        for q in self._subscribers:
            try:
                q.put_nowait(event)
            except Exception:
                dead.append(q)
        for q in dead:
            try:
                self._subscribers.remove(q)
            except ValueError:
                pass

    # ── 全量状态快照 ──────────────────────────────────────────

    def get_state(self) -> dict:
        with self._data_lock:
            return {
                "theme": self.theme,
                "phase": self.workflow_phase,
                "status": self.workflow_status,
                "agents": {k: dict(v) for k, v in self.agents.items()},
                "logs": list(self.logs[-300:]),
                "elapsed": round(time.time() - self.start_time, 1) if self.start_time else 0,
                "retry_count": self.retry_count,
                "artifacts": list(self.artifacts),
            }
