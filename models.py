"""
AI Game Dev Studio - Pydantic 数据模型
======================================
定义工作流各阶段的数据结构，用于 Agent 之间的类型安全数据传递。
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


# ── UI 组件 ────────────────────────────────────────────────────────
class UIComponent(BaseModel):
    """单个 UI 组件的描述"""
    name: str = Field(..., description="组件名称，如 'HealthBar', 'StartButton'")
    type: str = Field(..., description="组件类型，如 'Button', 'Text', 'Image', 'Panel'")
    position: dict = Field(default_factory=lambda: {"x": 0, "y": 0}, description="位置坐标")
    size: dict = Field(default_factory=lambda: {"width": 100, "height": 50}, description="尺寸")
    properties: dict = Field(default_factory=dict, description="额外属性，如颜色、字体大小等")


# ── PRD 文档 ───────────────────────────────────────────────────────
class PRDDocument(BaseModel):
    """产品需求文档"""
    title: str = Field(..., description="游戏标题")
    theme: str = Field(..., description="游戏主题")
    overview: str = Field(default="", description="游戏概述")
    core_gameplay: str = Field(default="", description="核心玩法描述")
    features: list[str] = Field(default_factory=list, description="功能列表")
    user_stories: list[str] = Field(default_factory=list, description="用户故事")
    acceptance_criteria: list[str] = Field(default_factory=list, description="验收标准")
    raw_text: str = Field(default="", description="LLM 生成的原始文本")


# ── 设计规格 ───────────────────────────────────────────────────────
class DesignSpec(BaseModel):
    """UI 设计规格"""
    components: list[UIComponent] = Field(default_factory=list, description="UI 组件列表")
    color_scheme: dict = Field(default_factory=dict, description="配色方案")
    layout: str = Field(default="vertical", description="整体布局方式")
    style_notes: str = Field(default="", description="设计风格备注")


# ── 代码产物 ───────────────────────────────────────────────────────
class CodeArtifact(BaseModel):
    """生成的代码文件"""
    filename: str = Field(..., description="文件名")
    language: str = Field(..., description="编程语言")
    content: str = Field(..., description="代码内容")
    agent: str = Field(..., description="生成该文件的 Agent 名称")


# ── 测试报告 ───────────────────────────────────────────────────────
class TestReport(BaseModel):
    """测试结果报告"""
    passed: bool = Field(..., description="是否通过测试")
    issues: list[str] = Field(default_factory=list, description="发现的问题列表")
    suggestions: list[str] = Field(default_factory=list, description="修改建议列表")


# ── 工作流状态（贯穿全流程） ───────────────────────────────────────
class WorkflowState(BaseModel):
    """工作流全局状态，在各 Agent 之间传递"""
    phase: str = Field(default="init", description="当前阶段")
    theme: str = Field(default="", description="用户输入的游戏主题")
    prd: Optional[PRDDocument] = Field(default=None, description="需求文档")
    design: Optional[DesignSpec] = Field(default=None, description="设计规格")
    prefab_content: Optional[str] = Field(default=None, description="Unity Prefab YAML 内容")
    frontend_code: Optional[CodeArtifact] = Field(default=None, description="前端代码产物")
    backend_code: Optional[CodeArtifact] = Field(default=None, description="后端代码产物")
    test_report: Optional[TestReport] = Field(default=None, description="测试报告")
    retry_count: int = Field(default=0, description="测试重试次数")
    all_artifacts: list[CodeArtifact] = Field(default_factory=list, description="所有生成的文件")
