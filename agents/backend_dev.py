"""
Agent: Backend Dev (服务端开发)
================================
Phase 3b — 根据 PRD 编写后端代码 (Python/FastAPI)。
"""

from __future__ import annotations

import os
from models import CodeArtifact, WorkflowState
from agents.base_agent import BaseAgent
import config


class BackendDevAgent(BaseAgent):
    name = "Backend Dev"
    role = "游戏服务端开发"
    icon = "⚙️"

    @property
    def system_prompt(self) -> str:
        return (
            "你是一位资深的游戏服务端开发工程师。\n"
            "你需要根据 PRD 需求文档编写后端服务代码。\n"
            "技术栈要求：\n"
            "- 使用 Python + FastAPI 框架\n"
            "- 使用 Pydantic 定义请求/响应模型\n"
            "- 实现 RESTful API 接口\n"
            "- 包含健康检查、用户注册、数据查询、战斗结算等接口\n"
            "- 使用内存字典模拟数据库\n"
            "- 包含完整的错误处理和输入校验\n"
            "请只输出可直接运行的 Python 代码，不要添加 Markdown 代码块标记。"
        )

    def execute(self, state: WorkflowState) -> WorkflowState:
        self.log_header()

        prd = state.prd
        features_text = "\n".join(f"- {f}" for f in prd.features) if prd else ""

        bug_context = ""
        if state.test_report and not state.test_report.passed:
            bug_context = (
                "\n\n⚠️ 以下是上一轮测试发现的问题，请在本次修正：\n"
                + "\n".join(f"- {issue}" for issue in state.test_report.issues)
                + "\n\n修改建议:\n"
                + "\n".join(f"- {s}" for s in state.test_report.suggestions)
            )
            self.log(f"本次为修复迭代 (第 {state.retry_count} 轮)")

        self.log("正在编写后端服务代码...")
        code = self.llm_client.chat(
            system_prompt=self.system_prompt,
            user_prompt=(
                f"PRD 标题: {prd.title}\n"
                f"核心玩法: {prd.core_gameplay}\n"
                f"功能列表:\n{features_text}\n"
                f"{bug_context}\n\n"
                f"请编写完整的游戏后端服务 game_server.py。"
            ),
            theme=prd.theme,
        )

        # 清理可能的 Markdown 代码块标记
        code = self._clean_code(code)

        # 保存文件
        output_path = os.path.join(config.OUTPUT_DIR, "game_server.py")
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(code)
        self.log(f"后端代码已保存: {output_path}")

        artifact = CodeArtifact(
            filename="game_server.py",
            language="python",
            content=code,
            agent=self.name,
        )
        state.backend_code = artifact
        state.all_artifacts = [a for a in state.all_artifacts if a.filename != "game_server.py"]
        state.all_artifacts.append(artifact)
        return state

    @staticmethod
    def _clean_code(code: str) -> str:
        """去除 LLM 输出中可能包含的 Markdown 代码块标记"""
        import re
        match = re.search(r'```(?:python|py)?\s*\n(.*?)```', code, re.DOTALL)
        if match:
            return match.group(1).strip()
        return code.strip()
