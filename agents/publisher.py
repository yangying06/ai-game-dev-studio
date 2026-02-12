"""
Agent: Publisher (发布者)
=========================
Phase 5 — 打包产物，发布到 GitHub，输出 Notion/Figma/GitHub 链接。
"""

from __future__ import annotations

import os
import json
import webbrowser
import subprocess
from datetime import datetime
from models import WorkflowState
from agents.base_agent import BaseAgent
import config


class PublisherAgent(BaseAgent):
    name = "Publisher"
    role = "游戏发行经理"
    icon = "🚀"

    @property
    def system_prompt(self) -> str:
        return (
            "你是一位充满激情的游戏发行经理和市场营销专家。\n"
            "你需要根据游戏的 PRD 和最终产物，撰写一段极具吸引力的游戏发布词。\n"
            "要求：\n"
            "- 中文撰写\n"
            "- 语言富有感染力和号召力\n"
            "- 突出游戏的核心亮点和特色\n"
            "- 包含适当的 emoji 表情\n"
            "- 结尾附上话题标签\n"
            "- 长度 150-300 字"
        )

    def execute(self, state: WorkflowState) -> WorkflowState:
        self.log_header()
        prd = state.prd

        # ── Step 1: 打包 ──────────────────────────────────────
        self.log("开始打包流程...")
        print()
        print(f"  {'═' * 50}")
        print(f"  📦  打包中...")
        print(f"  {'═' * 50}")

        output_files = []
        if os.path.exists(config.OUTPUT_DIR):
            for fname in os.listdir(config.OUTPUT_DIR):
                fpath = os.path.join(config.OUTPUT_DIR, fname)
                if os.path.isfile(fpath):
                    fsize = os.path.getsize(fpath)
                    output_files.append((fname, fsize))
                    print(f"  ├── ✓ {fname} ({fsize:,} bytes)")

        if output_files:
            total_size = sum(s for _, s in output_files)
            print(f"  └── 合计: {len(output_files)} 个文件, {total_size:,} bytes")
        else:
            print(f"  └── (无产物文件)")
        print()

        self.log(f"产物清单 ({len(state.all_artifacts)} 项):")
        for art in state.all_artifacts:
            self.log(f"  📄 {art.filename} [{art.language}] (by {art.agent})")

        # ── Step 2: 发布到 GitHub ─────────────────────────────
        github_url = self._push_to_github()

        # ── Step 3: 收集所有链接 ──────────────────────────────
        links = self._collect_links(github_url)

        # ── Step 4: 生成发布词 ────────────────────────────────
        self.log("正在生成发布词...")
        features_text = "\n".join(f"- {f}" for f in prd.features) if prd else ""
        publish_text = self.llm_client.chat(
            system_prompt=self.system_prompt,
            user_prompt=(
                f"游戏标题: {prd.title}\n"
                f"主题: {prd.theme}\n"
                f"核心玩法: {prd.core_gameplay}\n"
                f"功能列表:\n{features_text}\n\n"
                f"产物文件:\n"
                + "\n".join(f"- {fname}" for fname, _ in output_files)
                + f"\n\n请撰写发布词。"
            ),
            theme=prd.theme,
        )

        # ── Step 5: 输出最终发布信息 ──────────────────────────
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print()
        print("╔" + "═" * 58 + "╗")
        print("║" + "🎉  游戏发布公告  🎉".center(50) + "║")
        print("╠" + "═" * 58 + "╣")
        for line in publish_text.strip().split("\n"):
            while len(line) > 54:
                print("║ " + line[:54] + " ║")
                line = line[54:]
            print("║ " + line.ljust(54) + " ║")
        print("╠" + "═" * 58 + "╣")
        print("║" + f"  📅 发布时间: {now}".ljust(56) + "║")
        print("║" + f"  📁 产物数量: {len(output_files)} 个文件".ljust(53) + "║")
        for fname, fsize in output_files:
            info = f"     • {fname} ({fsize:,} bytes)"
            print("║" + info.ljust(55) + "║")
        print("╠" + "═" * 58 + "╣")

        # ── 输出链接 ──────────────────────────────────────────
        print("║" + "  🔗 相关链接:".ljust(53) + "║")
        for label, url in links.items():
            if url:
                link_line = f"     {label}: {url}"
                while len(link_line) > 54:
                    print("║ " + link_line[:54] + " ║")
                    link_line = link_line[54:]
                print("║ " + link_line.ljust(54) + " ║")
        print("╚" + "═" * 58 + "╝")
        print()

        state.phase = "published"
        self.log("发布完成! 🎊")

        # 自动打开浏览器预览
        self._open_browser_preview()

        return state

    def _push_to_github(self) -> str:
        """使用 git CLI 将产物推送到 GitHub"""
        owner = config.GITHUB_OWNER
        repo = config.GITHUB_REPO
        if not owner or not repo:
            self.log("⚠️  未配置 GITHUB_OWNER/GITHUB_REPO，跳过 GitHub 发布")
            return ""

        repo_url = f"https://github.com/{owner}/{repo}"
        self.log(f"🔄 正在推送到 GitHub: {repo_url}")

        try:
            output_dir = config.OUTPUT_DIR
            project_dir = os.path.dirname(os.path.abspath(config.OUTPUT_DIR))
            git_dir = os.path.join(project_dir, ".git")

            # 如果未初始化 git，进行初始化
            if not os.path.exists(git_dir):
                self._run_git(project_dir, ["init"])
                self._run_git(project_dir, ["remote", "add", "origin", f"{repo_url}.git"])

            # 添加并提交 output 文件
            self._run_git(project_dir, ["add", "output/"])
            self._run_git(project_dir, ["add", "start.py", "start.bat"])

            # 检查是否有变更
            result = self._run_git(project_dir, ["status", "--porcelain"])
            if result.strip():
                now = datetime.now().strftime("%Y%m%d_%H%M%S")
                self._run_git(project_dir, ["commit", "-m", f"Auto publish: {now}"])
                self._run_git(project_dir, ["push", "-u", "origin", "main", "--force"])
                self.log(f"✅ 已推送到 GitHub: {repo_url}")
            else:
                self.log("ℹ️  无文件变更，跳过推送")

            return repo_url
        except Exception as e:
            self.log(f"⚠️  GitHub 推送失败: {e}")
            self.log(f"ℹ️  项目仓库地址: {repo_url}")
            return repo_url

    def _run_git(self, cwd: str, args: list) -> str:
        """运行 git 命令"""
        result = subprocess.run(
            ["git"] + args,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0 and "nothing to commit" not in result.stdout:
            # 非致命错误，只记日志
            self.log(f"  git {' '.join(args)}: {result.stderr.strip()}")
        return result.stdout

    def _collect_links(self, github_url: str) -> dict:
        """收集 Notion、Figma、GitHub 等所有链接"""
        links = {}

        # GitHub
        if github_url:
            links["GitHub"] = github_url

        # Notion PRD
        notion_page_id = config.NOTION_PAGE_ID
        if notion_page_id and not config.MOCK_MODE:
            clean_id = notion_page_id.replace("-", "")
            links["Notion PRD"] = f"https://www.notion.so/{clean_id}"

        # Figma 设计图
        try:
            from tools.figma_tool import get_diagrams
            diagrams = get_diagrams()
            for i, d in enumerate(diagrams):
                url = d.get("url", "")
                name = d.get("name", f"设计图 {i+1}")
                if url:
                    links[f"Figma {name}"] = url
        except Exception:
            pass

        # 也检查 design_spec.json 中的 figma_diagrams
        try:
            spec_path = os.path.join(config.OUTPUT_DIR, "design_spec.json")
            if os.path.exists(spec_path):
                with open(spec_path, "r", encoding="utf-8") as f:
                    spec = json.load(f)
                for d in spec.get("figma_diagrams", []):
                    url = d.get("url", "")
                    name = d.get("name", "设计图")
                    if url and f"Figma {name}" not in links:
                        links[f"Figma {name}"] = url
        except Exception:
            pass

        return links

    def _open_browser_preview(self) -> None:
        """尝试在浏览器中打开生成的 index.html"""
        html_path = os.path.join(config.OUTPUT_DIR, "index.html")
        if os.path.exists(html_path):
            abs_path = os.path.abspath(html_path)
            file_url = f"file:///{abs_path.replace(os.sep, '/')}"
            self.log(f"🌐 正在打开浏览器预览: {file_url}")
            try:
                webbrowser.open(file_url)
            except Exception as e:
                self.log(f"浏览器打开失败: {e}，请手动打开 {abs_path}")
        else:
            self.log("未找到 index.html，跳过浏览器预览")
