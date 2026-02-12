# AI Game Dev Studio — 技术文档

> **版本**: 1.0.0 · **更新日期**: 2026-02-09 · **作者**: AI Game Dev Studio Team

---

## 目录

1. [项目概述](#1-项目概述)
2. [系统架构](#2-系统架构)
3. [目录结构](#3-目录结构)
4. [环境配置](#4-环境配置)
5. [核心模块详解](#5-核心模块详解)
6. [Agent 体系](#6-agent-体系)
7. [外部工具集成](#7-外部工具集成)
8. [数据模型](#8-数据模型)
9. [工作流引擎](#9-工作流引擎)
10. [实时仪表板](#10-实时仪表板)
11. [Mock 系统](#11-mock-系统)
12. [产物输出](#12-产物输出)
13. [部署与运行](#13-部署与运行)
14. [扩展指南](#14-扩展指南)
15. [FAQ](#15-faq)

---

## 1. 项目概述

### 1.1 项目定位

AI Game Dev Studio 是一套 **全自动化游戏开发工作流系统**，基于 **Agent Orchestration Pattern**（智能体编排模式），通过 7 个 AI Agent 协作，实现从一句话主题输入到完整可玩 HTML5 游戏产物输出的端到端自动化。

### 1.2 核心能力

| 能力 | 描述 |
|------|------|
| **自然语言驱动** | 输入一个游戏主题（如 "经典俄罗斯方块"），系统自动完成全部开发流程 |
| **5 阶段工作流** | 策划 → 设计 → 开发 → 测试 → 发布，每个阶段由专职 Agent 执行 |
| **Human-in-the-Loop** | 策划阶段支持人工审批，可修改 PRD 后继续 |
| **自动缺陷修复** | 测试失败时自动触发 Dev Agent 修复循环，最多 3 轮 |
| **多平台集成** | 集成 DeepSeek LLM、Notion（PRD 文档）、Figma（设计图）、GitHub（代码发布） |
| **实时可视化** | SSE 驱动的 Dashboard 仪表板，实时展示每个 Agent 的执行状态和日志 |
| **双 Mock 模式** | LLM Mock + 外部 API Mock 可独立控制，支持离线开发和演示 |

### 1.3 技术栈

```
┌─────────────────────────────────────────────────────────┐
│  语言           Python 3.12+                            │
│  LLM            DeepSeek Chat (OpenAI SDK 兼容)         │
│  数据验证        Pydantic v2                             │
│  文档管理        Notion API (notion-client)               │
│  设计工具        Figma REST API                          │
│  版本控制        GitHub (MCP + git CLI)                   │
│  前端产物        HTML5 Canvas + Vanilla JavaScript        │
│  后端产物        FastAPI (Python)                         │
│  仪表板          内置 HTTP Server + SSE + 原生 HTML/JS    │
└─────────────────────────────────────────────────────────┘
```

### 1.4 依赖项

```txt
openai>=1.12.0        # DeepSeek API 客户端 (OpenAI 兼容)
notion-client>=2.2.0  # Notion API 客户端
pydantic>=2.6.0       # 数据模型验证
```

> 零前端依赖：Dashboard 和游戏产物均使用原生 HTML/CSS/JS，无 npm、无构建工具。

---

## 2. 系统架构

### 2.1 高层架构图

```
┌───────────────────────────────────────────────────────────────┐
│                        用户入口                                │
│         ┌──────────┐       ┌──────────────┐                   │
│         │ main.py  │       │ dashboard.py │                   │
│         │  (CLI)   │       │ (Web UI+SSE) │                   │
│         └────┬─────┘       └──────┬───────┘                   │
│              │                    │                            │
│              └──────┬─────────────┘                            │
│                     ▼                                          │
│           ┌─────────────────┐                                  │
│           │  Orchestrator   │ ← 核心编排器                      │
│           │  (5阶段工作流)   │                                  │
│           └─────────┬───────┘                                  │
│                     │                                          │
│    ┌────────────────┼────────────────┐                         │
│    ▼                ▼                ▼                          │
│ ┌──────┐     ┌───────────┐    ┌──────────┐                    │
│ │Agent │ ... │  Agent N  │    │EventBus  │ ← 事件总线          │
│ │  1   │     │           │    │(Singleton)│                    │
│ └──┬───┘     └─────┬─────┘    └──────────┘                    │
│    │               │                                           │
│    └───────┬───────┘                                           │
│            ▼                                                   │
│  ┌───────────────────┐    ┌───────────┐   ┌───────────┐       │
│  │    LLMClient      │    │NotionTool │   │FigmaTool  │       │
│  │ (DeepSeek / Mock) │    │ (读写PRD) │   │(设计规格)  │       │
│  └───────────────────┘    └───────────┘   └───────────┘       │
│                                                                │
│  ┌──────────────────────────────────────────────────────┐     │
│  │               WorkflowState (Pydantic)               │     │
│  │     全局共享状态对象，Agent 间透明传递                    │     │
│  └──────────────────────────────────────────────────────┘     │
└───────────────────────────────────────────────────────────────┘
```

### 2.2 设计原则

| 原则 | 实现方式 |
|------|---------|
| **单一职责** | 每个 Agent 只负责一个阶段的工作，互不耦合 |
| **共享状态** | Agent 间通过 `WorkflowState` 对象传递数据，非消息队列 |
| **依赖注入** | LLMClient 由 Orchestrator 创建并注入到每个 Agent |
| **事件驱动** | EventBus 单例模式，Agent 日志 → SSE → Dashboard 实时更新 |
| **优雅降级** | JSON 解析失败时返回默认结构；外部 API 失败不阻塞工作流 |
| **零第三方前端** | 仪表板和产物均使用原生 Web 技术，无打包构建步骤 |

### 2.3 数据流

```
Theme (用户输入)
    │
    ▼
┌─────────┐   PRDDocument    ┌──────────┐   DesignSpec    ┌──────────────┐
│ Planner ├─────────────────►│ Designer ├────────────────►│ UIAssembler  │
│  Agent  │                  │  Agent   │                 │    Agent     │
└─────────┘                  └──────────┘                 └──────┬───────┘
    │ write                       │ write                        │ index.html
    ▼ Notion                      ▼ Figma                        │
┌─────────┐                  ┌──────────┐                        ▼
│ Notion  │                  │  Figma   │                 ┌──────────────┐
│  Page   │                  │  File    │                 │ FrontendDev  │
└─────────┘                  └──────────┘                 │    Agent     │
                                                          └──────┬───────┘
                                                                 │ game.js
                                                                 ▼
                                                          ┌──────────────┐
                                                          │ BackendDev   │
                                                          │    Agent     │
                                                          └──────┬───────┘
                                                                 │ game_server.py
                                                                 ▼
                                                    ┌─────────────────────┐
                                                    │   TesterAgent       │
                                                    │ (pass/fail循环)     │
                                                    └──────────┬──────────┘
                                                               │
                                                               ▼
                                                    ┌─────────────────────┐
                                                    │  PublisherAgent     │
                                                    │ (GitHub + Links)    │
                                                    └─────────────────────┘
```

---

## 3. 目录结构

```
d:\learn\workflow\
│
├── .env                          # 环境变量配置（敏感信息）
├── config.py                     # 全局配置加载器 (73行)
├── models.py                     # Pydantic 数据模型定义 (70行)
├── llm_client.py                 # DeepSeek LLM 客户端 + Mock 系统 (567行)
├── orchestrator.py               # 核心编排器 (154行)
├── event_bus.py                  # 线程安全事件总线 Singleton (139行)
├── dashboard.py                  # 可视化仪表板 HTTP 服务器 (187行)
├── main.py                       # CLI 入口 (97行)
├── setup.py                      # 交互式配置向导 (270行)
├── start.py                      # 一键启动器 (53行)
├── start.bat                     # Windows 双击启动 (7行)
├── requirements.txt              # Python 依赖声明
├── README.md                     # 项目说明文档
│
├── agents/                       # 7个 AI Agent
│   ├── __init__.py               # 模块导出
│   ├── base_agent.py             # Agent 抽象基类 (57行)
│   ├── planner.py                # Phase 1: 策划 Agent (149行)
│   ├── designer.py               # Phase 2a: 设计 Agent (154行)
│   ├── ui_assembler.py           # Phase 2b: UI拼接 Agent (85行)
│   ├── frontend_dev.py           # Phase 3a: 前端开发 Agent (101行)
│   ├── backend_dev.py            # Phase 3b: 后端开发 Agent (93行)
│   ├── tester.py                 # Phase 4: 测试 Agent (112行)
│   └── publisher.py              # Phase 5: 发布 Agent (241行)
│
├── tools/                        # 外部工具集成
│   ├── __init__.py               # 导出接口
│   ├── notion_tool.py            # Notion API 封装 (170行)
│   └── figma_tool.py             # Figma API 封装 (229行)
│
├── docs/                         # 文档目录
│   ├── architecture.md           # 系统架构文档
│   └── technical.md              # 技术文档（本文件）
│
├── static/                       # 静态资源
│   └── dashboard.html            # Dashboard 前端页面 (606行)
│
└── output/                       # 工作流输出产物
    ├── index.html                # 游戏主页面
    ├── game.js                   # 前端游戏引擎
    ├── game_server.py            # 后端 API 服务器
    └── design_spec.json          # UI 设计规格
```

**源代码统计**: ~3,962 行 Python/HTML · 产物代码 ~1,491 行

---

## 4. 环境配置

### 4.1 配置加载链

```
.env 文件  ──►  环境变量  ──►  代码默认值
 (最高优先)     (次优先)       (兜底)
```

配置加载在 `config.py` 中通过 `_load_env_file()` 手工解析 `.env` 文件，**不依赖 `python-dotenv`** 等第三方库。

### 4.2 配置项一览

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `DEEPSEEK_API_KEY` | str | `""` | DeepSeek API 密钥 |
| `DEEPSEEK_BASE_URL` | str | `https://api.deepseek.com` | API 基础 URL |
| `DEEPSEEK_MODEL` | str | `deepseek-chat` | 模型名称 |
| `NOTION_TOKEN` | str | `""` | Notion Integration Token |
| `NOTION_PAGE_ID` | str | `""` | Notion 目标页面 ID |
| `FIGMA_TOKEN` | str | `""` | Figma Personal Access Token |
| `GITHUB_OWNER` | str | `""` | GitHub 用户名/组织名 |
| `GITHUB_REPO` | str | `""` | GitHub 仓库名 |
| `MOCK_LLM` | bool | `true` | 是否模拟 LLM 调用 |
| `MOCK_MODE` | bool | `true` | 是否模拟外部 API (Notion/Figma) |
| `OUTPUT_DIR` | str | `output` | 产物输出目录 |
| `MAX_TEST_RETRIES` | int | `3` | 测试修复最大重试次数 |
| `TARGET_FRAMEWORK` | str | `html` | 目标框架 (`html` / `unity` / `cocos`) |

### 4.3 快速配置

**方式一：交互式向导**

```bash
python setup.py
```

**方式二：手动编辑 `.env`**

```env
DEEPSEEK_API_KEY=sk-your-api-key
DEEPSEEK_MODEL=deepseek-chat
NOTION_TOKEN=ntn_your-token
NOTION_PAGE_ID=your-page-id
FIGMA_TOKEN=figd_your-token
GITHUB_OWNER=your-username
GITHUB_REPO=your-repo
MOCK_LLM=false
MOCK_MODE=false
```

### 4.4 四种运行模式

| MOCK_LLM | MOCK_MODE | 场景 |
|----------|-----------|------|
| `true` | `true` | **演示模式** — 完全离线，无需任何 API Key |
| `true` | `false` | **工具测试** — 使用模拟 LLM 输出，但真实写入 Notion/Figma |
| `false` | `true` | **LLM 测试** — 真实 LLM 调用，但不写入外部平台 |
| `false` | `false` | **生产模式** — 全部真实调用 |

---

## 5. 核心模块详解

### 5.1 config.py — 全局配置

```python
# 配置加载器核心逻辑
_file_env = _load_env_file()     # 读取 .env → dict

def _get(key: str, default: str = "") -> str:
    """获取配置值: .env > 环境变量 > 默认值"""
    return _file_env.get(key, os.getenv(key, default))
```

所有配置项在模块级别定义为常量，整个应用通过 `import config` 直接使用。

### 5.2 llm_client.py — LLM 客户端

这是系统中最大的单文件（567 行），包含两部分：

**真实模式 (~30%)**：

```python
class LLMClient:
    def __init__(self):
        if not config.MOCK_LLM:
            self._client = openai.OpenAI(
                api_key=config.DEEPSEEK_API_KEY,
                base_url=config.DEEPSEEK_BASE_URL
            )

    def chat(self, system_prompt, user_prompt, temperature=0.7,
             theme="", max_tokens=4096) -> str:
        # 真实调用 DeepSeek API
        response = self._client.chat.completions.create(
            model=config.DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content
```

**Mock 模式 (~70%)**：

通过 `system_prompt` 中的关键词匹配对应 Agent，返回预设的模拟数据：

| 关键词 | 匹配 Agent | 返回内容 |
|--------|-----------|---------|
| `策划师` / `制作人` | PlannerAgent | 完整 PRD JSON |
| `设计师` / `UI` | DesignerAgent | DesignSpec JSON |
| `技术美术` | UIAssemblerAgent | HTML 模板 |
| `前端` / `JavaScript` | FrontendDevAgent | game.js 代码 |
| `后端` / `Python` | BackendDevAgent | FastAPI 代码 |
| `QA` / `测试` | TesterAgent | TestReport JSON |
| `发行` / `市场` | PublisherAgent | 发布文案 |

### 5.3 event_bus.py — 事件总线

线程安全的 Singleton 模式，是 Dashboard 实时更新的基础：

```python
class EventBus:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
        return cls._instance
```

**核心 API**:

| 方法 | 说明 |
|------|------|
| `register_agent(name, role, icon)` | 注册 Agent 到状态表 |
| `agent_start(name)` | 标记 Agent 开始执行 |
| `agent_log(name, message)` | 追加 Agent 日志 |
| `agent_done(name)` | 标记 Agent 完成 |
| `agent_error(name, error)` | 标记 Agent 出错 |
| `set_phase(phase)` | 设置当前工作流阶段 |
| `set_workflow_status(status)` | 设置工作流状态 (idle/running/done/error) |
| `subscribe()` → Queue | 订阅事件流，返回一个 Queue |
| `unsubscribe(queue)` | 取消订阅 |
| `get_state()` → dict | 获取完整状态快照 |

**事件广播机制**:

```
Agent.log() ──► EventBus._emit() ──► Queue(s) ──► SSE ──► Browser
```

### 5.4 orchestrator.py — 核心编排器

```python
class Orchestrator:
    def __init__(self, auto_approve=False):
        self.bus = EventBus()
        self.llm = LLMClient()
        self.notion = NotionTool()

        # 初始化 7 个 Agent 并注入 LLM 客户端
        self.planner = PlannerAgent(self.llm)
        self.designer = DesignerAgent(self.llm)
        # ... 其余 Agent

        # 注册到 EventBus
        for agent in [self.planner, self.designer, ...]:
            self.bus.register_agent(agent.name, agent.role, agent.icon)

    def run(self, theme: str) -> WorkflowState:
        state = WorkflowState(theme=theme)

        # Phase 1: Planning
        state = self.planner.execute(state)

        # Phase 2: Design
        state = self.designer.execute(state)
        state = self.ui_assembler.execute(state)

        # Phase 3: Development
        state = self.frontend_dev.execute(state)
        state = self.backend_dev.execute(state)

        # Phase 4: Testing (循环修复)
        state = self._testing_loop(state)

        # Phase 5: Publishing
        state = self.publisher.execute(state)

        return state
```

**测试修复循环**:

```
              ┌────────────────────────────────────┐
              │            _testing_loop            │
              │                                    │
              │   ┌─────────┐                      │
              │   │ Tester  │ ◄──────────────┐    │
              │   └────┬────┘                │    │
              │        │                     │    │
              │   passed?                    │    │
              │   ├── Yes → 退出循环          │    │
              │   └── No                     │    │
              │        │                     │    │
              │   retry < MAX?               │    │
              │   ├── Yes → FrontendDev ─────┘    │
              │   │         BackendDev             │
              │   └── No → 强制退出                │
              └────────────────────────────────────┘
```

---

## 6. Agent 体系

### 6.1 基类 — BaseAgent

```python
class BaseAgent(ABC):
    name: str       # Agent 名称
    role: str       # 角色描述
    icon: str       # Emoji 图标

    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    @abstractmethod
    def execute(self, state: WorkflowState) -> WorkflowState:
        """执行 Agent 工作，返回更新后的状态"""
        ...

    def log(self, message: str):
        """打印日志 + 发送到 EventBus"""
        print(f"  [{self.icon} {self.name}] {message}")
        EventBus().agent_log(self.name, message)

    def log_header(self):
        """打印 Agent 启动标题"""
        ...
```

### 6.2 Agent 执行模式

每个 Agent 遵循统一的执行模式：

```
1. log_header()                    // 打印启动标题
2. 从 state 读取前序 Agent 产出     // PRD、DesignSpec 等
3. 构建 system_prompt + user_prompt // 基于角色定位
4. self.llm_client.chat(...)       // 调用 LLM
5. 解析 LLM 输出                    // JSON / 代码 / 文本
6. 清理输出                         // 去除 Markdown 标记
7. 写入文件 / 调用外部 API           // 持久化产出
8. 更新 state 并返回                 // 传递给下一个 Agent
```

### 6.3 各 Agent 详解

#### Phase 1 — PlannerAgent (策划)

| 属性 | 值 |
|------|------|
| 文件 | `agents/planner.py` (149 行) |
| 角色 | 资深游戏策划师和制作人 |
| 输入 | `theme` (游戏主题) |
| 输出 | `PRDDocument` |
| 外部集成 | Notion (写入 PRD) |
| 特殊逻辑 | Human-in-the-Loop 审批循环 |

**审批流程**:

```
LLM 生成 PRD
    │
    ▼
打印 PRD 摘要
    │
    ▼
input("approve / modify / regenerate?")
    ├── approve → 继续
    ├── modify → 用户输入修改意见 → LLM 重新生成 → 回到审批
    └── regenerate → LLM 重新生成 → 回到审批
```

> Dashboard 模式下 `auto_approve=True`，自动跳过审批。

#### Phase 2a — DesignerAgent (设计)

| 属性 | 值 |
|------|------|
| 文件 | `agents/designer.py` (154 行) |
| 角色 | 游戏 UI/UX 设计师 |
| 输入 | `PRDDocument` |
| 输出 | `DesignSpec` + `design_spec.json` |
| 外部集成 | Figma (写入设计规格) |
| 特殊逻辑 | JSON 解析降级（失败时返回默认 DesignSpec） |

**输出格式**: LLM 返回 JSON 结构，解析为 `DesignSpec`，同时保存到 `output/design_spec.json`。

#### Phase 2b — UIAssemblerAgent (UI 拼接)

| 属性 | 值 |
|------|------|
| 文件 | `agents/ui_assembler.py` (85 行) |
| 角色 | 技术美术 / UI 工程师 |
| 输入 | `DesignSpec` |
| 输出 | `index.html` |
| 特殊逻辑 | `max_tokens=6000`，`_clean_html()` 清理 Markdown 代码块 |

**Prompt 优化要点**:
- 要求 CSS 保持精简（避免 token 浪费）
- 必须包含完整的 `<body>` 和 `</html>` 结束标签
- 输出需包含 `<script src="game.js">` 引用

#### Phase 3a — FrontendDevAgent (前端开发)

| 属性 | 值 |
|------|------|
| 文件 | `agents/frontend_dev.py` (101 行) |
| 角色 | 资深游戏前端开发工程师 |
| 输入 | `PRDDocument` + `DesignSpec` + (bug report) |
| 输出 | `game.js` |
| 特殊逻辑 | 修复模式注入 bug 上下文，`_clean_code()` 去除 Markdown |

**修复模式**:
当 `state.test_report` 标记测试失败时，Agent 的 prompt 中会注入 bug 列表和修复建议，而非从头生成。

#### Phase 3b — BackendDevAgent (后端开发)

| 属性 | 值 |
|------|------|
| 文件 | `agents/backend_dev.py` (93 行) |
| 角色 | 后端开发工程师 |
| 输入 | `PRDDocument` + (bug report) |
| 输出 | `game_server.py` (FastAPI) |
| 特殊逻辑 | 修复模式，代码清理 |

#### Phase 4 — TesterAgent (测试)

| 属性 | 值 |
|------|------|
| 文件 | `agents/tester.py` (112 行) |
| 角色 | QA 测试工程师 |
| 输入 | `frontend_code` + `backend_code` + `PRDDocument` |
| 输出 | `TestReport` |
| 特殊逻辑 | 5 维度静态分析 + JSON 解析降级 |

**测试维度**:

1. **代码完整性** — 关键函数/类是否存在
2. **功能覆盖** — PRD features 是否都有对应实现
3. **错误处理** — try/catch 覆盖率
4. **安全性** — XSS/注入风险
5. **性能** — 循环复杂度、内存泄漏风险

**输出结构**:
```json
{
  "passed": true,
  "issues": ["问题1", "问题2"],
  "suggestions": ["建议1", "建议2"]
}
```

#### Phase 5 — PublisherAgent (发布)

| 属性 | 值 |
|------|------|
| 文件 | `agents/publisher.py` (241 行) |
| 角色 | 游戏发行经理 |
| 输入 | `PRDDocument` + 全部产物 |
| 输出 | 发布公告 + GitHub 推送 + 链接汇总 |
| 特殊逻辑 | `_push_to_github()`, `_collect_links()`, 浏览器自动预览 |

**发布流程**:

```
1. 扫描 output/ 列出产物清单
2. _push_to_github()  ──► git add/commit/push
3. _collect_links()   ──► GitHub + Notion + Figma 链接
4. LLM 生成发布文案
5. 打印格式化发布公告 (含所有链接)
6. _open_browser_preview()  ──► 自动打开 index.html
```

---

## 7. 外部工具集成

### 7.1 Notion — PRD 文档管理

**文件**: `tools/notion_tool.py` (170 行)

```python
class NotionTool:
    def write_prd(self, page_id: str, prd: PRDDocument):
        """
        写入 PRD 到 Notion 页面
        1. 获取并删除页面现有 blocks
        2. 构建 Notion block 数组
        3. 写入新 blocks
        """

    def read_prd(self, page_id: str) -> str:
        """从 Notion 页面读取 PRD 纯文本"""

    def _build_notion_blocks(self, prd: PRDDocument) -> list:
        """PRDDocument → Notion block 数组
        支持: heading_2, paragraph, bulleted_list_item
        """
```

**Block 映射**:

| PRD 字段 | Notion Block 类型 |
|----------|------------------|
| title | heading_1 |
| 各章节标题 | heading_2 |
| overview / core_gameplay | paragraph |
| features / user_stories | bulleted_list_item |
| acceptance_criteria | bulleted_list_item |

### 7.2 Figma — 设计规格管理

**文件**: `tools/figma_tool.py` (229 行)

| 函数 | 说明 |
|------|------|
| `write_to_figma(design_spec)` | 将设计规格摘要作为 Comment 写入 Figma 文件 |
| `read_from_figma(file_key)` | 读取 Figma 文件元信息 (名称、修改时间等) |
| `register_diagram(name, url, id)` | 注册 MCP FigJam 生成的图表 |
| `get_diagrams()` | 获取已注册的 FigJam 图表列表 |
| `_build_spec_summary(spec)` | 将 DesignSpec 转为人类可读摘要文本 |
| `_get_user_and_file()` | 调用 Figma API 获取当前用户和可写文件 |
| `_post_comment(file_key, msg)` | 调用 `POST /v1/files/{key}/comments` |

**Figma API 调用链**:

```
write_to_figma(design_spec)
    │
    ├── _build_spec_summary()       // 构建设计摘要文本
    ├── _get_user_and_file()        // GET /v1/me → 获取用户信息
    │                               // GET /v1/files/... → 查找可写文件
    └── _post_comment(file_key, msg) // POST /v1/files/{key}/comments
```

### 7.3 GitHub — 代码发布

**集成方式**: PublisherAgent 中通过 `subprocess` 调用 git CLI。

```python
def _push_to_github(self) -> str:
    """
    1. 检查 GITHUB_OWNER + GITHUB_REPO 配置
    2. 初始化 git (如果需要)
    3. git add output/ start.py start.bat
    4. git commit -m "Auto publish: {timestamp}"
    5. git push -u origin main --force
    """
```

> 首次使用建议通过 VS Code MCP 工具创建仓库，后续 Publisher 自动推送更新。

---

## 8. 数据模型

所有模型基于 **Pydantic v2** BaseModel，提供自动验证和序列化。

### 8.1 模型关系图

```
WorkflowState (工作流全局状态)
├── phase: str
├── theme: str
├── prd: PRDDocument ─────────────────────┐
│   ├── title, theme, overview            │
│   ├── core_gameplay                     │
│   ├── features: list[str]              │
│   ├── user_stories: list[str]          │
│   └── acceptance_criteria: list[str]   │
├── design: DesignSpec ───────────────────┤
│   ├── components: list[UIComponent]    │
│   │   └── name, type, position, size   │
│   ├── color_scheme: dict               │
│   ├── layout: str                      │
│   └── style_notes: str                 │
├── frontend_code: str                    │
├── backend_code: str                     │
├── test_report: TestReport ──────────────┤
│   ├── passed: bool                     │
│   ├── issues: list[str]               │
│   └── suggestions: list[str]          │
├── all_artifacts: list[CodeArtifact] ────┤
│   └── filename, language, content, agent│
└── retry_count: int                      │
```

### 8.2 字段详解

**WorkflowState** — 工作流全局状态，贯穿整个 Agent 链：

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `phase` | str | `"init"` | 当前阶段名 |
| `theme` | str | `""` | 游戏主题 |
| `prd` | PRDDocument \| None | `None` | 产品需求文档 |
| `design` | DesignSpec \| None | `None` | 设计规格 |
| `prefab_content` | str | `""` | UI 预制内容 (HTML) |
| `frontend_code` | str | `""` | 前端代码 |
| `backend_code` | str | `""` | 后端代码 |
| `test_report` | TestReport \| None | `None` | 测试报告 |
| `retry_count` | int | `0` | 当前重试次数 |
| `all_artifacts` | list[CodeArtifact] | `[]` | 所有生成的代码文件 |

---

## 9. 工作流引擎

### 9.1 阶段与 Agent 映射

| 阶段 | Agent | 输入 | 输出 | 外部 API |
|------|-------|------|------|---------|
| Phase 1: Planning | PlannerAgent | theme | PRDDocument | Notion |
| Phase 2a: Design | DesignerAgent | PRD | DesignSpec + design_spec.json | Figma |
| Phase 2b: UI Assembly | UIAssemblerAgent | DesignSpec | index.html | — |
| Phase 3a: Frontend Dev | FrontendDevAgent | PRD + Design | game.js | — |
| Phase 3b: Backend Dev | BackendDevAgent | PRD | game_server.py | — |
| Phase 4: Testing | TesterAgent | code + PRD | TestReport | — |
| Phase 5: Publishing | PublisherAgent | PRD + artifacts | 发布公告 | GitHub |

### 9.2 错误处理策略

| 场景 | 处理方式 |
|------|---------|
| LLM 返回非 JSON | 尝试正则提取 `{...}` + 降级为默认结构 |
| LLM 代码被 Markdown 包裹 | `_clean_code()` / `_clean_html()` 去除 \`\`\` 标记 |
| Notion API 调用失败 | 打印警告，不阻塞工作流 |
| Figma API 无可写文件 | 打印警告，设计规格仅保存本地 |
| GitHub push 失败 | 打印警告，仍输出仓库链接 |
| 测试失败 | 触发修复循环，最多 `MAX_TEST_RETRIES` 次 |

### 9.3 Human-in-the-Loop

仅在 Phase 1 (策划) 中启用：

- **CLI 模式** (`main.py`): `input()` 阻塞等待用户输入
  - `approve` / `y` — 批准 PRD
  - `modify` — 输入修改意见，LLM 重新生成
  - `regenerate` — 完全重新生成
- **Dashboard 模式** (`dashboard.py`): `auto_approve=True`，自动跳过

---

## 10. 实时仪表板

### 10.1 架构

```
┌──────────────────┐     HTTP      ┌──────────────────┐
│  Browser         │◄────────────►│  DashboardHandler  │
│  dashboard.html  │   GET /      │  (Python HTTP)     │
│                  │   GET /events │                    │
│  EventSource     │◄─── SSE ────│                    │
│  (JS)            │              │                    │
└──────────────────┘              └────────┬───────────┘
                                           │
                                  ┌────────▼───────────┐
                                  │     EventBus        │
                                  │  (queue.Queue)      │
                                  └────────▲───────────┘
                                           │
                                  ┌────────┴───────────┐
                                  │   Orchestrator      │
                                  │    → Agent.log()    │
                                  └────────────────────┘
```

### 10.2 路由表

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 返回 `static/dashboard.html` |
| GET | `/events` | SSE 事件流 (text/event-stream) |
| GET | `/api/status` | 当前状态 JSON 快照 |
| GET | `/api/auto-theme` | 获取自动启动的默认主题 |
| POST | `/api/start` | 启动工作流 (JSON body: `{"theme": "..."}`) |

### 10.3 SSE 事件格式

```
data: {"type": "agent_log", "agent": "Planner", "message": "正在生成PRD...", "timestamp": 1700000000}

data: {"type": "phase_change", "phase": "design", "timestamp": 1700000001}

data: {"type": "workflow_status", "status": "done", "timestamp": 1700000002}
```

### 10.4 启动方式

```bash
# 指定主题自动启动工作流
python dashboard.py --theme "经典俄罗斯方块" --port 9527

# 仅启动 Dashboard，手动在 UI 中输入主题
python dashboard.py --port 9527
```

---

## 11. Mock 系统

### 11.1 设计目标

- **完全离线可用**: 无需任何 API Key 即可运行完整工作流
- **逼真度**: Mock 数据包含完整的 PRD、设计 JSON、可运行代码
- **可控测试**: 测试 Mock 根据 `retry_count` 返回不同结果

### 11.2 Mock 数据匹配

LLM Mock 通过 `system_prompt` 中的关键词自动匹配 Agent:

```python
def _get_mock_response(agent_hint: str, theme: str) -> str:
    if "策划" in agent_hint or "制作人" in agent_hint:
        return MOCK_PRD_JSON
    elif "设计" in agent_hint or "UI" in agent_hint:
        return MOCK_DESIGN_JSON
    elif "技术美术" in agent_hint:
        return MOCK_HTML
    # ... 以此类推
```

### 11.3 测试 Mock 策略

```python
def get_mock_test_result(retry_count: int) -> str:
    if retry_count < 2:
        return '{"passed":false, "issues":[...], "suggestions":[...]}'
    else:
        return '{"passed":true, "issues":[], "suggestions":[]}'
```

前 2 轮测试返回失败，触发修复循环；第 3 轮返回通过，模拟真实的 "发现问题→修复→通过" 流程。

---

## 12. 产物输出

### 12.1 当前产物（经典俄罗斯方块）

| 文件 | 行数 | 描述 |
|------|------|------|
| `output/index.html` | 172 | 游戏主页面，暗色主题，三栏布局 (Hold/Game/Next) |
| `output/game.js` | 462 | 完整游戏引擎，Canvas 渲染 |
| `output/game_server.py` | 512 | FastAPI 后端 API 服务器 |
| `output/design_spec.json` | 345 | UI 组件规格 (19 个组件 + 14 种颜色) |

### 12.2 game.js 功能清单

| 功能 | 实现 |
|------|------|
| 7 种标准方块 | I/O/T/S/Z/J/L，各自颜色 |
| SRS 旋转系统 | 标准 + I 件踢墙数据表 |
| 7-Bag 随机器 | Fisher-Yates 洗牌算法 |
| Ghost 预览 | 半透明落点提示 |
| Hold 暂存 | 按 C 暂存/交换，每次锁定后重置 |
| 3 个 Next 预览 | 右侧小 Canvas 渲染 |
| 计分系统 | 100/300/500/800 × 等级 + Combo 加分 |
| 等级递增 | 每 10 行升级，下落速度加快 |
| 锁定延迟 | 500ms + 最多 15 次重置 |
| 双操控 | 键盘 (方向键/WASD/Space/Z/C/P) + 触屏按钮 |
| 游戏状态机 | MENU → PLAY → PAUSE/OVER |

### 12.3 index.html 布局

```
┌──────────┬──────────────────┬──────────┐
│  Hold    │                  │  Next    │
│  Canvas  │    Game Canvas   │  ×3      │
│          │   (300×600px)    │  Preview │
│  Score   │                  │          │
│  Level   │                  │  操作     │
│  Lines   │                  │  说明     │
│          │                  │          │
│  [开始]  │                  │  触屏     │
│  [暂停]  │                  │  按钮     │
└──────────┴──────────────────┴──────────┘
```

---

## 13. 部署与运行

### 13.1 前置条件

- Python 3.10+
- pip

### 13.2 安装步骤

```bash
# 1. 克隆项目
git clone https://github.com/yangying06/classic-tetris.git
cd classic-tetris

# 2. 创建虚拟环境
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # macOS/Linux

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境（交互式）
python setup.py

# 或手动创建 .env
```

### 13.3 运行方式

**方式一：CLI 模式**

```bash
python main.py --theme "经典俄罗斯方块"
```

交互式审批 PRD → 完整工作流 → 自动打开浏览器。

**方式二：Dashboard 模式**

```bash
python dashboard.py --theme "经典俄罗斯方块" --port 9527
```

在浏览器打开 `http://localhost:9527` 查看实时进度。

**方式三：一键启动游戏（仅查看产物）**

```bash
python start.py
# 或 Windows 双击 start.bat
```

### 13.4 游戏部署

产物为纯静态文件，可部署到任意静态服务器：

```bash
# GitHub Pages
# 将 output/ 内容推送到 gh-pages 分支

# Nginx
cp output/* /var/www/html/

# Vercel / Netlify
# 上传 output/ 目录即可
```

---

## 14. 扩展指南

### 14.1 添加新 Agent

1. 在 `agents/` 下创建新文件:

```python
from agents.base_agent import BaseAgent

class MyAgent(BaseAgent):
    name = "MyAgent"
    role = "我的角色"
    icon = "🔧"

    @property
    def system_prompt(self) -> str:
        return "你的角色 system prompt..."

    def execute(self, state: WorkflowState) -> WorkflowState:
        self.log_header()
        # 1. 读取 state 中的输入
        # 2. 调用 self.llm_client.chat(...)
        # 3. 处理输出
        # 4. 更新 state
        return state
```

2. 在 `agents/__init__.py` 中导出:

```python
from agents.my_agent import MyAgent
```

3. 在 `orchestrator.py` 中注册并调用:

```python
self.my_agent = MyAgent(self.llm)
self.bus.register_agent(self.my_agent.name, ...)
# 在 run() 中适当位置调用
state = self.my_agent.execute(state)
```

4. 在 `llm_client.py` 中添加对应 Mock 数据（如需要）。

### 14.2 添加新外部工具

1. 在 `tools/` 下创建工具文件
2. 在 `config.py` 中添加相关配置项
3. 在 `.env` 中添加对应 Token/Key
4. 在需要调用的 Agent 中引入并使用
5. 考虑 `MOCK_MODE` 分支处理

### 14.3 更换 LLM

修改 `llm_client.py` 中的初始化:

```python
# DeepSeek → OpenAI
self._client = openai.OpenAI(
    api_key=config.OPENAI_API_KEY,
    # 无需 base_url (默认即 OpenAI)
)

# DeepSeek → Claude (需要 anthropic SDK)
# 替换 chat() 方法中的 API 调用
```

由于使用 OpenAI SDK 兼容接口，大多数 OpenAI 兼容的 LLM 只需修改 `api_key` 和 `base_url`。

### 14.4 添加新的目标框架

修改各 Dev Agent 的 `system_prompt`，将 "HTML5/JavaScript" 替换为目标框架:

```python
# config.py
TARGET_FRAMEWORK = "unity"

# agents/frontend_dev.py
if config.TARGET_FRAMEWORK == "unity":
    # Unity C# prompt
elif config.TARGET_FRAMEWORK == "cocos":
    # Cocos Creator TypeScript prompt
```

---

## 15. FAQ

### Q: 运行时提示 `openai` 模块找不到？

```bash
pip install openai>=1.12.0
```

### Q: MOCK_LLM 和 MOCK_MODE 有什么区别？

- `MOCK_LLM` 控制 LLM 调用：`true` 时返回预设模拟数据，不调用 DeepSeek API
- `MOCK_MODE` 控制外部工具：`true` 时不调用 Notion/Figma API
- 两者独立，可自由组合

### Q: 为什么 game.js 生成的代码被截断？

DeepSeek API 默认 `max_tokens=4096`，复杂游戏代码可能超过此限制。解决方案：
1. 在 Agent 中增大 `max_tokens` 参数
2. 将代码拆分为多个文件
3. 使用更简洁的 prompt 引导 LLM 输出精简代码

### Q: Dashboard 页面连不上？

检查端口是否被占用：
```bash
netstat -ano | findstr :9527
```

### Q: 如何跳过人工审批？

- Dashboard 模式自动跳过
- CLI 模式下直接输入 `y` 或修改 `Orchestrator(auto_approve=True)`

### Q: 第一次测试总是失败？

Mock 模式下设计如此：前 2 轮返回失败，第 3 轮返回通过，模拟真实的修复流程。真实 LLM 模式下取决于代码质量，通常 1-2 轮可通过。

---

## 附录

### A. 代码量统计

| 模块 | 文件数 | 总行数 |
|------|--------|--------|
| 核心引擎 | 6 | 1,024 |
| Agent | 8 | 995 |
| 工具 | 3 | 404 |
| 入口/启动 | 4 | 497 |
| Dashboard UI | 1 | 606 |
| 文档 | 2 | ~800 |
| **合计** | **24** | **~4,326** |

### B. 外部链接

| 资源 | 链接 |
|------|------|
| GitHub 仓库 | https://github.com/yangying06/classic-tetris |
| Notion PRD | https://www.notion.so/29948d62035280209262c5519b5e1b09 |
| DeepSeek API | https://platform.deepseek.com |
| Pydantic 文档 | https://docs.pydantic.dev/latest/ |
| Notion API 文档 | https://developers.notion.com |
| Figma API 文档 | https://www.figma.com/developers/api |

### C. 更新日志

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-02-09 | 1.0.0 | 初始发布：7-Agent 系统 + Dashboard + 俄罗斯方块产物 |
