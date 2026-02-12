"""
AI Game Dev Studio - Notion 工具
================================
Notion 读写操作封装，支持 Mock 模式。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import config

if TYPE_CHECKING:
    from models import PRDDocument


class NotionTool:
    """Notion Page 读写工具，支持 Mock 模式"""

    def __init__(self):
        self.mock_mode: bool = config.MOCK_MODE
        self._client = None
        if not self.mock_mode:
            from notion_client import Client
            self._client = Client(auth=config.NOTION_TOKEN)

    def write_prd(self, page_id: str, prd: "PRDDocument") -> bool:
        """
        将 PRD 写入 Notion Page。

        Args:
            page_id: Notion Page ID
            prd: PRD 文档对象

        Returns:
            是否写入成功
        """
        if self.mock_mode:
            print(f"  [Mock Notion] 正在将 PRD 写入 Notion Page ({page_id[:8]}...)...")
            print(f"  [Mock Notion] 文档标题: {prd.title}")
            print(f"  [Mock Notion] 写入成功 ✓")
            return True

        # ── 真实 Notion API 调用 ──────────────────────────────
        try:
            # 先清除旧内容（获取现有 blocks 并删除）
            existing = self._client.blocks.children.list(block_id=page_id)
            for block in existing.get("results", []):
                self._client.blocks.delete(block_id=block["id"])

            # 构建 Notion blocks
            blocks = self._build_notion_blocks(prd)
            self._client.blocks.children.append(block_id=page_id, children=blocks)
            return True
        except Exception as e:
            print(f"  [Notion Error] 写入失败: {e}")
            return False

    def read_prd(self, page_id: str) -> str:
        """
        从 Notion Page 读取 PRD 文本内容。

        Args:
            page_id: Notion Page ID

        Returns:
            PRD 纯文本内容
        """
        if self.mock_mode:
            print(f"  [Mock Notion] 正在从 Notion Page ({page_id[:8]}...) 读取 PRD...")
            return "[Mock] PRD 内容已从 Notion 读取"

        try:
            blocks = self._client.blocks.children.list(block_id=page_id)
            text_parts = []
            for block in blocks.get("results", []):
                block_type = block.get("type", "")
                if block_type in ("paragraph", "heading_1", "heading_2", "heading_3"):
                    rich_texts = block.get(block_type, {}).get("rich_text", [])
                    for rt in rich_texts:
                        text_parts.append(rt.get("plain_text", ""))
                elif block_type == "bulleted_list_item":
                    rich_texts = block.get(block_type, {}).get("rich_text", [])
                    for rt in rich_texts:
                        text_parts.append("- " + rt.get("plain_text", ""))
            return "\n".join(text_parts)
        except Exception as e:
            print(f"  [Notion Error] 读取失败: {e}")
            return ""

    @staticmethod
    def _build_notion_blocks(prd: "PRDDocument") -> list[dict]:
        """将 PRD 对象转为 Notion block 数组"""
        blocks = []
        # 标题
        blocks.append({
            "object": "block",
            "type": "heading_1",
            "heading_1": {
                "rich_text": [{"type": "text", "text": {"content": prd.title}}]
            }
        })
        # 概述
        if prd.overview:
            blocks.append({
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"type": "text", "text": {"content": "概述"}}]
                }
            })
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": prd.overview}}]
                }
            })
        # 核心玩法
        if prd.core_gameplay:
            blocks.append({
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"type": "text", "text": {"content": "核心玩法"}}]
                }
            })
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": prd.core_gameplay}}]
                }
            })
        # 功能列表
        if prd.features:
            blocks.append({
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"type": "text", "text": {"content": "功能列表"}}]
                }
            })
            for feat in prd.features:
                blocks.append({
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {
                        "rich_text": [{"type": "text", "text": {"content": feat}}]
                    }
                })
        # 用户故事
        if prd.user_stories:
            blocks.append({
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"type": "text", "text": {"content": "用户故事"}}]
                }
            })
            for story in prd.user_stories:
                blocks.append({
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {
                        "rich_text": [{"type": "text", "text": {"content": story}}]
                    }
                })
        return blocks
