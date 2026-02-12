"""
AI Game Dev Studio - Orchestrator (核心编排器)
================================================
负责串联 7 个 Agent，管理工作流状态流转、循环控制和阶段划分。

工作流：
  Phase 1: Planning     → Planner (含人工审批)
  Phase 2: Design       → Designer → UI Assembler
  Phase 3: Development  → Frontend Dev + Backend Dev (顺序执行)
  Phase 4: Testing      → Tester ↔ Dev (循环, max_retries=3)
  Phase 5: Deployment   → Publisher
"""

from __future__ import annotations

import time

from models import WorkflowState
from llm_client import LLMClient
from tools.notion_tool import NotionTool
from event_bus import EventBus
from agents.planner import PlannerAgent
from agents.designer import DesignerAgent
from agents.ui_assembler import UIAssemblerAgent
from agents.frontend_dev import FrontendDevAgent
from agents.backend_dev import BackendDevAgent
from agents.tester import TesterAgent
from agents.publisher import PublisherAgent
import config


class Orchestrator:
    """
    工作流编排器 — 管理 Agent 执行顺序和状态流转。
    """

    def __init__(self, auto_approve: bool = False):
        # 初始化事件总线
        self.bus = EventBus()

        # 初始化 LLM 客户端和工具
        self.llm = LLMClient()
        self.notion = NotionTool()

        # 初始化所有 Agent
        self.planner = PlannerAgent(self.llm, self.notion)
        self.planner.auto_approve = auto_approve
        self.designer = DesignerAgent(self.llm)
        self.ui_assembler = UIAssemblerAgent(self.llm)
        self.frontend_dev = FrontendDevAgent(self.llm)
        self.backend_dev = BackendDevAgent(self.llm)
        self.tester = TesterAgent(self.llm)
        self.publisher = PublisherAgent(self.llm)

        # 注册所有 Agent 到事件总线
        self.bus.register_agent("Planner", "🎯", "游戏策划", phase=1)
        self.bus.register_agent("Designer", "🎨", "UI 设计师", phase=2)
        self.bus.register_agent("UI Assembler", "🧩", "前端 UI 技术美术", phase=2)
        self.bus.register_agent("Frontend Dev", "🖥️", "前端开发工程师", phase=3)
        self.bus.register_agent("Backend Dev", "⚙️", "游戏服务端开发", phase=3)
        self.bus.register_agent("Tester", "🔍", "QA 测试工程师", phase=4)
        self.bus.register_agent("Publisher", "🚀", "游戏发行经理", phase=5)

    def run(self, theme: str) -> WorkflowState:
        """
        执行完整的游戏开发工作流。

        Args:
            theme: 用户输入的游戏主题

        Returns:
            最终的工作流状态
        """
        # 初始化状态
        state = WorkflowState(theme=theme, phase="init")
        start_time = time.time()

        try:
            # ── Phase 1: Planning ─────────────────────────────
            self._print_phase("Phase 1: Planning (策划)", "📋")
            self.bus.set_phase("phase1", "策划")
            state = self.planner.execute(state)
            self.bus.agent_done("Planner")

            # ── Phase 2: Design & Assets ──────────────────────
            self._print_phase("Phase 2: Design & Assets (设计)", "🎨")
            self.bus.set_phase("phase2", "设计")
            state = self.designer.execute(state)
            self.bus.agent_done("Designer")
            state = self.ui_assembler.execute(state)
            self.bus.agent_done("UI Assembler")

            # ── Phase 3: Development ──────────────────────────
            self._print_phase("Phase 3: Development (开发)", "💻")
            self.bus.set_phase("phase3", "开发")
            print("  ℹ️  前端和后端开发并行启动...")
            state = self.frontend_dev.execute(state)
            self.bus.agent_done("Frontend Dev")
            state = self.backend_dev.execute(state)
            self.bus.agent_done("Backend Dev")
            state.phase = "development_done"

            # ── Phase 4: Integration & Testing (Loop) ─────────
            self._print_phase("Phase 4: Integration & Testing (测试)", "🔍")
            self.bus.set_phase("phase4", "测试")
            state = self._testing_loop(state)

            # ── Phase 5: Deployment ───────────────────────────
            self._print_phase("Phase 5: Deployment (发布)", "🚀")
            self.bus.set_phase("phase5", "发布")
            state = self.publisher.execute(state)
            self.bus.agent_done("Publisher")

        except KeyboardInterrupt:
            print("\n\n  ⚠️  用户中断，工作流已停止。")
            state.phase = "interrupted"
            self.bus.set_workflow_status("error")
        except Exception as e:
            print(f"\n\n  ❌ 工作流执行异常: {e}")
            state.phase = "error"
            self.bus.set_workflow_status("error")
            import traceback
            traceback.print_exc()

        # ── 最终统计 ──────────────────────────────────────────
        elapsed = time.time() - start_time
        print()
        print("╔" + "═" * 58 + "╗")
        print("║" + "📊  工作流执行报告".center(49) + "║")
        print("╠" + "═" * 58 + "╣")
        print("║" + f"  🎮 主题: {theme}".ljust(53) + "║")
        print("║" + f"  📌 最终状态: {state.phase}".ljust(51) + "║")
        print("║" + f"  ⏱️  总耗时: {elapsed:.1f} 秒".ljust(52) + "║")
        print("║" + f"  📄 产物数量: {len(state.all_artifacts)} 个".ljust(52) + "║")
        print("║" + f"  🔄 测试重试: {state.retry_count} 次".ljust(52) + "║")
        mock_info = "Mock" if config.MOCK_LLM else "Real API"
        print("║" + f"  🤖 LLM 模式: {mock_info}".ljust(52) + "║")
        print("╚" + "═" * 58 + "╝")

        self.bus.set_workflow_status("done" if state.phase == "published" else state.phase)
        self.bus.set_phase("complete", "完成")
        return state

    def _testing_loop(self, state: WorkflowState) -> WorkflowState:
        """
        测试循环 — Tester 发现问题后触发代码重写，最多 max_retries 次。
        """
        max_retries = config.MAX_TEST_RETRIES

        for attempt in range(max_retries + 1):
            # 执行测试
            state = self.tester.execute(state)
            self.bus.agent_done("Tester")

            if state.test_report and state.test_report.passed:
                print(f"\n  ✅ 测试通过! (第 {attempt + 1} 轮)")
                state.phase = "testing_passed"
                return state

            if attempt < max_retries:
                state.retry_count = attempt + 1
                self.bus.set_retry(state.retry_count)
                print(f"\n  🔄 测试未通过，触发第 {state.retry_count} 次代码修复...")
                print(f"  {'─' * 40}")

                # 重新触发前后端开发（传入 bug 报告）
                state = self.frontend_dev.execute(state)
                self.bus.agent_done("Frontend Dev")
                state = self.backend_dev.execute(state)
                self.bus.agent_done("Backend Dev")
            else:
                print(f"\n  ⚠️  已达最大重试次数 ({max_retries})，强制进入发布阶段。")
                state.phase = "testing_forced_pass"

        return state

    @staticmethod
    def _print_phase(title: str, icon: str) -> None:
        """打印阶段分隔标题"""
        print()
        print(f"\n{'█' * 60}")
        print(f"█  {icon}  {title}")
        print(f"{'█' * 60}")
