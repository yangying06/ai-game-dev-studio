"""
AI Game Dev Studio - Agent 基类
================================
所有 Agent 的公共抽象基类，定义统一接口和日志格式。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from llm_client import LLMClient
    from models import WorkflowState


class BaseAgent(ABC):
    """Agent 抽象基类"""

    # 子类需定义的属性
    name: str = "BaseAgent"
    role: str = "基础角色"
    icon: str = "🤖"

    def __init__(self, llm_client: "LLMClient"):
        self.llm_client = llm_client

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Agent 的系统提示词，定义其角色和行为规范"""
        ...

    @abstractmethod
    def execute(self, state: "WorkflowState") -> "WorkflowState":
        """
        执行 Agent 的核心任务。

        Args:
            state: 当前工作流状态

        Returns:
            更新后的工作流状态
        """
        ...

    def log(self, message: str) -> None:
        """统一格式化日志输出，同时广播到 EventBus"""
        print(f"  [{self.icon} {self.name}] {message}")
        try:
            from event_bus import EventBus
            EventBus().agent_log(self.name, message)
        except Exception:
            pass

    def log_header(self) -> None:
        """打印 Agent 启动标题，同时通知 EventBus"""
        print(f"\n  {'─' * 50}")
        print(f"  {self.icon}  {self.name} ({self.role}) 开始工作...")
        print(f"  {'─' * 50}")
        try:
            from event_bus import EventBus
            EventBus().agent_start(self.name)
        except Exception:
            pass
