"""
Agent: Tester (测试)
=====================
Phase 4 — 静态代码分析，扮演"挑刺者"角色。
包含循环机制：发现 Bug → 返回报告 → 触发重写，最多 max_retries 次。
"""

from __future__ import annotations

import json
import re
from models import TestReport, WorkflowState
from agents.base_agent import BaseAgent


class TesterAgent(BaseAgent):
    name = "Tester"
    role = "QA 测试工程师"
    icon = "🔍"

    @property
    def system_prompt(self) -> str:
        return (
            "你是一位极其严格的 QA 测试工程师，你的职责是扮演「挑刺者」角色。\n"
            "你需要对前端和后端代码进行全面的静态分析和逻辑审查。\n"
            "审查维度：\n"
            "1. 逻辑正确性 — 代码逻辑是否与 PRD 需求一致\n"
            "2. 错误处理 — 是否有未捕获的异常、空引用等\n"
            "3. 接口一致性 — 前后端接口是否匹配\n"
            "4. 安全性 — 是否有输入未校验、注入风险等\n"
            "5. 性能 — 是否有明显的性能问题\n\n"
            "请用 JSON 格式输出审查结果：\n"
            '{"passed": true/false, "issues": ["问题1", ...], "suggestions": ["建议1", ...]}\n'
            "只输出 JSON，不要添加其他文字。"
        )

    def execute(self, state: WorkflowState) -> WorkflowState:
        self.log_header()
        self.log(f"开始审查代码 (第 {state.retry_count + 1} 轮)...")

        frontend_code = state.frontend_code.content if state.frontend_code else "无前端代码"
        backend_code = state.backend_code.content if state.backend_code else "无后端代码"
        prd_text = state.prd.raw_text if state.prd else "无 PRD"

        # Mock 模式根据 retry_count 决定结果
        if self.llm_client.mock_mode:
            self.log("正在进行静态代码分析...")
            result_text = self.llm_client.get_mock_test_result(state.retry_count)
        else:
            result_text = self.llm_client.chat(
                system_prompt=self.system_prompt,
                user_prompt=(
                    f"请审查以下代码是否符合 PRD 需求，并进行静态分析：\n\n"
                    f"=== PRD 需求 ===\n{prd_text[:2000]}\n\n"
                    f"=== 前端代码 (game.js) ===\n{frontend_code[:3000]}\n\n"
                    f"=== 后端代码 (game_server.py) ===\n{backend_code[:3000]}\n"
                ),
            )

        # 解析测试报告
        report = self._parse_report(result_text)
        state.test_report = report

        # 输出报告
        if report.passed:
            self.log("✅ 测试通过!")
            if report.suggestions:
                self.log("后续优化建议:")
                for s in report.suggestions:
                    self.log(f"  💡 {s}")
        else:
            self.log("❌ 测试未通过! 发现以下问题:")
            for i, issue in enumerate(report.issues, 1):
                self.log(f"  🐛 [{i}] {issue}")
            if report.suggestions:
                self.log("修改建议:")
                for s in report.suggestions:
                    self.log(f"  💡 {s}")

        return state

    def _parse_report(self, text: str) -> TestReport:
        """从 LLM 输出中解析测试报告 JSON"""
        # 尝试提取 JSON
        json_match = None
        code_block = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
        if code_block:
            json_match = code_block.group(1)
        else:
            brace_start = text.find('{')
            brace_end = text.rfind('}')
            if brace_start != -1 and brace_end != -1:
                json_match = text[brace_start:brace_end + 1]

        if json_match:
            try:
                data = json.loads(json_match)
                return TestReport(
                    passed=data.get("passed", False),
                    issues=data.get("issues", []),
                    suggestions=data.get("suggestions", []),
                )
            except (json.JSONDecodeError, Exception) as e:
                self.log(f"报告 JSON 解析失败: {e}")

        # 降级：默认不通过
        return TestReport(
            passed=False,
            issues=["测试报告解析失败，无法确定代码质量"],
            suggestions=["请确保代码符合 PRD 需求规格"],
        )
