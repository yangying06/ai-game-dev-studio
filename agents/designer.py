"""
Agent: Designer (设计师)
========================
Phase 2a — 读取 PRD，将文本需求转化为视觉描述结构 (JSON)，写入 Figma。
"""

from __future__ import annotations

import json
from models import DesignSpec, UIComponent, WorkflowState
from tools.figma_tool import write_to_figma, read_from_figma, register_diagram, get_diagrams
from agents.base_agent import BaseAgent
from llm_client import LLMClient
import config


class DesignerAgent(BaseAgent):
    name = "Designer"
    role = "UI 设计师"
    icon = ""

    @property
    def system_prompt(self) -> str:
        return (
            "你是一位专业的游戏 UI 设计师。\n"
            "你需要根据 PRD 需求文档，将功能需求转化为具体的 UI 组件结构。\n"
            "请输出一个 JSON 对象，格式如下：\n"
            "{\n"
            '  "components": [\n'
            '    {"name": "组件名", "type": "Button|Text|Image|Panel", '
            '"position": {"x": 0, "y": 0}, "size": {"width": 100, "height": 50}, '
            '"properties": {"key": "value"}}\n'
            "  ],\n"
            '  "color_scheme": {"primary": "#hex", "secondary": "#hex", ...},\n'
            '  "layout": "布局方式",\n'
            '  "style_notes": "设计风格备注"\n'
            "}\n"
            "只输出 JSON，不要添加其他文字。"
        )

    def execute(self, state: WorkflowState) -> WorkflowState:
        self.log_header()
        prd = state.prd
        self.log(f"读取 PRD: {prd.title}")

        # 调用 LLM 生成设计 JSON
        self.log("正在将需求转化为视觉组件结构...")
        design_text = self.llm_client.chat(
            system_prompt=self.system_prompt,
            user_prompt=(
                f"请根据以下 PRD 设计主界面 UI 组件结构：\n\n"
                f"标题: {prd.title}\n"
                f"功能列表:\n" + "\n".join(f"- {f}" for f in prd.features) + "\n\n"
                f"核心玩法: {prd.core_gameplay}\n"
            ),
            theme=prd.theme,
        )

        # 解析 JSON
        design_spec = self._parse_design(design_text)
        self.log(f"生成 {len(design_spec.components)} 个 UI 组件")
        self.log(f"布局: {design_spec.layout} | 风格: {design_spec.style_notes[:40]}...")

        # 写入 Figma
        self.log("正在将设计规格写入 Figma...")
        figma_result = write_to_figma(design_spec)
        figma_url = figma_result.get("url", "N/A")
        figma_mode = figma_result.get("mode", "mock")
        self.log(f"Figma 写入完成 [{figma_mode}], 链接: {figma_url}")

        # 打印 FigJam 设计图
        diagrams = figma_result.get("diagrams", [])
        if diagrams:
            self.log(f"FigJam 设计图已生成 ({len(diagrams)} 张):")
            for d in diagrams:
                self.log(f"  → {d['name']}")

        # 保存设计规格到本地 JSON 文件
        self._save_design_json(design_spec)

        state.design = design_spec
        state.phase = "design_done"
        return state

    def _save_design_json(self, design_spec: DesignSpec) -> None:
        """将设计规格保存为本地 JSON 文件"""
        import os
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        output_path = os.path.join(config.OUTPUT_DIR, "design_spec.json")
        data = {
            "components": [
                {
                    "name": c.name, "type": c.type,
                    "position": c.position, "size": c.size,
                    "properties": c.properties,
                }
                for c in design_spec.components
            ],
            "color_scheme": design_spec.color_scheme,
            "layout": design_spec.layout,
            "style_notes": design_spec.style_notes,
            "figma_diagrams": get_diagrams(),
        }
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        self.log(f"设计规格已保存: {output_path}")

    def _parse_design(self, text: str) -> DesignSpec:
        """解析 LLM 输出的 JSON 为 DesignSpec 对象"""
        # 尝试提取 JSON 块（LLM 可能在 JSON 前后加了文本）
        json_match = None
        # 尝试 ```json ... ``` 格式
        import re
        code_block = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
        if code_block:
            json_match = code_block.group(1)
        else:
            # 尝试直接找 { ... } 最外层
            brace_start = text.find('{')
            brace_end = text.rfind('}')
            if brace_start != -1 and brace_end != -1:
                json_match = text[brace_start:brace_end + 1]

        if json_match:
            try:
                data = json.loads(json_match)
                components = [
                    UIComponent(**comp) for comp in data.get("components", [])
                ]
                return DesignSpec(
                    components=components,
                    color_scheme=data.get("color_scheme", {}),
                    layout=data.get("layout", "vertical"),
                    style_notes=data.get("style_notes", ""),
                )
            except (json.JSONDecodeError, Exception) as e:
                self.log(f"JSON 解析异常，使用降级方案: {e}")

        # 降级：返回基础设计
        self.log("使用默认 UI 设计模板")
        return DesignSpec(
            components=[
                UIComponent(name="MainPanel", type="Panel",
                            position={"x": 0, "y": 0}, size={"width": 1920, "height": 1080}),
                UIComponent(name="TitleText", type="Text",
                            position={"x": 960, "y": 100}, size={"width": 400, "height": 60}),
                UIComponent(name="StartButton", type="Button",
                            position={"x": 960, "y": 500}, size={"width": 200, "height": 60}),
            ],
            color_scheme={"primary": "#333333", "accent": "#ff6600"},
            layout="center-vertical",
            style_notes="默认设计模板",
        )
