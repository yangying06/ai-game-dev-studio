# 🏗️ AI Game Dev Studio — 系统架构文档

## 1. 系统概览

AI Game Dev Studio 是一个基于 **Agent 编排模式 (Agent Orchestration Pattern)** 的自动化游戏开发系统。

### 设计理念

```
用户（一句话需求）
    ↓
编排器 (Orchestrator)  ← 核心调度中心
    ↓ ↓ ↓ ↓ ↓
 Agent Agent Agent ...  ← 7 个专职 Agent
    ↓ ↓ ↓
  LLM API + Tools      ← DeepSeek API + Notion/Figma
    ↓
  产物文件              ← HTML/JS/Python
```

### 架构选型

| 维度 | 选型 | 理由 |
|------|------|------|
| LLM | DeepSeek API (OpenAI SDK 兼容) | 性价比高，中文优秀 |
| 数据模型 | Pydantic v2 | 类型安全，自动校验 |
| 外部笔记 | Notion API | PRD 文档管理 |
| 设计工具 | Figma API (Stub) | 预留设计稿对接 |
| 输出格式 | HTML/CSS/JS | 可直接浏览器验证 |

---

## 2. 核心模块

### 2.1 Orchestrator — 编排器

**文件**: `orchestrator.py`

编排器是系统的大脑，负责：
- 初始化所有 Agent 和工具
- 按阶段顺序驱动 Agent 执行
- 管理 `WorkflowState` 状态流转
- 处理测试循环 (`_testing_loop`)

```python
class Orchestrator:
    def run(self, theme: str) -> WorkflowState:
        # Phase 1: Planning → Planner (人工审批)
        # Phase 2: Design   → Designer → UI Assembler
        # Phase 3: Dev      → Frontend Dev → Backend Dev
        # Phase 4: Testing  → Tester ↔ Dev (循环)
        # Phase 5: Deploy   → Publisher (浏览器预览)
```

**测试循环机制**:

```
Tester.execute(state)
    ├─ passed=true  → 进入 Phase 5
    └─ passed=false → retry_count++
                       → Frontend Dev.execute(state)  # 传入 bug 报告
                       → Backend Dev.execute(state)
                       → 回到 Tester (最多 MAX_TEST_RETRIES 次)
```

### 2.2 WorkflowState — 工作流状态

**文件**: `models.py`

所有 Agent 共享同一个 `WorkflowState` 对象，状态在 Agent 间透明传递：

```python
class WorkflowState(BaseModel):
    phase: str                          # 当前阶段标识
    theme: str                          # 用户输入的游戏主题
    prd: Optional[PRDDocument]          # Phase 1 产出
    design: Optional[DesignSpec]        # Phase 2a 产出
    prefab_content: Optional[str]       # Phase 2b 产出 (HTML)
    frontend_code: Optional[CodeArtifact]   # Phase 3a 产出
    backend_code: Optional[CodeArtifact]    # Phase 3b 产出
    test_report: Optional[TestReport]   # Phase 4 产出
    retry_count: int = 0               # 测试重试计数
    all_artifacts: List[CodeArtifact]   # 全部产物集合
```

### 2.3 BaseAgent — Agent 基类

**文件**: `agents/base_agent.py`

所有 Agent 继承 `BaseAgent`，遵循统一接口：

```python
class BaseAgent(ABC):
    name: str           # Agent 名称
    role: str           # 角色描述
    icon: str           # 图标 emoji
    llm_client: LLMClient  # LLM 客户端引用

    @property
    @abstractmethod
    def system_prompt(self) -> str: ...  # 系统提示词

    @abstractmethod
    def execute(self, state: WorkflowState) -> WorkflowState: ...
```

每个 Agent 的 `execute()` 方法：
1. 从 `state` 读取前序 Agent 的产出
2. 构建 prompt 调用 LLM
3. 将结果写入文件 / 外部系统
4. 更新 `state` 的对应字段
5. 返回更新后的 `state`

### 2.4 LLMClient — LLM 客户端

**文件**: `llm_client.py`

封装 DeepSeek API 调用，支持双模式：

```python
class LLMClient:
    def chat(self, system_prompt, user_prompt, theme=None) -> str:
        if self.mock_mode:
            return _get_mock_response(system_prompt)  # Mock 模式
        else:
            return self.client.chat.completions.create(...)  # 真实 API

    def get_mock_test_result(self, retry_count: int) -> str:
        # retry_count < 2 → 返回失败报告
        # retry_count >= 2 → 返回通过报告
```

**Mock 响应匹配策略**:

系统根据 `system_prompt` 中的关键词自动匹配对应 Agent 的 Mock 数据：

| 关键词 | 匹配 Agent | Mock 数据 |
|--------|-----------|----------|
| `策划师` | Planner | PRD JSON |
| `设计师` | Designer | DesignSpec JSON |
| `技术美术` / `html` + `模板` | UI Assembler | HTML 页面模板 |
| `客户端` / `frontend` / `前端` | Frontend Dev | JavaScript 代码 |
| `服务端` / `backend` | Backend Dev | FastAPI Python 代码 |
| `测试` | Tester | 测试报告 JSON |
| `发行` | Publisher | 发布文案 |

---

## 3. 数据模型

### 3.1 Pydantic 模型关系

```
PRDDocument
├── title: str
├── theme: str
├── core_gameplay: str
├── features: List[str]
└── raw_text: str

DesignSpec
├── style: str
├── color_scheme: Dict
└── components: List[UIComponent]
    └── UIComponent
        ├── name: str
        ├── type: str (Button/Text/Panel/Image)
        ├── position: Dict[str, int]
        ├── size: Dict[str, int]
        └── properties: Dict

CodeArtifact
├── filename: str
├── language: str (html/javascript/python)
├── content: str
└── agent: str

TestReport
├── passed: bool
├── issues: List[str]
└── suggestions: List[str]
```

---

## 4. Agent 详细设计

### 4.1 Planner Agent (策划师)

**职责**: 将用户的一句话主题扩展为完整的 PRD 文档

**流程**:
1. 接收 `theme` → 构建 prompt
2. 调用 LLM 生成 PRD JSON
3. 解析为 `PRDDocument` 对象
4. 写入 Notion (可选)
5. 展示 PRD → **等待人工审批**
6. 如果审批不通过 → 带修改意见重新生成 → 回到步骤 4

**人工审批 (Human-in-the-Loop)**:
- `input()` 阻塞等待
- 输入 `approved` / `y` → 通过
- 输入其他内容 → 作为修改意见，触发修订循环

### 4.2 Designer Agent (设计师)

**职责**: PRD → 视觉设计规格

**产出**: `DesignSpec` 对象，包含 UI 组件列表、配色方案、视觉风格

### 4.3 UI Assembler Agent (技术美术)

**职责**: DesignSpec → HTML 页面文件

**产出**: `output/index.html` 包含完整的游戏主界面 HTML

### 4.4 Frontend Dev Agent (前端开发)

**职责**: PRD + UI 结构 → JavaScript 交互代码

**产出**: `output/game.js` 包含 UI 事件绑定、API 通信、本地存储

**修复模式**: 当 `state.test_report.passed == false` 时，会将 bug 报告注入 prompt

### 4.5 Backend Dev Agent (后端开发)

**职责**: PRD → FastAPI 后端服务

**产出**: `output/game_server.py` 包含 RESTful API、数据模型、CORS 配置

### 4.6 Tester Agent (测试工程师)

**职责**: 对前后端代码进行静态分析

**审查维度**:
1. 逻辑正确性 — 是否匹配 PRD
2. 错误处理 — 异常捕获是否完善
3. 接口一致性 — 前后端 API 是否匹配
4. 安全性 — 输入校验、注入防护
5. 性能 — 明显的性能隐患

**产出**: `TestReport` JSON → `passed` + `issues` + `suggestions`

### 4.7 Publisher Agent (发行经理)

**职责**: 列出所有产物 → 生成发布文案 → 自动打开浏览器预览

---

## 5. 配置系统

### 加载链

```
.env 文件 (项目根目录)
    ↓ (如果 key 不存在)
系统环境变量
    ↓ (如果 key 不存在)
代码默认值
```

**实现**: `config.py` 中的 `_load_env_file()` 手动解析 `.env` 文件（无需 `python-dotenv`）。

### setup.py 配置向导

交互式 CLI 工具：
- 引导式配置 7 个关键项
- 智能推荐 (检测到真实 API Key 时建议关闭 Mock)
- 自动创建 `.gitignore`
- 支持 `--check` 检查模式

---

## 6. Mock 模式设计

### 设计原则

Mock 系统的核心目标是：**让开发者在无任何外部依赖的情况下体验完整工作流**。

### 双开关独立控制

| 开关 | 控制域 | 说明 |
|------|--------|------|
| `MOCK_LLM` | DeepSeek API | 使用预制文本代替 LLM 生成 |
| `MOCK_MODE` | Notion / Figma API | 使用控制台日志代替真实 API 调用 |

两者完全独立，可以任意组合：

| MOCK_LLM | MOCK_MODE | 场景 |
|-----------|-----------|------|
| true | true | 🧪 完全离线开发/演示 |
| false | true | 🤖 用真实 AI，但不连接外部工具 |
| false | false | 🚀 全部使用真实 API |

### Mock 测试行为

`get_mock_test_result(retry_count)` 模拟真实的修复循环：
- `retry_count < 2` → 返回 `passed: false`（模拟前两轮发现 Bug）
- `retry_count >= 2` → 返回 `passed: true`（模拟第三轮修复到位）

---

## 7. 扩展点

### 添加新 Agent

1. 创建 `agents/your_agent.py`
2. 继承 `BaseAgent`
3. 实现 `system_prompt` 属性和 `execute()` 方法
4. 在 `orchestrator.py` 的适当阶段插入

### 添加新框架

1. 在 `config.py` 的 `TARGET_FRAMEWORK` 支持新值
2. 修改 `ui_assembler.py` — 调整 `system_prompt` 和输出文件
3. 修改 `frontend_dev.py` — 调整 `system_prompt` 和输出文件
4. 修改 `tester.py` — 调整审查维度
5. 在 `llm_client.py` 添加对应的 Mock 数据

### 添加新工具

1. 在 `tools/` 目录创建新工具文件
2. 实现 Mock 模式支持
3. 在需要的 Agent 中引入使用

---

## 8. 数据流图

```
用户输入 theme
      │
      ▼
┌─ Planner ──────────────┐
│ Input:  theme           │
│ Output: PRDDocument     │──→ Notion (可选)
│ Files:  (无)            │
└─────────┬──────────────┘
          │ state.prd
          ▼
┌─ Designer ─────────────┐
│ Input:  PRDDocument     │
│ Output: DesignSpec      │──→ Figma (Stub)
│ Files:  (无)            │
└─────────┬──────────────┘
          │ state.design
          ▼
┌─ UI Assembler ─────────┐
│ Input:  DesignSpec      │
│ Output: HTML content    │
│ Files:  index.html      │
└─────────┬──────────────┘
          │ state.prefab_content
          ▼
┌─ Frontend Dev ─────────┐     ┌─ Backend Dev ──────────┐
│ Input:  PRD + Design    │     │ Input:  PRD             │
│ Output: CodeArtifact    │     │ Output: CodeArtifact    │
│ Files:  game.js         │     │ Files:  game_server.py  │
└─────────┬──────────────┘     └─────────┬──────────────┘
          │ state.frontend_code           │ state.backend_code
          ▼                               ▼
┌─ Tester ───────────────────────────────┐
│ Input:  frontend_code + backend_code   │
│ Output: TestReport                     │──→ passed? → Phase 5
│         (issues + suggestions)         │
│                                        │──→ failed? → 重试 Dev
└────────────────────────────────────────┘

┌─ Publisher ────────────┐
│ Input:  PRD + artifacts│
│ Output: 发布文案        │──→ 自动打开浏览器
│ Files:  (无)           │
└────────────────────────┘
```

---

## 9. 术语表

| 术语 | 说明 |
|------|------|
| Agent | 具有特定角色和职责的 AI 单元 |
| Orchestrator | 编排器，调度多个 Agent 的核心控制器 |
| WorkflowState | 工作流状态对象，在 Agent 间传递 |
| PRD | Product Requirements Document，产品需求文档 |
| Mock 模式 | 使用预制数据代替真实 API 调用的模式 |
| Human-in-the-Loop | 人工介入机制，用于策划阶段审批 |
| CodeArtifact | 代码产物对象，封装文件名、语言、内容 |
| TestReport | 测试报告对象，包含通过状态、问题、建议 |
