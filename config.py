"""
AI Game Dev Studio - 全局配置
============================
优先从 .env 文件读取，其次从环境变量读取，最后使用默认值。
Mock 模式开关允许在无真实 API 的情况下完整运行工作流。

首次使用请运行: python setup.py
"""

import os

# ── 加载 .env 文件 ─────────────────────────────────────────────────
_ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")


def _load_env_file() -> dict:
    """从 .env 文件加载配置（不依赖 python-dotenv 库）"""
    env = {}
    if os.path.exists(_ENV_FILE):
        with open(_ENV_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, _, value = line.partition("=")
                    env[key.strip()] = value.strip().strip('"').strip("'")
    return env


_file_env = _load_env_file()


def _get(key: str, default: str = "") -> str:
    """获取配置值：.env 文件 > 环境变量 > 默认值"""
    return _file_env.get(key, os.getenv(key, default))


# ── DeepSeek LLM 配置 ──────────────────────────────────────────────
DEEPSEEK_API_KEY: str = _get("DEEPSEEK_API_KEY", "sk-your-deepseek-api-key")
DEEPSEEK_BASE_URL: str = _get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL: str = _get("DEEPSEEK_MODEL", "deepseek-chat")

# ── Notion 配置 ────────────────────────────────────────────────────
NOTION_TOKEN: str = _get("NOTION_TOKEN", "ntn_your-notion-token")
NOTION_PAGE_ID: str = _get("NOTION_PAGE_ID", "your-notion-page-id")

# ── Figma 配置 (预留) ─────────────────────────────────────────────
FIGMA_TOKEN: str = _get("FIGMA_TOKEN", "figd_your-figma-token")

# ── GitHub 配置 ────────────────────────────────────────────────────
GITHUB_TOKEN: str = _get("GITHUB_TOKEN", "")
GITHUB_OWNER: str = _get("GITHUB_OWNER", "")
GITHUB_REPO: str = _get("GITHUB_REPO", "")

# ── Mock 模式开关 ──────────────────────────────────────────────────
# MOCK_LLM=True  → 不调用 DeepSeek，返回预设模拟内容
# MOCK_MODE=True → 不调用 Notion/Figma 等外部 API，使用模拟数据
MOCK_LLM: bool = _get("MOCK_LLM", "True").lower() in ("true", "1", "yes")
MOCK_MODE: bool = _get("MOCK_MODE", "True").lower() in ("true", "1", "yes")

# ── 输出目录 ───────────────────────────────────────────────────────
OUTPUT_DIR: str = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")

# ── 测试循环最大重试次数 ───────────────────────────────────────────
MAX_TEST_RETRIES: int = 3

# ── 目标框架 ───────────────────────────────────────────────────────
# 支持: "html" (默认, 可直接浏览器打开验证) | "unity" | "cocos"
TARGET_FRAMEWORK: str = _get("TARGET_FRAMEWORK", "html")
