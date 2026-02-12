"""
Agent: Planner (策划)
=====================
Phase 1 — 接收主题，生成 PRD，写入 Notion，等待人工审批。
"""

from __future__ import annotations

import re
from models import PRDDocument, WorkflowState
from tools.notion_tool import NotionTool
from agents.base_agent import BaseAgent
from llm_client import LLMClient
import config


class PlannerAgent(BaseAgent):
    name = "Planner"
    role = "游戏策划"
    icon = "🎯"

    def __init__(self, llm_client: LLMClient, notion_tool: NotionTool):
        super().__init__(llm_client)
        self.notion_tool = notion_tool

    @property
    def system_prompt(self) -> str:
        return (
            "你是一位资深游戏策划师，擅长撰写清晰、完整的产品需求文档 (PRD)。\n"
            "你需要根据给定的游戏主题，生成一份详细的中文 PRD，包含以下章节：\n"
            "1. 概述（游戏定位、目标用户）\n"
            "2. 核心玩法（详细的玩法机制描述）\n"
            "3. 功能列表（以编号列出所有功能模块）\n"
            "4. 用户故事（以「作为玩家，我希望…」格式）\n"
            "5. 验收标准（可量化的技术和体验指标）\n"
            "请使用 Markdown 格式输出，确保内容专业、逻辑清晰。"
        )

    def execute(self, state: WorkflowState) -> WorkflowState:
        self.log_header()
        theme = state.theme
        self.log(f"收到游戏主题: 「{theme}」")

        # 生成 PRD
        self.log("正在调用 LLM 生成 PRD...")
        prd_text = self.llm_client.chat(
            system_prompt=self.system_prompt,
            user_prompt=f"请为以下游戏主题生成完整的 PRD 文档：\n主题：{theme}",
            theme=theme,
        )

        prd = self._parse_prd(theme, prd_text)
        state.prd = prd

        # 写入 Notion
        self.log("正在将 PRD 写入 Notion...")
        self.notion_tool.write_prd(config.NOTION_PAGE_ID, prd)

        # ── 人机交互循环 ──────────────────────────────────────
        self.log("PRD 已写入 Notion，等待审阅...")
        print("\n" + "=" * 60)
        print("  📋 PRD 文档预览:")
        print("=" * 60)
        # 打印精简预览
        self._print_prd_preview(prd)
        print("=" * 60)

        while True:
            # Dashboard 模式: 自动审批
            if getattr(self, 'auto_approve', False):
                self.log("Dashboard 模式: 自动审批 PRD ✓")
                user_input = "approved"
            else:
                print("\n  请在 Notion 中审阅 PRD 文档后，在此处输入操作:")
                print("  ✅ 输入 'approved' 或 'y' — 确认通过，进入下一阶段")
                print("  ✏️  输入其他内容 — 作为修改意见，Planner 将修订 PRD")
                user_input = input("\n  >>> ").strip()

            if user_input.lower() in ("approved", "y", "yes"):
                self.log("PRD 已获批准 ✓")
                break
            else:
                self.log(f"收到修改意见: {user_input}")
                self.log("正在根据反馈修订 PRD...")
                prd_text = self.llm_client.chat(
                    system_prompt=self.system_prompt,
                    user_prompt=(
                        f"请根据以下修改意见修订 PRD：\n"
                        f"修改意见：{user_input}\n\n"
                        f"原 PRD：\n{prd.raw_text}"
                    ),
                    theme=theme,
                )
                prd = self._parse_prd(theme, prd_text)
                state.prd = prd
                self.notion_tool.write_prd(config.NOTION_PAGE_ID, prd)
                self.log("修订后的 PRD 已更新到 Notion ✓")
                self._print_prd_preview(prd)

        state.phase = "planning_done"
        return state

    def _parse_prd(self, theme: str, raw_text: str) -> PRDDocument:
        """从 LLM 输出文本中解析 PRD 结构"""
        features = re.findall(r'^\d+\.\s+(.+)$', raw_text, re.MULTILINE)
        user_stories = re.findall(r'作为玩家[，,](.+?)$', raw_text, re.MULTILINE)
        user_stories = [f"作为玩家，{s.strip()}" for s in user_stories]
        acceptance = re.findall(r'[-•]\s*(.*?(?:<|≤|>|≥|支持|确保|所有).*?)$', raw_text, re.MULTILINE)

        # 提取概述和核心玩法段落
        overview = ""
        core_gameplay = ""
        sections = re.split(r'^##\s+\d*\.?\s*', raw_text, flags=re.MULTILINE)
        for section in sections:
            lower = section.lower()
            if "概述" in lower[:10]:
                overview = section.split("\n", 1)[-1].strip() if "\n" in section else ""
            elif "核心玩法" in lower[:10] or "玩法" in lower[:10]:
                core_gameplay = section.split("\n", 1)[-1].strip() if "\n" in section else ""

        title_match = re.search(r'^#\s+(.+)$', raw_text, re.MULTILINE)
        title = title_match.group(1) if title_match else f"{theme} — 游戏需求文档"

        return PRDDocument(
            title=title,
            theme=theme,
            overview=overview,
            core_gameplay=core_gameplay,
            features=features or ["主界面", "战斗系统", "角色系统", "商城系统", "设置页面"],
            user_stories=user_stories or ["作为玩家，我希望获得沉浸式的游戏体验"],
            acceptance_criteria=acceptance or ["UI 加载时间 < 3 秒", "支持多分辨率适配"],
            raw_text=raw_text,
        )

    @staticmethod
    def _print_prd_preview(prd: PRDDocument) -> None:
        """在控制台打印 PRD 精简预览"""
        print(f"\n  📌 标题: {prd.title}")
        print(f"  🎮 主题: {prd.theme}")
        if prd.features:
            print(f"  📦 功能模块 ({len(prd.features)}):")
            for f in prd.features[:6]:
                print(f"     • {f}")
        if prd.user_stories:
            print(f"  👤 用户故事 ({len(prd.user_stories)}):")
            for s in prd.user_stories[:4]:
                print(f"     • {s}")
        print()
