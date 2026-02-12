"""
AI Game Dev Studio — 交互式配置向导
====================================
引导用户输入 API Key 和相关 Token，生成 .env 配置文件。

使用方式:
  python setup.py          # 交互式向导
  python setup.py --check  # 仅检查当前配置状态
"""

from __future__ import annotations

import os
import sys
import argparse

# .env 文件路径
ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")

# 配置项定义 (key, description, required, placeholder, sensitive)
CONFIG_ITEMS = [
    {
        "key": "DEEPSEEK_API_KEY",
        "label": "DeepSeek API Key",
        "desc": "用于调用 DeepSeek 大模型 (必填，从 https://platform.deepseek.com 获取)",
        "required": True,
        "placeholder": "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
        "sensitive": True,
    },
    {
        "key": "DEEPSEEK_MODEL",
        "label": "DeepSeek 模型",
        "desc": "选择模型: deepseek-chat (V3, 推荐) 或 deepseek-reasoner (R1, 推理增强)",
        "required": False,
        "placeholder": "deepseek-chat",
        "sensitive": False,
    },
    {
        "key": "NOTION_TOKEN",
        "label": "Notion Integration Token",
        "desc": "用于将 PRD 写入 Notion (可选，不填则使用 Mock 模式)",
        "required": False,
        "placeholder": "ntn_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
        "sensitive": True,
    },
    {
        "key": "NOTION_PAGE_ID",
        "label": "Notion Page ID",
        "desc": "PRD 写入的目标页面 ID (从 Notion 页面 URL 中获取)",
        "required": False,
        "placeholder": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
        "sensitive": False,
    },
    {
        "key": "FIGMA_TOKEN",
        "label": "Figma Access Token",
        "desc": "用于写入设计稿到 Figma (可选，当前为 Stub 预留)",
        "required": False,
        "placeholder": "figd_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
        "sensitive": True,
    },
    {
        "key": "MOCK_LLM",
        "label": "LLM Mock 模式",
        "desc": "True = 不调用 DeepSeek 真实 API，使用模拟数据 | False = 调用真实 API",
        "required": False,
        "placeholder": "True",
        "sensitive": False,
    },
    {
        "key": "MOCK_MODE",
        "label": "外部 API Mock 模式",
        "desc": "True = 不调用 Notion/Figma 真实 API | False = 调用真实 API",
        "required": False,
        "placeholder": "True",
        "sensitive": False,
    },
]


def mask_value(value: str, sensitive: bool) -> str:
    """对敏感值脱敏展示"""
    if not sensitive or not value or len(value) < 8:
        return value
    return value[:6] + "*" * (len(value) - 10) + value[-4:]


def load_existing_env() -> dict[str, str]:
    """读取已有的 .env 文件"""
    env = {}
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, _, value = line.partition("=")
                    env[key.strip()] = value.strip().strip('"').strip("'")
    return env


def check_config():
    """检查并展示当前配置状态"""
    existing = load_existing_env()

    print("\n┌──────────────────────────────────────────────────────┐")
    print("│  🔍 当前配置状态检查                                  │")
    print("├──────────────────────────────────────────────────────┤")

    all_ok = True
    for item in CONFIG_ITEMS:
        key = item["key"]
        value = existing.get(key, "")
        is_set = bool(value) and value != item["placeholder"]

        if is_set:
            display = mask_value(value, item["sensitive"])
            status = "✅"
        elif item["required"]:
            display = "(未配置 ⚠️ 必填)"
            status = "❌"
            all_ok = False
        else:
            display = "(未配置，使用默认值)"
            status = "⬜"

        print(f"│  {status} {item['label']:<22} {display[:28]:<28} │")

    print("├──────────────────────────────────────────────────────┤")
    if all_ok:
        print("│  🟢 配置完整，可以运行工作流                          │")
    else:
        print("│  🔴 存在必填项未配置，请运行 python setup.py 配置      │")
    print("└──────────────────────────────────────────────────────┘\n")

    # 判断模式
    mock_llm = existing.get("MOCK_LLM", "True")
    mock_mode = existing.get("MOCK_MODE", "True")
    if mock_llm.lower() == "true":
        print("  💡 当前为 LLM Mock 模式，不会调用 DeepSeek API")
    else:
        print("  💡 当前为 LLM 真实模式，将调用 DeepSeek API (消耗额度)")

    if mock_mode.lower() == "true":
        print("  💡 当前为外部 API Mock 模式，不会调用 Notion/Figma")
    print()
    return all_ok


def run_setup():
    """交互式配置向导"""
    print()
    print("╔══════════════════════════════════════════════════════╗")
    print("║  ⚙️  AI Game Dev Studio — 配置向导                    ║")
    print("╠══════════════════════════════════════════════════════╣")
    print("║  本向导将引导你配置所有必要的 API Key 和 Token。      ║")
    print("║  配置将保存到 .env 文件中。                           ║")
    print("║  按 Enter 跳过可选项 (使用默认值/保留原值)。          ║")
    print("╚══════════════════════════════════════════════════════╝")
    print()

    existing = load_existing_env()
    new_env: dict[str, str] = {}

    for item in CONFIG_ITEMS:
        key = item["key"]
        old_value = existing.get(key, "")
        has_old = bool(old_value) and old_value != item["placeholder"]

        # 显示配置项说明
        required_tag = " [必填]" if item["required"] else " [可选]"
        print(f"  ───── {item['label']}{required_tag} ─────")
        print(f"  📝 {item['desc']}")

        if has_old:
            display_old = mask_value(old_value, item["sensitive"])
            print(f"  📌 当前值: {display_old}")
            prompt = f"  输入新值 (Enter 保留当前值): "
        else:
            print(f"  💡 示例: {item['placeholder']}")
            prompt = f"  请输入: "

        user_input = input(prompt).strip()

        if user_input:
            new_env[key] = user_input
        elif has_old:
            new_env[key] = old_value
        else:
            new_env[key] = item["placeholder"]

        print()

    # ── 智能模式推荐 ──────────────────────────────────────
    deepseek_key = new_env.get("DEEPSEEK_API_KEY", "")
    notion_token = new_env.get("NOTION_TOKEN", "")

    # 如果填写了真实的 DeepSeek Key，建议关闭 LLM Mock
    if deepseek_key and not deepseek_key.startswith("sk-your"):
        current_mock_llm = new_env.get("MOCK_LLM", "True")
        if current_mock_llm.lower() == "true":
            print("  💡 检测到你已填写 DeepSeek API Key。")
            switch = input("  是否关闭 LLM Mock 模式，使用真实 API? (y/N): ").strip()
            if switch.lower() in ("y", "yes"):
                new_env["MOCK_LLM"] = "False"
                print("  ✅ 已切换为真实 LLM 模式\n")

    # 如果填写了 Notion Token，建议关闭 Mock
    if notion_token and not notion_token.startswith("ntn_your"):
        current_mock = new_env.get("MOCK_MODE", "True")
        if current_mock.lower() == "true":
            print("  💡 检测到你已填写 Notion Token。")
            switch = input("  是否关闭外部 API Mock 模式，使用真实 Notion? (y/N): ").strip()
            if switch.lower() in ("y", "yes"):
                new_env["MOCK_MODE"] = "False"
                print("  ✅ 已切换为真实外部 API 模式\n")

    # ── 写入 .env 文件 ───────────────────────────────────
    with open(ENV_FILE, "w", encoding="utf-8") as f:
        f.write("# AI Game Dev Studio 配置文件\n")
        f.write("# 由 setup.py 自动生成，请勿手动修改敏感信息\n")
        f.write(f"# 生成时间: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        for item in CONFIG_ITEMS:
            key = item["key"]
            value = new_env.get(key, item["placeholder"])
            f.write(f"# {item['desc']}\n")
            f.write(f"{key}={value}\n\n")

    print("  ✅ 配置已保存到 .env 文件!")
    print(f"  📄 文件路径: {ENV_FILE}")
    print()

    # 检查 .gitignore 是否忽略 .env
    gitignore_path = os.path.join(os.path.dirname(ENV_FILE), ".gitignore")
    if os.path.exists(gitignore_path):
        with open(gitignore_path, "r", encoding="utf-8") as f:
            if ".env" not in f.read():
                with open(gitignore_path, "a", encoding="utf-8") as fa:
                    fa.write("\n.env\n")
                print("  📝 已将 .env 添加到 .gitignore")
    else:
        with open(gitignore_path, "w", encoding="utf-8") as f:
            f.write("# AI Game Dev Studio\n.env\noutput/\n__pycache__/\n*.pyc\n")
        print("  📝 已创建 .gitignore (忽略 .env, output/, __pycache__/)")

    print()
    # 最终检查
    check_config()


def main():
    parser = argparse.ArgumentParser(description="AI Game Dev Studio — 配置向导")
    parser.add_argument(
        "--check", "-c",
        action="store_true",
        help="仅检查当前配置状态，不进入配置流程",
    )
    args = parser.parse_args()

    if args.check:
        check_config()
    else:
        run_setup()


if __name__ == "__main__":
    main()
