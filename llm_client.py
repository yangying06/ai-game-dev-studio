"""
AI Game Dev Studio - LLM 客户端封装
====================================
统一封装 DeepSeek API 调用，支持 Mock 模式。
Mock 模式下为每个 Agent 角色返回预设的模拟响应。
"""

from __future__ import annotations

import json
from typing import Optional

import config


# ══════════════════════════════════════════════════════════════════════
#  Mock 响应数据（每个 Agent 角色一套）
# ══════════════════════════════════════════════════════════════════════

_MOCK_PRD = """# 游戏需求文档 (PRD)

## 1. 概述
本游戏是一款以{theme}为主题的策略休闲游戏，面向全年龄段玩家。
玩家需要在充满挑战的关卡中运用策略和技巧，完成目标并获得奖励。

## 2. 核心玩法
- 回合制策略对抗，玩家需管理资源和单位
- 多层级关卡系统，逐步解锁新挑战
- 成长体系：角色升级、装备收集、技能解锁
- 社交系统：好友互助、排行榜竞技

## 3. 功能列表
1. 主界面：展示玩家信息、关卡入口、商城入口
2. 战斗系统：回合制部署与自动战斗
3. 角色系统：角色获取、升级、技能配置
4. 背包系统：道具管理、装备穿戴
5. 商城系统：虚拟货币兑换、限时活动
6. 设置页面：音效、画质、账号管理

## 4. 用户故事
- 作为玩家，我希望快速了解游戏玩法，以便决定是否继续游玩
- 作为玩家，我希望战斗过程有策略深度，而非纯粹自动化
- 作为玩家，我希望看到角色成长带来的视觉和数值变化
- 作为玩家，我希望能与好友互动，增加游戏社交乐趣

## 5. 验收标准
- 主界面加载时间 < 3 秒
- 战斗系统支持 ≤ 10 个单位同屏
- 所有 UI 组件适配 16:9 和 18:9 屏幕比例
- 网络请求超时处理和断线重连机制
"""

_MOCK_DESIGN_JSON = json.dumps({
    "components": [
        {"name": "MainPanel", "type": "Panel", "position": {"x": 0, "y": 0},
         "size": {"width": 1920, "height": 1080}, "properties": {"background": "#1a1a2e"}},
        {"name": "TitleText", "type": "Text", "position": {"x": 960, "y": 100},
         "size": {"width": 600, "height": 80}, "properties": {"font_size": 48, "color": "#e94560", "text": "游戏标题"}},
        {"name": "StartButton", "type": "Button", "position": {"x": 960, "y": 500},
         "size": {"width": 300, "height": 80}, "properties": {"text": "开始游戏", "color": "#0f3460", "font_size": 28}},
        {"name": "SettingsButton", "type": "Button", "position": {"x": 960, "y": 620},
         "size": {"width": 300, "height": 80}, "properties": {"text": "游戏设置", "color": "#16213e", "font_size": 28}},
        {"name": "PlayerInfoBar", "type": "Panel", "position": {"x": 100, "y": 50},
         "size": {"width": 400, "height": 60}, "properties": {"background": "#16213e"}},
        {"name": "PlayerName", "type": "Text", "position": {"x": 150, "y": 60},
         "size": {"width": 200, "height": 40}, "properties": {"font_size": 22, "color": "#ffffff", "text": "玩家名称"}},
        {"name": "CoinDisplay", "type": "Text", "position": {"x": 350, "y": 60},
         "size": {"width": 150, "height": 40}, "properties": {"font_size": 22, "color": "#ffd700", "text": "0 金币"}},
        {"name": "LevelSelectButton", "type": "Button", "position": {"x": 960, "y": 380},
         "size": {"width": 300, "height": 80}, "properties": {"text": "选择关卡", "color": "#533483", "font_size": 28}}
    ],
    "color_scheme": {
        "primary": "#0f3460",
        "secondary": "#16213e",
        "accent": "#e94560",
        "background": "#1a1a2e",
        "text": "#ffffff",
        "gold": "#ffd700"
    },
    "layout": "center-vertical",
    "style_notes": "暗色主题，赛博朋克/科幻风格配色，突出对比度以增强可读性"
}, ensure_ascii=False, indent=2)

_MOCK_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif;
      background: #1a1a2e;
      color: #ffffff;
      min-height: 100vh;
      display: flex;
      justify-content: center;
      align-items: center;
    }
    .game-container {
      text-align: center;
      width: 100%;
      max-width: 800px;
      padding: 40px 20px;
    }
    .player-bar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      background: #16213e;
      padding: 12px 24px;
      border-radius: 8px;
      margin-bottom: 40px;
    }
    .player-name { font-size: 18px; }
    .coin-display { color: #ffd700; font-size: 18px; font-weight: bold; }
    .game-title {
      font-size: 48px;
      color: #e94560;
      margin-bottom: 60px;
      text-shadow: 0 0 20px rgba(233,69,96,0.5);
    }
    .btn-group { display: flex; flex-direction: column; align-items: center; gap: 16px; }
    .game-btn {
      width: 300px;
      padding: 16px 32px;
      font-size: 20px;
      border: none;
      border-radius: 8px;
      color: white;
      cursor: pointer;
      transition: all 0.3s ease;
      font-family: inherit;
    }
    .game-btn:hover { transform: translateY(-2px); box-shadow: 0 8px 25px rgba(0,0,0,0.3); }
    .btn-start { background: #0f3460; }
    .btn-start:hover { background: #1a4a8a; }
    .btn-level { background: #533483; }
    .btn-level:hover { background: #6b44a8; }
    .btn-settings { background: #16213e; }
    .btn-settings:hover { background: #1e2d50; }
    .modal-overlay {
      display: none;
      position: fixed; top: 0; left: 0;
      width: 100%; height: 100%;
      background: rgba(0,0,0,0.7);
      justify-content: center; align-items: center;
      z-index: 100;
    }
    .modal-overlay.active { display: flex; }
    .modal {
      background: #16213e;
      padding: 40px;
      border-radius: 12px;
      min-width: 400px;
      text-align: center;
    }
    .modal h2 { color: #e94560; margin-bottom: 24px; }
    .modal p { margin-bottom: 16px; line-height: 1.6; }
    .modal .game-btn { margin-top: 16px; }
  </style>
</head>
<body>
  <div class="game-container">
    <!-- 玩家信息栏 -->
    <div class="player-bar">
      <span class="player-name" id="playerName">👤 Player_001</span>
      <span class="coin-display" id="coinDisplay">💰 0 金币</span>
    </div>
    <!-- 标题 -->
    <h1 class="game-title" id="gameTitle">游戏标题</h1>
    <!-- 按钮组 -->
    <div class="btn-group">
      <button class="game-btn btn-start" onclick="startGame()">🎮 开始游戏</button>
      <button class="game-btn btn-level" onclick="selectLevel()">🗺️ 选择关卡</button>
      <button class="game-btn btn-settings" onclick="openSettings()">⚙️ 游戏设置</button>
    </div>
  </div>
  <!-- 弹窗 -->
  <div class="modal-overlay" id="modalOverlay" onclick="closeModal()">
    <div class="modal" onclick="event.stopPropagation()">
      <h2 id="modalTitle">提示</h2>
      <div id="modalContent"></div>
      <button class="game-btn btn-start" onclick="closeModal()">关闭</button>
    </div>
  </div>
  <script src="game.js"></script>
</body>
</html>
"""

_MOCK_FRONTEND_JS = r"""/**
 * Game UI Controller - 主界面交互逻辑
 * 处理 UI 事件绑定、玩家数据展示、与后端 API 通信
 */

const API_BASE = 'http://localhost:8000';

// 玩家数据
let playerData = {
  playerId: null,
  name: 'Player_001',
  coins: 0,
  level: 1,
};

// 关卡数据缓存
let levelsCache = [];

// ── 初始化 ──────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadPlayerData();
  console.log('[GameUI] 主界面加载完成');
});

/** 加载玩家数据 (从 localStorage) */
function loadPlayerData() {
  try {
    const saved = localStorage.getItem('playerData');
    if (saved) {
      playerData = JSON.parse(saved);
    }
  } catch (e) {
    console.warn('[GameUI] 玩家数据加载失败，使用默认值', e);
  }
  updatePlayerUI();
}

/** 保存玩家数据到 localStorage */
function savePlayerData() {
  try {
    localStorage.setItem('playerData', JSON.stringify(playerData));
  } catch (e) {
    console.warn('[GameUI] 玩家数据保存失败', e);
  }
}

/** 更新玩家 UI 显示 */
function updatePlayerUI() {
  const nameEl = document.getElementById('playerName');
  const coinEl = document.getElementById('coinDisplay');
  if (nameEl) nameEl.textContent = `\ud83d\udc64 ${playerData.name}`;
  if (coinEl) coinEl.textContent = `\ud83d\udcb0 ${playerData.coins} \u91d1\u5e01`;
}

// ── 按钮事件 ─────────────────────────────────────────

/** 开始游戏 */
async function startGame() {
  console.log('[GameUI] 开始游戏');
  // 如果还没注册，先注册
  if (!playerData.playerId) {
    try {
      const resp = await fetch(`${API_BASE}/player/register?name=${encodeURIComponent(playerData.name)}`, {
        method: 'POST'
      });
      if (resp.ok) {
        const data = await resp.json();
        playerData.playerId = data.player_id;
        savePlayerData();
      }
    } catch (e) {
      console.warn('[GameUI] 后端未连接，进入离线模式', e);
    }
  }
  showModal('🎮 游戏开始', '<p>欢迎进入战斗！</p><p>请选择关卡开始你的冒险之旅。</p>');
}

/** 选择关卡 */
async function selectLevel() {
  console.log('[GameUI] 打开关卡选择');
  let html = '<p>加载中...</p>';
  try {
    const resp = await fetch(`${API_BASE}/levels`);
    if (resp.ok) {
      levelsCache = await resp.json();
      html = levelsCache.map(l =>
        `<p>\u2694\ufe0f <strong>关卡 ${l.level_id}: ${l.name}</strong> (难度: ${l.difficulty}) — 奖励 ${l.reward_coins} 金币</p>`
      ).join('');
    }
  } catch (e) {
    html = `
      <p>\u2694\ufe0f <strong>关卡 1: 新手村</strong> (难度: easy) — 奖励 100 金币</p>
      <p>\u2694\ufe0f <strong>关卡 2: 暗黑森林</strong> (难度: medium) — 奖励 250 金币</p>
      <p>\u2694\ufe0f <strong>关卡 3: 火山要塞</strong> (难度: hard) — 奖励 500 金币</p>
      <p style="color:#e94560;margin-top:12px">(后端未连接，显示默认关卡)</p>
    `;
  }
  showModal('\ud83d\uddfa\ufe0f 关卡选择', html);
}

/** 打开设置 */
function openSettings() {
  console.log('[GameUI] 打开设置');
  showModal('\u2699\ufe0f 游戏设置', `
    <p>\ud83d\udd0a 音效: 开启</p>
    <p>\ud83c\udfb5 音乐: 开启</p>
    <p>\ud83d\udcf1 画质: 高</p>
    <p>\ud83d\udc64 玩家: ${playerData.name}</p>
    <p>\u2b50 等级: ${playerData.level}</p>
  `);
}

// ── 弹窗控制 ─────────────────────────────────────────

function showModal(title, content) {
  document.getElementById('modalTitle').textContent = title;
  document.getElementById('modalContent').innerHTML = content;
  document.getElementById('modalOverlay').classList.add('active');
}

function closeModal() {
  document.getElementById('modalOverlay').classList.remove('active');
}

// ESC 关闭弹窗
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeModal();
});
"""

_MOCK_BACKEND_PY = '''"""
Game Server - 游戏后端服务
==========================
基于 FastAPI 的游戏服务端，提供用户管理、关卡数据、战斗结算等接口。
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uuid
import time

app = FastAPI(title="Game Server", version="1.0.0")

# ── 数据模型 ──────────────────────────────────────────────────────

class Player(BaseModel):
    player_id: str
    name: str
    level: int = 1
    coins: int = 0
    created_at: float

class LevelData(BaseModel):
    level_id: int
    name: str
    difficulty: str
    reward_coins: int
    enemies: list[dict]

class BattleResult(BaseModel):
    player_id: str
    level_id: int
    is_victory: bool
    score: int
    duration_seconds: float

class BattleSettlement(BaseModel):
    success: bool
    reward_coins: int
    exp_gained: int
    new_level: Optional[int] = None

# ── 内存数据库（模拟） ────────────────────────────────────────────

_players: dict[str, Player] = {}

_levels: dict[int, LevelData] = {
    1: LevelData(level_id=1, name="新手村", difficulty="easy",
                 reward_coins=100, enemies=[{"type": "slime", "hp": 50}]),
    2: LevelData(level_id=2, name="暗黑森林", difficulty="medium",
                 reward_coins=250, enemies=[{"type": "wolf", "hp": 120}, {"type": "bat", "hp": 80}]),
    3: LevelData(level_id=3, name="火山要塞", difficulty="hard",
                 reward_coins=500, enemies=[{"type": "dragon", "hp": 500}, {"type": "golem", "hp": 300}]),
}

# ── 接口端点 ──────────────────────────────────────────────────────

@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "timestamp": time.time()}

@app.post("/player/register", response_model=Player)
async def register_player(name: str):
    """注册新玩家"""
    player_id = str(uuid.uuid4())[:8]
    player = Player(player_id=player_id, name=name, created_at=time.time())
    _players[player_id] = player
    return player

@app.get("/player/{player_id}", response_model=Player)
async def get_player(player_id: str):
    """获取玩家信息"""
    if player_id not in _players:
        raise HTTPException(status_code=404, detail="玩家不存在")
    return _players[player_id]

@app.get("/levels", response_model=list[LevelData])
async def get_levels():
    """获取所有关卡"""
    return list(_levels.values())

@app.get("/level/{level_id}", response_model=LevelData)
async def get_level(level_id: int):
    """获取关卡详情"""
    if level_id not in _levels:
        raise HTTPException(status_code=404, detail="关卡不存在")
    return _levels[level_id]

@app.post("/battle/settle", response_model=BattleSettlement)
async def settle_battle(result: BattleResult):
    """战斗结算"""
    if result.player_id not in _players:
        raise HTTPException(status_code=404, detail="玩家不存在")
    if result.level_id not in _levels:
        raise HTTPException(status_code=404, detail="关卡不存在")

    player = _players[result.player_id]
    level = _levels[result.level_id]

    if result.is_victory:
        reward = level.reward_coins
        exp = result.score // 10
        player.coins += reward
        new_level = None
        if exp >= 100:
            player.level += 1
            new_level = player.level
        return BattleSettlement(success=True, reward_coins=reward, exp_gained=exp, new_level=new_level)
    else:
        return BattleSettlement(success=False, reward_coins=0, exp_gained=result.score // 20)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
'''

_MOCK_TEST_FAIL = json.dumps({
    "passed": False,
    "issues": [
        "index.html: 缺少 CORS 错误处理，当后端未启动时 fetch 请求会静默失败，用户无感知",
        "game_server.py: /battle/settle 接口未对 score 字段做负数校验，可能导致异常的经验值计算",
        "game.js: loadPlayerData() 在隐身模式下 localStorage 可能不可用，缺少 try-catch 包裹"
    ],
    "suggestions": [
        "为 fetch 请求添加统一的错误提示 UI，当后端不可用时显示离线模式提示",
        "为 BattleResult.score 添加 >= 0 的校验约束",
        "在 loadPlayerData() 中添加 try-catch 和默认值回退逻辑"
    ]
}, ensure_ascii=False, indent=2)

_MOCK_TEST_PASS = json.dumps({
    "passed": True,
    "issues": [],
    "suggestions": [
        "建议后续迭代中增加单元测试覆盖率",
        "考虑为后端接口添加 JWT 认证中间件"
    ]
}, ensure_ascii=False, indent=2)

_MOCK_PUBLISH_TEXT = """🚀 **{title}** — 正式发布!

各位玩家，我们满怀激动地宣布——**{title}** 今日正式上线！

这是一款融合了策略深度与休闲乐趣的全新之作。在这里，每一次决策都将改变战局走向，
每一个角色都拥有独特的成长路线。无论你是硬核策略爱好者还是轻度休闲玩家，
都能在这个世界中找到属于自己的乐趣。

✨ **核心亮点**：
• 精心设计的回合制策略战斗系统
• 丰富的角色成长 & 装备收集体系
• 精美的赛博朋克风格 UI 视觉设计
• 多层级关卡，从新手村到火山要塞的冒险旅程
• 好友互助 & 排行榜竞技社交玩法

🎮 即刻启程，开启你的史诗冒险!

#GameLaunch #IndieGame #StrategyRPG
"""


def _get_mock_response(agent_hint: str, theme: str = "策略休闲游戏") -> str:
    """根据 Agent 角色提示词关键字匹配返回对应的 Mock 响应。

    匹配顺序按特异性从高到低排列，避免泛化关键词误匹配。
    """
    hint_lower = agent_hint.lower()
    # 顺序很重要：先匹配更特异的角色关键词
    if "策划师" in hint_lower or "planner" in hint_lower or "撰写" in hint_lower and "prd" in hint_lower:
        return _MOCK_PRD.replace("{theme}", theme)
    elif "设计师" in hint_lower or "designer" in hint_lower or "视觉" in hint_lower:
        return _MOCK_DESIGN_JSON
    elif "技术美术" in hint_lower or "html" in hint_lower and "模板" in hint_lower:
        return _MOCK_HTML_TEMPLATE
    elif "客户端" in hint_lower or "frontend" in hint_lower or "前端" in hint_lower:
        return _MOCK_FRONTEND_JS
    elif "服务端" in hint_lower or "backend" in hint_lower or "后端" in hint_lower or "fastapi" in hint_lower:
        return _MOCK_BACKEND_PY
    elif "测试" in hint_lower or "tester" in hint_lower or "qa" in hint_lower:
        return _MOCK_TEST_FAIL  # 默认失败；Tester Agent 会根据 retry_count 选择
    elif "发布" in hint_lower or "publish" in hint_lower or "发行" in hint_lower:
        return _MOCK_PUBLISH_TEXT.replace("{title}", theme)
    else:
        return f"[Mock LLM] 收到请求，Agent 提示: {agent_hint[:80]}..."


class LLMClient:
    """
    DeepSeek LLM 统一调用客户端。
    支持 Mock 模式（不消耗 API 额度）和真实 API 模式。
    """

    def __init__(self):
        self.mock_mode: bool = config.MOCK_LLM
        self._client = None
        if not self.mock_mode:
            from openai import OpenAI
            self._client = OpenAI(
                api_key=config.DEEPSEEK_API_KEY,
                base_url=config.DEEPSEEK_BASE_URL,
            )

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        theme: str = "",
        max_tokens: int = 4096,
    ) -> str:
        """
        发送对话请求。

        Args:
            system_prompt: 系统提示词（定义 Agent 角色）
            user_prompt: 用户/任务提示词
            temperature: 生成温度
            theme: 游戏主题（仅 Mock 模式下用于模板替换）
            max_tokens: 最大生成 token 数（默认 4096）

        Returns:
            LLM 生成的文本内容
        """
        if self.mock_mode:
            return _get_mock_response(system_prompt, theme or "策略休闲游戏")

        # 真实 API 调用
        response = self._client.chat.completions.create(
            model=config.DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content

    def get_mock_test_result(self, retry_count: int) -> str:
        """测试 Agent 专用：根据重试次数返回不同的 Mock 结果"""
        if retry_count < 2:
            return _MOCK_TEST_FAIL
        return _MOCK_TEST_PASS
