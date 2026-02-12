"""
AI Game Dev Studio — 全自动化游戏开发工作流系统
================================================
入口文件。启动 Orchestrator 编排 7 个 AI Agent，
从「需求」到「发布」自动完成全流程。

使用方式:
  python main.py                   # 交互式输入主题
  python main.py --theme "太空塔防"  # 命令行指定主题
"""

from __future__ import annotations

import argparse
import os
import sys

import config
from orchestrator import Orchestrator


BANNER = r"""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        █████╗ ██╗     ██████╗  █████╗ ███╗   ███╗███████╗   ║
║       ██╔══██╗██║    ██╔════╝ ██╔══██╗████╗ ████║██╔════╝   ║
║       ███████║██║    ██║  ███╗███████║██╔████╔██║█████╗     ║
║       ██╔══██║██║    ██║   ██║██╔══██║██║╚██╔╝██║██╔══╝     ║
║       ██║  ██║██║    ╚██████╔╝██║  ██║██║ ╚═╝ ██║███████╗   ║
║       ╚═╝  ╚═╝╚═╝     ╚═════╝ ╚═╝  ╚═╝╚═╝     ╚═╝╚══════╝   ║
║                                                              ║
║           🎮  AI Game Dev Studio  🎮                         ║
║           全自动化游戏开发工作流系统                          ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
"""


def print_config_info():
    """打印当前配置信息"""
    print("┌─────────────────────────────────────────────────┐")
    print("│  ⚙️  当前配置                                    │")
    print("├─────────────────────────────────────────────────┤")
    llm_mode = "🟢 Mock (模拟)" if config.MOCK_LLM else "🔵 Real API"
    api_mode = "🟢 Mock (模拟)" if config.MOCK_MODE else "🔵 Real API"
    print(f"│  LLM 模式:  {llm_mode.ljust(35)}│")
    print(f"│  外部 API:  {api_mode.ljust(35)}│")
    print(f"│  模型:      {config.DEEPSEEK_MODEL.ljust(35)}│")
    print(f"│  输出框架:  {config.TARGET_FRAMEWORK.ljust(35)}│")
    print(f"│  输出目录:  {config.OUTPUT_DIR[-30:].ljust(35)}│")
    print(f"│  最大重试:  {str(config.MAX_TEST_RETRIES).ljust(35)}│")
    print("└─────────────────────────────────────────────────┘")


def main():
    parser = argparse.ArgumentParser(description="AI Game Dev Studio")
    parser.add_argument(
        "--theme", "-t",
        type=str,
        default=None,
        help="游戏主题，如 '太空塔防'、'像素农场'",
    )
    args = parser.parse_args()

    # 打印 Banner 和配置
    print(BANNER)
    print_config_info()
    print()

    # 确保输出目录存在
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    # 获取游戏主题
    theme = args.theme
    if not theme:
        print("  🎮 请输入你的游戏主题 (例如: 太空塔防, 像素农场, 末日求生):")
        theme = input("  >>> ").strip()

    if not theme:
        print("  ❌ 未输入主题，程序退出。")
        sys.exit(1)

    print(f"\n  🎯 游戏主题确认: 「{theme}」")
    print(f"  🚦 工作流启动中...\n")

    # 创建编排器并运行
    orchestrator = Orchestrator()
    final_state = orchestrator.run(theme)

    # 结束
    if final_state.phase == "published":
        print("\n  🎉 全部完成! 游戏从策划到发布的全流程已自动执行。")
    elif final_state.phase == "interrupted":
        print("\n  ⚠️  流程被中断。")
    else:
        print(f"\n  ℹ️  流程结束，最终状态: {final_state.phase}")

    print("  感谢使用 AI Game Dev Studio! 👋\n")


if __name__ == "__main__":
    main()
