```python
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
import time
import uuid
from enum import Enum

app = FastAPI(title="像素农场游戏服务器", version="1.0.0")

# ========== 枚举定义 ==========

class Season(str, Enum):
    SPRING = "spring"
    SUMMER = "summer"
    AUTUMN = "autumn"
    WINTER = "winter"

class Weather(str, Enum):
    SUNNY = "sunny"
    RAINY = "rainy"
    SNOWY = "snowy"
    CLOUDY = "cloudy"

class CropStatus(str, Enum):
    UNTILLED = "untilled"      # 未开垦
    TILLED = "tilled"          # 已开垦
    PLANTED = "planted"        # 已种植
    GROWING = "growing"        # 生长中
    MATURE = "mature"          # 成熟
    WITHERED = "withered"      # 枯萎

class AnimalType(str, Enum):
    CHICKEN = "chicken"
    COW = "cow"
    SHEEP = "sheep"
    PIG = "pig"

class SkillType(str, Enum):
    FARMING = "farming"
    MINING = "mining"
    FISHING = "fishing"
    FORAGING = "foraging"
    COOKING = "cooking"

class OrderStatus(str, Enum):
    AVAILABLE = "available"
    ACCEPTED = "accepted"
    COMPLETED = "completed"
    EXPIRED = "expired"

class BuildingType(str, Enum):
    HOUSE = "house"
    BARN = "barn"
    COOP = "coop"
    SHED = "shed"
    WELL = "well"

# ========== 数据模型 ==========

class PlayerRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=20, regex="^[a-zA-Z0-9_]+$")
    
    @validator('username')
    def validate_username(cls, v):
        if v.lower() == 'admin':
            raise ValueError('用户名不能为admin')
        return v

class PlayerState(BaseModel):
    player_id: str
    username: str
    level: int = 1
    experience: int = 0
    gold: int = 1000
    energy: int = 100
    max_energy: int = 100
    season: Season = Season.SPRING
    weather: Weather = Weather.SUNNY
    game_time: datetime = Field(default_factory=datetime.now)
    skills: Dict[SkillType, Dict[str, Any]] = {}
    inventory: Dict[str, int] = {}
    buildings: Dict[str, Dict[str, Any]] = {}
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class LandPlot(BaseModel):
    plot_id: str
    x: int
    y: int
    crop_status: CropStatus = CropStatus.UNTILLED
    crop_type: Optional[str] = None
    planted_time: Optional[datetime] = None
    growth_progress: float = 0.0  # 0.0-1.0
    water_level: float = 0.0  # 0.0-1.0
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class Animal(BaseModel):
    animal_id: str
    animal_type: AnimalType
    name: str
    happiness: float = 0.5  # 0.0-1.0
    hunger: float = 0.5  # 0.0-1.0
    last_fed_time: datetime = Field(default_factory=datetime.now)
    last_pet_time: datetime = Field(default_factory=datetime.now)
    product_ready: bool = False
    product_type: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class Order(BaseModel):
    order_id: str
    title: str
    description: str
    requirements: Dict[str, int]  # 物品类型: 数量
    reward_gold: int
    reward_exp: int
    deadline: datetime
    status: OrderStatus = OrderStatus.AVAILABLE
    accepted_by: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class NPC(BaseModel):
    npc_id: str
    name: str
    friendship: int = 0  # 0-100
    favorite_items: List[str] = []
    daily_dialogue: str = ""
    quests_available: List[str] = []

class Building(BaseModel):
    building_id: str
    building_type: BuildingType
    x: int
    y: int
    rotation: int = 0  # 0, 90, 180, 270
    level: int = 1
    storage_capacity: int = 100

class CraftingRecipe(BaseModel):
    recipe_id: str
    name: str
    ingredients: Dict[str, int]
    products: Dict[str, int]
    required_skill: Optional[SkillType] = None
    required_skill_level: int = 1
    crafting_time: int = 10  # 秒

class CombatResult(BaseModel):
    player_id: str
    enemy_type: str
    victory: bool
    damage_taken: int
    damage_dealt: int
    loot: Dict[str, int] = {}
    exp_gained: int = 0
    gold_gained: int = 0

# ========== 内存数据库 ==========

class GameDatabase:
    def __init__(self):
        self.players: Dict[str, PlayerState] = {}
        self.land_plots: Dict[str, Dict[str, LandPlot]] = {}  # player_id -> {plot_id -> LandPlot}
        self.animals: Dict[str, Dict[str, Animal]] = {}  # player_id -> {animal_id -> Animal}
        self.orders: Dict[str, Order] = {}
        self.npcs: Dict[str, NPC] = {}
        self.buildings: Dict[str, Dict[str, Building]] = {}  # player_id -> {building_id -> Building}
        self.crafting_recipes: Dict[str, CraftingRecipe] = {}
        self.player_sessions: Dict[str, str] = {}  # session_token -> player_id
        
        # 初始化默认数据
        self._initialize_default_data()
    
    def _initialize_default_data(self):
        # 初始化技能
        for skill in SkillType:
            for player_id in self.players:
                if skill not in self.players[player_id].skills:
                    self.players[player_id].skills[skill] = {
                        "level": 1,
                        "experience": 0,
                        "next_level_exp": 100
                    }
        
        # 初始化NPC
        npc1 = NPC(
            npc_id="npc_001",
            name="农夫约翰",
            favorite_items=["小麦", "鸡蛋", "牛奶"],
            daily_dialogue="今天天气真不错，适合耕种！",
            quests_available=["order_001", "order_002"]
        )
        npc2 = NPC(
            npc_id="npc_002",
            name="商人丽莎",
            favorite_items=["宝石", "稀有鱼类", "工艺品"],
            daily_dialogue="来看看我的商品吧，保证物美价廉！",
            quests_available=["order_003"]
        )
        self.npcs[npc1.npc_id] = npc1
        self.npcs[npc2.npc_id] = npc2
        
        # 初始化订单
        order1 = Order(
            order_id="order_001",
            title="急需小麦",
            description="面包店需要20个小麦制作面包",
            requirements={"wheat": 20},
            reward_gold=500,
            reward_exp=100,
            deadline=datetime.now() + timedelta(days=3),
            status=OrderStatus.AVAILABLE
        )
        order2 = Order(
            order_id="order_002",
            title="收集鸡蛋",
            description="餐厅需要10个新鲜鸡蛋",
            requirements={"egg": 10},
            reward_gold=300,
            reward_exp=50,
            deadline=datetime.now() + timedelta(days=2),
            status=OrderStatus.AVAILABLE
        )
        self.orders[order1.order_id] = order1
        self.orders[order2.order_id] = order2
        
        # 初始化制作配方
        recipe1 = CraftingRecipe(
            recipe_id="recipe_001",
            name="木板",
            ingredients={"wood": 2},
            products={"plank": 1},
            required_skill=SkillType.FORAGING,
            required_skill_level=1,
            crafting_time=5
        )
        recipe2 = CraftingRecipe(
            recipe_id="recipe_002",
            name="铁锭",
            ingredients={"iron_ore": 3, "coal": 1},
            products={"iron_bar": 1},
            required_skill=SkillType.MINING,
            required_skill_level=2,
            crafting_time=15
        )
        self.crafting_recipes[recipe1.recipe_id] = recipe1
        self.crafting_recipes[recipe2.recipe_id] = recipe2

db = GameDatabase()

# ========== 辅助函数 ==========

def generate_id(prefix: str = "") -> str:
    return f"{prefix}{uuid.uuid4().hex}"

def validate_session(session_token: str) -> Optional[str]:
    """验证会话令牌，返回玩家ID"""
    return db.player_sessions.get(session_token)

def get_player_state(player_id: str) -> Optional[PlayerState]:
    """获取玩家状态"""
    return db.players.get(player_id)

def update_player_skills(player_id: str):
    """更新玩家技能等级"""
    player = db.players[player_id]
    for skill_type, skill_data in player.skills.items():
        if skill_data["experience"] >= skill_data["next_level_exp"]:
            skill_data["level"] += 1
            skill_data["experience"] = 0
            skill_data["next_level_exp"] = skill_data["next_level_exp"] * 2

def check_order_deadlines():
    """检查订单截止日期"""
    current_time = datetime.now()
    expired_orders = []
    for order_id, order in db.orders.items():
        if order.status == OrderStatus.ACCEPTED and order.deadline < current_time:
            order.status = OrderStatus.EXPIRED
            expired_orders.append(order_id)
    return expired_orders

def calculate_crop_growth(player_id: str):
    """计算作物生长"""
    if player_id not in db.land_plots:
        return
    
    player = db.players[player_id]
    for plot in db.land_plots[player_id].values():
        if plot.crop_status in [CropStatus.PLANTED, CropStatus.GROWING] and plot.planted_time:
            # 计算生长时间
            time_passed = (datetime.now() - plot.planted_time).total_seconds()
            
            # 季节和天气影响
            growth_multiplier = 1.0
            if player.season == Season.SPRING:
                growth_multiplier *= 1.2
            elif player.season == Season.WINTER:
                growth_multiplier *= 0.7
            
            if player.weather == Weather.RAINY:
                growth_multiplier *= 1.3
                plot.water_level = min(1.0, plot.water_level + 0.2)
            elif player.weather == Weather.SUNNY:
                growth_multiplier *= 1.1
                plot.water_level = max(0.0, plot.water_level - 0.1)
            
            # 计算生长进度
            base_growth_rate = 0.001  # 每秒生长率
            water_bonus = plot.water_level * 0.5
            growth_rate = base_growth_rate * growth_multiplier * (1.0 + water_bonus)
            
            plot.growth_progress = min(1.0, plot.growth_progress + time_passed * growth_rate)
            
            # 更新作物状态
            if plot.growth_progress >= 1.0:
                plot.crop_status = CropStatus.MATURE
            elif plot.growth_progress >= 0.3:
                plot.crop_status = CropStatus.GROWING
            
            # 检查枯萎
            if plot.water_level <= 0.1 and plot.growth_progress < 0.8:
                plot.crop_status = CropStatus.WITHERED

def update_animal_states(player_id: str):
    """更新动物状态"""
    if player_id not in db.animals:
        return
    
    current_time = datetime.now()
    for animal in db.animals[player_id].values():
        # 更新饥饿度
        hours_since_fed = (current_time - animal.last_fed_time).total_seconds() / 3600
        animal.hunger = min(1.0, animal.hunger + hours_since_fed * 0.1)
        
        # 更新快乐度
        hours_since_pet = (current_time - animal.last_pet_time).total_seconds() / 3600
        animal.happiness = max(0.0, animal.happiness - hours_since_pet * 0.05)
        
        # 检查是否可以产出
        if animal.hunger < 0.3 and animal.happiness > 0.7:
            animal.product_ready = True

# ========== API接口 ==========

@app.get("/")
async def root():
    return {"message": "像素农场游戏服务器", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.post("/register", response_model=Dict[str, Any])
async def register_player(player_data: PlayerRegister):
    """玩家注册"""
    # 检查用户名是否已存在
    for player in db.players.values():
        if player.username == player_data.username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户名已存在"
            )
    
    # 创建新玩家
    player_id = generate_id("player_")
    session_token = generate_id("session_")
    
    # 初始化技能
    skills = {}
    for skill_type in SkillType:
        skills[skill_type] = {
            "level": 1,
            "experience": 0,
            "next_level_exp": 100
        }
    
    player_state = PlayerState(
        player_id=player_id,
        username=player_data.username,
        skills=skills,
        inventory={
            "wood": 10,
            "stone": 5,
            "seeds_wheat": 5
        }
    )
    
    # 保存到数据库
    db.players[player_id] = player_state
    db.player_sessions[session_token] = player_id
    db.land_plots[player_id] = {}
    db.animals[player_id] = {}
    db.buildings[player_id] = {}
    
    # 初始化土地
    for x in range(3):
        for y in range(3):
            plot_id = generate_id("plot_")
            plot = LandPlot(
                plot_id=plot_id,
                x=x,
                y=y,
                crop_status=CropStatus.UNTILLED
            )
            db.land_plots[player_id][plot_id] = plot
    
    return {
        "player_id": player_id,
        "session_token": session_token,
        "message": "注册成功"
    }

@app.post("/login", response_model=Dict[str, Any])
async def login_player(player_data: PlayerRegister):
    """玩家登录"""
    for player_id, player in db.players.items():
        if player.username == player_data.username:
            session_token = generate_id("session_")
            db.player_sessions[session_token] = player_id
            
            # 更新游戏状态
            calculate_crop_growth(player_id)
            update_animal_states(player_id)
            check_order_deadlines()
            
            return {
                "player_id": player_id,
                "session_token": session_token,
                "message": "登录成功"
            }
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="玩家不存在"
    )

@app.get("/player/state", response_model=PlayerState)
async def get_player_state_api(session_token: str):
    """获取玩家状态"""
    player_id = validate_session(session_token)
    if not player_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的会话令牌"
        )
    
    player = get_player_state(player_id)
    if not player:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="玩家不存在"
        )
    
    # 更新游戏时间
    player.game_time = datetime.now()
    
    return player

@app.post("/farm/till")
async def till_land(session_token: str, x: int, y: int):
    """开垦土地"""
    player_id = validate_session(session_token)
    if not player_id:
        raise HTTPException(status_code=401, detail="未授权")
    
    player = get_player_state(player_id)
    if not player:
        raise HTTPException(status_code=404, detail="玩家不存在")
    
    # 查找对应地块
    target_plot = None
    for plot in db.land_plots[player_id].values():
        if plot.x == x and plot.y == y:
            target_plot = plot
            break
    
    if not target_plot:
        raise HTTPException(status_code=404, detail="地块不存在")
    
    if target_plot.crop_status != CropStatus.UNTILLED:
        raise HTTPException(status_code=400, detail="地块无法开垦")
    
    # 消耗能量
    if player.energy < 10:
        raise HTTPException(status_code=400, detail="能量不足")
    player.energy -= 10
    
    # 开