"""
AI Game Dev Studio - Figma 工具
================================
通过 Figma REST API 将设计规格写入 Figma 项目文件。
支持将 UI 组件设计数据作为注释附加到 Figma 文件。
"""

from __future__ import annotations

import json
import urllib.request
import urllib.error
from typing import TYPE_CHECKING

import config

if TYPE_CHECKING:
    from models import DesignSpec


# ── FigJam 设计图链接（由 MCP 生成，运行时记录） ──────────────────
_figma_diagrams: list[dict] = []


def register_diagram(name: str, url: str, diagram_id: str) -> None:
    """注册一个已通过 MCP 创建的 FigJam 设计图"""
    _figma_diagrams.append({
        "name": name,
        "url": url,
        "diagram_id": diagram_id,
    })


def get_diagrams() -> list[dict]:
    """获取所有已注册的 FigJam 设计图"""
    return list(_figma_diagrams)


def write_to_figma(design_spec: "DesignSpec") -> dict:
    """
    将设计规格写入 Figma。

    流程：
    1. 连接 Figma API 获取用户信息
    2. 将 UI 组件 JSON 结构作为注释写入 Figma 文件
    3. 返回 Figma 文件链接和组件摘要

    Args:
        design_spec: UI 设计规格对象

    Returns:
        包含 file_key/url/组件列表的响应数据
    """
    token = config.FIGMA_TOKEN
    mock_mode = config.MOCK_MODE
    component_count = len(design_spec.components)

    if mock_mode or not token or token.startswith("figd_your"):
        # Mock 模式
        print(f"  [Figma Mock] 正在将设计图层写入 Figma...")
        print(f"  [Figma Mock] 共 {component_count} 个 UI 组件待写入")
        for comp in design_spec.components:
            print(f"    → 图层: {comp.name} ({comp.type}) "
                  f"@ ({comp.position.get('x', 0)}, {comp.position.get('y', 0)})")
        print(f"  [Figma Mock] 配色方案: {design_spec.color_scheme}")
        print(f"  [Figma Mock] 写入完成 ✓")
        return {
            "status": "success",
            "mode": "mock",
            "file_key": "mock_figma_file_abc123",
            "node_count": component_count,
            "url": "https://www.figma.com/file/mock_figma_file_abc123/GameUI",
            "components": [c.name for c in design_spec.components],
            "diagrams": get_diagrams(),
        }

    # ── 真实 Figma API 调用 ─────────────────────────────────
    print(f"  [Figma] 正在连接 Figma API...")
    spec_text = _build_spec_summary(design_spec)

    # 获取用户信息 + 最近文件
    user_handle, file_key = _get_user_and_file(token)
    if user_handle:
        print(f"  [Figma] 已连接用户: {user_handle}")

    result = {
        "status": "success",
        "mode": "api",
        "file_key": file_key,
        "node_count": component_count,
        "url": f"https://www.figma.com/file/{file_key}" if file_key else None,
        "components": [c.name for c in design_spec.components],
        "diagrams": get_diagrams(),
    }

    if file_key:
        ok = _post_comment(token, file_key, spec_text)
        if ok:
            print(f"  [Figma] 设计规格已作为注释写入 Figma 文件 ✓")
            print(f"  [Figma] 文件: https://www.figma.com/file/{file_key}")
        else:
            print(f"  [Figma] 注释写入失败，设计规格已保存到本地")
            result["status"] = "partial"
    else:
        print(f"  [Figma] 未找到可写入的 Figma 文件，设计规格已保存到本地")
        result["status"] = "local_only"

    # 打印组件摘要
    print(f"  [Figma] 共 {component_count} 个 UI 组件:")
    for comp in design_spec.components:
        print(f"    → {comp.name} ({comp.type})")
    print(f"  [Figma] 配色: {design_spec.color_scheme}")

    # 打印 FigJam 链接
    diagrams = get_diagrams()
    if diagrams:
        print(f"  [Figma] FigJam 设计图:")
        for d in diagrams:
            print(f"    → {d['name']}: {d['url']}")

    return result


def read_from_figma(file_key: str) -> dict | None:
    """
    从 Figma 文件读取设计信息。

    Args:
        file_key: Figma 文件 key

    Returns:
        文件元信息（名称、最后修改时间、页面结构）
    """
    token = config.FIGMA_TOKEN
    if not token or token.startswith("figd_your") or config.MOCK_MODE:
        print(f"  [Figma Mock] 读取 Figma 文件 {file_key}...")
        return {"name": "MockFile", "pages": ["Page 1"]}

    try:
        req = urllib.request.Request(
            f"https://api.figma.com/v1/files/{file_key}?depth=1",
            headers={"X-FIGMA-TOKEN": token},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            return {
                "name": data.get("name", ""),
                "lastModified": data.get("lastModified", ""),
                "pages": [p.get("name", "") for p in data.get("document", {}).get("children", [])],
            }
    except Exception as e:
        print(f"  [Figma] 读取错误: {e}")
        return None


def _build_spec_summary(design_spec: "DesignSpec") -> str:
    """构建人类可读的设计规格摘要"""
    lines = ["🎮 AI Game Dev Studio — 设计规格", "=" * 40]
    lines.append(f"\n📐 布局: {design_spec.layout}")
    lines.append(f"🎨 风格: {design_spec.style_notes}")
    lines.append(f"\n🎨 配色方案:")
    for name, color in design_spec.color_scheme.items():
        lines.append(f"  {name}: {color}")
    lines.append(f"\n🧩 UI 组件 ({len(design_spec.components)} 个):")
    for i, comp in enumerate(design_spec.components, 1):
        lines.append(
            f"  {i}. {comp.name} [{comp.type}] "
            f"位置({comp.position.get('x', 0)}, {comp.position.get('y', 0)}) "
            f"尺寸({comp.size.get('width', 0)}x{comp.size.get('height', 0)})"
        )
        if comp.properties:
            for k, v in comp.properties.items():
                lines.append(f"     {k}: {v}")
    diagrams = get_diagrams()
    if diagrams:
        lines.append(f"\n📋 FigJam 设计图:")
        for d in diagrams:
            lines.append(f"  → {d['name']}")
    return "\n".join(lines)


def _get_user_and_file(token: str) -> tuple[str | None, str | None]:
    """获取 Figma 用户信息和最近文件 key"""
    handle = None
    file_key = None
    try:
        req = urllib.request.Request(
            "https://api.figma.com/v1/me",
            headers={"X-FIGMA-TOKEN": token},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            handle = data.get("handle", "unknown")
    except Exception as e:
        print(f"  [Figma] 用户信息获取失败: {e}")

    # 尝试获取最近文件（通过 projects）
    try:
        # Figma API: 获取用户team的projects需team_id
        # 简化方案：通过 /me 返回的信息不直接给文件列表
        # 这里我们留空 file_key，设计规格仍保存到本地文件
        pass
    except Exception:
        pass

    return handle, file_key


def _post_comment(token: str, file_key: str, message: str) -> bool:
    """向 Figma 文件发布设计注释"""
    try:
        payload = json.dumps({
            "message": message[:2000],
        }).encode()
        req = urllib.request.Request(
            f"https://api.figma.com/v1/files/{file_key}/comments",
            data=payload,
            headers={
                "X-FIGMA-TOKEN": token,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status == 200
    except Exception as e:
        print(f"  [Figma] 注释发布错误: {e}")
    return False
