"""
Agent: UI Assembler (UI 拼接)
==============================
Phase 2b — 根据设计数据，生成 HTML 页面文件。
"""

from __future__ import annotations

import os
from models import CodeArtifact, WorkflowState
from agents.base_agent import BaseAgent
import config


class UIAssemblerAgent(BaseAgent):
    name = "UI Assembler"
    role = "前端 UI 技术美术"
    icon = "🧩"

    @property
    def system_prompt(self) -> str:
        return (
            "你是一位前端 UI 技术美术专家，擅长将 UI 设计稿转化为精美的 HTML 页面。\n"
            "请根据提供的 UI 组件列表（JSON），生成完整的 HTML 文件。\n"
            "要求：\n"
            "- 使用语义化 HTML5 标签\n"
            "- 内联 CSS 样式（写在 <style> 标签中，保持简洁）\n"
            "- 游戏风格的暗色主题 UI（使用渐变和阴影营造氛围）\n"
            "- 响应式布局\n"
            "- 在底部通过 <script src='game.js'></script> 引入交互脚本\n"
            "- 包含简单的弹窗 (modal) 容器结构\n"
            "- CSS 保持精简，避免过度装饰\n"
            "- 必须包含完整的 <body> 和 </html> 结束标签\n"
            "请只输出完整的 HTML 内容，以 <!DOCTYPE html> 开头，以 </html> 结尾。"
        )

    def execute(self, state: WorkflowState) -> WorkflowState:
        self.log_header()
        design = state.design
        self.log(f"接收到 {len(design.components)} 个 UI 组件")

        # 构建用户提示
        components_desc = "\n".join(
            f"- {c.name} ({c.type}): pos=({c.position}), size=({c.size}), props={c.properties}"
            for c in design.components
        )

        self.log("正在生成 HTML 页面模板...")
        html_content = self.llm_client.chat(
            system_prompt=self.system_prompt,
            user_prompt=f"请为以下 UI 组件生成精简的 HTML 页面（CSS 简洁，必须包含完整 body 和 script 标签）：\n\n{components_desc}",
            max_tokens=6000,
        )

        # 清理 Markdown 代码块标记
        html_content = self._clean_html(html_content)

        # 保存文件
        output_path = os.path.join(config.OUTPUT_DIR, "index.html")
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        self.log(f"HTML 页面已保存: {output_path}")

        # 记录产物
        artifact = CodeArtifact(
            filename="index.html",
            language="html",
            content=html_content,
            agent=self.name,
        )
        state.prefab_content = html_content
        state.all_artifacts.append(artifact)
        state.phase = "ui_assembly_done"
        return state

    @staticmethod
    def _clean_html(html: str) -> str:
        """去除 LLM 输出中可能包含的 Markdown 代码块标记"""
        import re
        match = re.search(r'```(?:html)?\s*\n(.*?)```', html, re.DOTALL)
        if match:
            return match.group(1).strip()
        return html.strip()
