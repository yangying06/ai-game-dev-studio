# 🎮 AI Game Dev Studio

> 全自动化游戏开发工作流系统 — 从「需求」到「发布」，7 个 AI Agent 协作完成全流程。

## 📋 目录

- [系统简介](#系统简介)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [如何输入需求](#如何输入需求)
- [如何验证结果](#如何验证结果)
- [项目结构](#项目结构)
- [工作流阶段](#工作流阶段)
- [框架切换](#框架切换)
- [常见问题](#常见问题)

---

## 系统简介

AI Game Dev Studio 是一个基于 DeepSeek API 的 **多 Agent 协作** 游戏开发工作流系统。

系统包含 7 个 AI Agent，覆盖 5 个开发阶段：

| 阶段 | Agent | 角色 | 产出 |
|------|-------|------|------|
| Phase 1: 策划 | Planner | 游戏策划师 | PRD 需求文档 |
| Phase 2: 设计 | Designer + UI Assembler | 设计师 + 技术美术 | 设计规格 + HTML 页面 |
| Phase 3: 开发 | Frontend Dev + Backend Dev | 前端 + 后端 | game.js + game_server.py |
| Phase 4: 测试 | Tester | QA 测试工程师 | 测试报告 (含自动修复循环) |
| Phase 5: 发布 | Publisher | 发行经理 | 发布公告 + 浏览器预览 |

### 核心特性

- 🤖 **DeepSeek API** — 支持 V3 / R1 模型
- 🔄 **测试驱动循环** — 测试不通过自动触发代码修复，最多 3 次
- 👤 **人工审批** — Phase 1 策划完成后需人工确认
- 🧪 **Mock 模式** — 无需任何 API Key 即可体验完整流程
- 🌐 **HTML 输出** — 生成可直接在浏览器中预览的页面

---

## 快速开始

### 1. 安装依赖

```bash
cd d:\learn\workflow
pip install -r requirements.txt
```

### 2. 配置环境 (可选)

```bash
# 运行交互式配置向导
python setup.py

# 或检查当前配置状态
python setup.py --check
```

> 💡 首次使用建议直接跳过此步骤 — 系统默认使用 Mock 模式，无需任何 API Key。

### 3. 运行工作流

```bash
# 方式一：命令行指定主题
python main.py --theme "太空塔防"

# 方式二：交互式输入
python main.py
# 然后根据提示输入主题
```

### 4. 查看结果

运行完成后：
- 📁 产物文件在 `output/` 目录
- 🌐 浏览器会自动打开 `output/index.html` 预览页面
- 📊 控制台输出完整的执行报告

---

## 配置说明

### 配置方式

系统通过 **3 层配置** 加载（优先级从高到低）：

1. **`.env` 文件** — 项目根目录下，通过 `python setup.py` 生成
2. **环境变量** — 系统环境变量
3. **默认值** — 代码内置默认值

### 配置项一览

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `DEEPSEEK_API_KEY` | (空) | DeepSeek API 密钥 |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | API 基础 URL |
| `DEEPSEEK_MODEL` | `deepseek-chat` | 模型名 (deepseek-chat / deepseek-reasoner) |
| `NOTION_TOKEN` | (空) | Notion Integration Token |
| `NOTION_PAGE_ID` | (空) | Notion 目标页面 ID |
| `FIGMA_TOKEN` | (空) | Figma Access Token |
| `MOCK_LLM` | `true` | 是否模拟 LLM 调用 |
| `MOCK_MODE` | `true` | 是否模拟外部 API (Notion/Figma) |
| `OUTPUT_DIR` | `output` | 产物输出目录 |
| `MAX_TEST_RETRIES` | `3` | 测试循环最大重试次数 |
| `TARGET_FRAMEWORK` | `html` | 目标输出框架 |

### Mock 模式

系统有 **两个独立的 Mock 开关**：

- **`MOCK_LLM=true`** — 模拟 DeepSeek API 调用，返回预制的高质量 Mock 数据
- **`MOCK_MODE=true`** — 模拟 Notion/Figma API 调用

两者可独立开关。例如想用真实 LLM 但不想配 Notion：
```
MOCK_LLM=false
MOCK_MODE=true
```

---

## 如何输入需求

### 输入方式

**游戏主题** 是整个工作流的唯一输入。你可以通过 3 种方式提供：

```bash
# 方式 1: 命令行参数
python main.py --theme "太空塔防"
python main.py -t "像素农场"

# 方式 2: 交互式输入
python main.py
# → 系统会提示你输入主题

# 方式 3: 环境变量 (计划中)
```

### 什么是"游戏主题"？

游戏主题是一个简短的描述，例如：
- `太空塔防` — AI 会围绕太空 + 塔防设计完整的游戏方案
- `像素农场` — 像素风格的农场经营游戏
- `末日求生` — 末世生存题材
- `武侠修仙` — 中国风仙侠题材
- `赛博朋克射击` — 赛博朋克风格 FPS

### 工作流中的人工审批

在 **Phase 1 (策划)** 完成后，系统会暂停等待你的审批：

```
  📋 PRD 已生成，请审阅:
  ────────────────────────
  (PRD 内容展示)
  ────────────────────────
  ✋ 请审批 PRD (输入 'approved' 或 'y' 通过，其他输入将作为修改意见返回给策划师):
  >>> approved     ← 输入这个通过
  >>> y            ← 或者输入这个
  >>> 加一个排行榜功能  ← 输入修改意见，AI 会修改后重新提交
```

---

## 如何验证结果

### 自动验证

运行完成后，系统会 **自动打开浏览器** 预览 `output/index.html`。

### 手动验证

```bash
# 直接在浏览器中打开
start output/index.html          # Windows
open output/index.html           # macOS
xdg-open output/index.html      # Linux
```

### 产物文件

| 文件 | 说明 |
|------|------|
| `output/index.html` | 游戏主界面 HTML 页面 |
| `output/game.js` | 前端交互逻辑脚本 |
| `output/game_server.py` | 后端 API 服务器 (FastAPI) |

### 启动后端服务器 (可选)

如果想体验前后端完整交互：

```bash
cd output
pip install fastapi uvicorn
uvicorn game_server:app --reload
```

然后刷新浏览器中的 index.html 页面，前端会自动连接后端 API。

---

## 项目结构

```
workflow/
├── main.py              # 入口文件 (CLI)
├── setup.py             # 交互式配置向导
├── config.py            # 配置加载 (.env → 环境变量 → 默认值)
├── orchestrator.py      # 核心编排器 — 管理 5 阶段工作流
├── llm_client.py        # DeepSeek API 客户端 + Mock 数据
├── models.py            # Pydantic 数据模型
├── requirements.txt     # Python 依赖
├── .env                 # 环境配置文件 (setup.py 生成，git 忽略)
├── .gitignore           # Git 忽略规则
│
├── agents/              # 7 个 AI Agent
│   ├── __init__.py
│   ├── base_agent.py    # Agent 抽象基类
│   ├── planner.py       # Phase 1: 策划师
│   ├── designer.py      # Phase 2a: 设计师
│   ├── ui_assembler.py  # Phase 2b: UI 技术美术
│   ├── frontend_dev.py  # Phase 3a: 前端开发
│   ├── backend_dev.py   # Phase 3b: 后端开发
│   ├── tester.py        # Phase 4: 测试工程师
│   └── publisher.py     # Phase 5: 发行经理
│
├── tools/               # 外部工具集成
│   ├── __init__.py
│   ├── notion_tool.py   # Notion API 工具
│   └── figma_tool.py    # Figma API 工具 (Stub)
│
├── output/              # 产物输出目录
│   ├── index.html       # 生成的游戏页面
│   ├── game.js          # 生成的前端脚本
│   └── game_server.py   # 生成的后端服务
│
└── docs/                # 技术文档
    └── architecture.md  # 系统架构文档
```

---

## 工作流阶段

```
┌─────────────────────────────────────────────────────────────┐
│                    AI Game Dev Studio                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  用户输入主题                                                │
│       │                                                     │
│       ▼                                                     │
│  ╔═══════════════╗                                          │
│  ║ Phase 1: 策划  ║ → Planner Agent → PRD → 人工审批 ✋      │
│  ╚═══════════════╝                                          │
│       │ (approved)                                          │
│       ▼                                                     │
│  ╔═══════════════╗                                          │
│  ║ Phase 2: 设计  ║ → Designer → UI Assembler → index.html  │
│  ╚═══════════════╝                                          │
│       │                                                     │
│       ▼                                                     │
│  ╔═══════════════╗                                          │
│  ║ Phase 3: 开发  ║ → Frontend Dev (game.js)                 │
│  ║               ║ → Backend Dev (game_server.py)           │
│  ╚═══════════════╝                                          │
│       │                                                     │
│       ▼                                                     │
│  ╔═══════════════╗     ┌───────┐                            │
│  ║ Phase 4: 测试  ║ ←→ │ 修复   │ (最多 3 次循环)            │
│  ╚═══════════════╝     └───────┘                            │
│       │                                                     │
│       ▼                                                     │
│  ╔═══════════════╗                                          │
│  ║ Phase 5: 发布  ║ → Publisher → 浏览器预览 🌐               │
│  ╚═══════════════╝                                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 框架切换

当前默认输出 **HTML** 格式（可直接在浏览器中验证）。

后续计划支持更多框架：

| 框架 | TARGET_FRAMEWORK | 状态 |
|------|------------------|------|
| HTML/CSS/JS | `html` | ✅ 已支持 |
| Unity (C#) | `unity` | 🔮 计划中 |
| Cocos Creator | `cocos` | 🔮 计划中 |
| Godot (GDScript) | `godot` | 🔮 计划中 |

切换框架后，UI Assembler、Frontend Dev、Tester 会自动适配对应的技术栈。

---

## 常见问题

### Q: 不配置任何 API Key 也能运行吗？

**可以。** 系统默认启用 Mock 模式(`MOCK_LLM=true`, `MOCK_MODE=true`)，所有 AI 调用和外部 API 调用都使用预制的模拟数据。

### Q: 运行报错 `ModuleNotFoundError`？

请确保已安装依赖：
```bash
pip install -r requirements.txt
```

### Q: 如何使用真实的 DeepSeek API？

1. 在 [DeepSeek 平台](https://platform.deepseek.com/) 获取 API Key
2. 运行 `python setup.py`，输入 API Key
3. 将 `MOCK_LLM` 设为 `false`

### Q: 生成的 HTML 页面打开是空白？

检查 `output/` 目录下是否同时存在 `index.html` 和 `game.js`。HTML 页面依赖 game.js 提供交互逻辑。

### Q: 如何跳过人工审批？

目前人工审批是策划阶段的核心机制，不建议跳过。在 Mock 模式下，直接输入 `y` 即可快速通过。

---

## 许可

MIT License
