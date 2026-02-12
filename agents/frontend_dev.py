"""
Agent: Frontend Dev (前端开发)
================================
Phase 3a — 根据 PRD 和 UI 结构编写 JavaScript 前端交互脚本。
"""

from __future__ import annotations

import os
from models import CodeArtifact, WorkflowState
from agents.base_agent import BaseAgent
import config


class FrontendDevAgent(BaseAgent):
    name = "Frontend Dev"
    role = "前端开发工程师"
    icon = "🖥️"

    @property
    def system_prompt(self) -> str:
        return (
            "你是一位资深的前端开发工程师。\n"
            "你需要根据 PRD 需求文档和 UI 组件结构，编写 JavaScript 脚本来处理 UI 交互逻辑。\n"
            "代码要求：\n"
            "- 使用原生 JavaScript (Vanilla JS)，无需任何框架\n"
            "- 实现 UI 事件绑定、数据展示、弹窗交互\n"
            "- 通过 fetch API 与后端通信\n"
            "- 使用 localStorage 进行本地数据持久化\n"
            "- 包含完整的 JSDoc 注释\n"
            "- 实现错误处理和离线模式降级\n"
            "请只输出可直接使用的 JavaScript 代码，不要添加 Markdown 代码块标记。"
        )

    def execute(self, state: WorkflowState) -> WorkflowState:
        self.log_header()

        # 构建 prompt
        prd = state.prd
        features_text = "\n".join(f"- {f}" for f in prd.features) if prd else ""
        ui_info = ""
        if state.design:
            ui_info = "UI 组件列表:\n" + "\n".join(
                f"- {c.name} ({c.type})" for c in state.design.components
            )

        bug_context = ""
        if state.test_report and not state.test_report.passed:
            bug_context = (
                "\n\n⚠️ 以下是上一轮测试发现的问题，请在本次修正：\n"
                + "\n".join(f"- {issue}" for issue in state.test_report.issues)
                + "\n\n修改建议:\n"
                + "\n".join(f"- {s}" for s in state.test_report.suggestions)
            )
            self.log(f"本次为修复迭代 (第 {state.retry_count} 轮)")

        self.log("正在编写 JavaScript 前端交互脚本...")
        code = self.llm_client.chat(
            system_prompt=self.system_prompt,
            user_prompt=(
                f"PRD 标题: {prd.title}\n"
                f"功能列表:\n{features_text}\n\n"
                f"{ui_info}\n"
                f"{bug_context}\n\n"
                f"请编写主界面的 game.js 交互脚本（配合 index.html 使用）。"
            ),
            theme=prd.theme,
        )

        # 清理可能的 Markdown 代码块标记
        code = self._clean_code(code)

        # 保存文件
        output_path = os.path.join(config.OUTPUT_DIR, "game.js")
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(code)
        self.log(f"JavaScript 脚本已保存: {output_path}")

        artifact = CodeArtifact(
            filename="game.js",
            language="javascript",
            content=code,
            agent=self.name,
        )
        state.frontend_code = artifact
        # 更新或添加到 all_artifacts
        state.all_artifacts = [a for a in state.all_artifacts if a.filename != "game.js"]
        state.all_artifacts.append(artifact)
        return state

    @staticmethod
    def _clean_code(code: str) -> str:
        """去除 LLM 输出中可能包含的 Markdown 代码块标记"""
        import re
        # 移除 ```javascript ... ``` 或 ```js ... ```
        match = re.search(r'```(?:javascript|js)?\s*\n(.*?)```', code, re.DOTALL)
        if match:
            return match.group(1).strip()
        return code.strip()
