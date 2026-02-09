/**
 * 《像素农场》游戏主界面交互脚本
 * 负责UI事件绑定、数据展示、与后端通信及本地数据持久化
 * @version 1.0.0
 * @author 像素农场开发团队
 */

// 游戏状态管理类
class GameState {
    /**
     * 初始化游戏状态
     */
    constructor() {
        this.state = {
            // 玩家信息
            player: {
                id: null,
                name: '农场主',
                level: 1,
                experience: 0,
                gold: 100,
                energy: 100,
                maxEnergy: 100,
                skills: {
                    farming: { level: 1, experience: 0 },
                    mining: { level: 1, experience: 0 },
                    fishing: { level: 1, experience: 0 },
                    foraging: { level: 1, experience: 0 }
                }
            },
            
            // 游戏时间
            gameTime: {
                timestamp: Date.now(),
                year: 1,
                season: 'spring', // spring, summer, autumn, winter
                day: 1,
                hour: 6,
                minute: 0,
                weather: 'sunny' // sunny, rainy, cloudy, stormy
            },
            
            // 农场土地
            farm: {
                plots: {}, // 使用字典存储，key为坐标字符串 "x_y"
                size: { width: 10, height: 10 }
            },
            
            // 动物
            animals: {}, // 使用字典存储，key为动物ID
            
            // 背包物品
            inventory: {
                items: [],
                capacity: 20,
                selectedSlot: 0
            },
            
            // 工具
            tools: {
                slots: [
                    { id: 'hoe', name: '锄头', durability: 100 },
                    { id: 'watering_can', name: '浇水壶', durability: 100 },
                    { id: 'axe', name: '斧头', durability: 100 },
                    { id: 'pickaxe', name: '镐子', durability: 100 },
                    { id: 'fishing_rod', name: '鱼竿', durability: 100 }
                ],
                selected: 0
            },
            
            // 订单系统
            orders: {
                active: [],
                completed: [],
                available: []
            },
            
            // NPC关系
            npcs: {},
            
            // 建筑
            buildings: [],
            
            // 游戏设置
            settings: {
                soundVolume: 0.7,
                musicVolume: 0.5,
                autoSave: true,
                timeScale: 1.0
            },
            
            // 游戏进度
            progress: {
                totalPlayTime: 0,
                cropsHarvested: 0,
                animalsRaised: 0,
                itemsCrafted: 0,
                questsCompleted: 0
            }
        };
        
        this.isOnline = navigator.onLine;
        this.lastSaveTime = 0;
        this.saveInterval = 30000; // 30秒自动保存
        this.API_BASE_URL = 'http://localhost:3000/api';
    }
    
    /**
     * 深度合并对象
     * @param {Object} target - 目标对象
     * @param {Object} source - 源对象
     * @returns {Object} 合并后的对象
     */
    deepMerge(target, source) {
        if (!source || typeof source !== 'object') return target;
        
        for (const key in source) {
            if (source.hasOwnProperty(key)) {
                if (source[key] && typeof source[key] === 'object' && !Array.isArray(source[key])) {
                    if (!target[key] || typeof target[key] !== 'object') {
                        target[key] = {};
                    }
                    this.deepMerge(target[key], source[key]);
                } else {
                    target[key] = source[key];
                }
            }
        }
        return target;
    }
    
    /**
     * 从本地存储加载游戏状态
     * @returns {Promise<boolean>} 是否成功加载
     */
    async loadFromStorage() {
        try {
            const saved = localStorage.getItem('pixel_farm_save');
            if (saved) {
                const parsed = JSON.parse(saved);
                this.deepMerge(this.state, parsed);
                console.log('游戏状态已从本地存储加载');
                return true;
            }
        } catch (error) {
            console.error('加载本地保存失败:', error);
            this.showNotification('加载本地保存失败，使用默认状态', 'error');
        }
        return false;
    }
    
    /**
     * 保存游戏状态到本地存储
     * @returns {Promise<boolean>} 是否成功保存
     */
    async saveToStorage() {
        try {
            const now = Date.now();
            if (now - this.lastSaveTime < 1000) {
                return false; // 防止频繁保存
            }
            
            this.state.gameTime.timestamp = now;
            const saveData = JSON.stringify(this.state);
            localStorage.setItem('pixel_farm_save', saveData);
            this.lastSaveTime = now;
            console.log('游戏状态已保存到本地存储');
            return true;
        } catch (error) {
            console.error('保存到本地存储失败:', error);
            return false;
        }
    }
    
    /**
     * 从服务器同步游戏状态
     * @returns {Promise<boolean>} 是否成功同步
     */
    async syncWithServer() {
        if (!this.isOnline) {
            console.log('离线模式，跳过服务器同步');
            return false;
        }
        
        try {
            const response = await fetch(`${this.API_BASE_URL}/player/state`, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${localStorage.getItem('auth_token')}`
                }
            });
            
            if (!response.ok) {
                throw new Error(`服务器响应错误: ${response.status}`);
            }
            
            const serverState = await response.json();
            this.deepMerge(this.state, serverState);
            console.log('游戏状态已从服务器同步');
            
            // 同步后立即保存到本地
            await this.saveToStorage();
            return true;
        } catch (error) {
            console.error('服务器同步失败:', error);
            this.showNotification('服务器连接失败，使用本地数据', 'warning');
            return false;
        }
    }
    
    /**
     * 更新游戏状态到服务器
     * @param {Object} updates - 要更新的状态片段
     * @returns {Promise<boolean>} 是否成功更新
     */
    async updateToServer(updates) {
        if (!this.isOnline) {
            console.log('离线模式，跳过服务器更新');
            return false;
        }
        
        try {
            // 验证更新数据
            if (!updates || typeof updates !== 'object') {
                throw new Error('无效的更新数据');
            }
            
            const response = await fetch(`${this.API_BASE_URL}/player/state`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${localStorage.getItem('auth_token')}`
                },
                body: JSON.stringify(updates)
            });
            
            if (!response.ok) {
                throw new Error(`服务器响应错误: ${response.status}`);
            }
            
            // 更新本地状态
            this.deepMerge(this.state, updates);
            console.log('游戏状态已更新到服务器');
            return true;
        } catch (error) {
            console.error('服务器更新失败:', error);
            this.showNotification('更新失败，数据将保存在本地', 'warning');
            
            // 失败时仍然更新本地状态
            this.deepMerge(this.state, updates);
            await this.saveToStorage();
            return false;
        }
    }
    
    /**
     * 获取土地地块
     * @param {number} x - X坐标
     * @param {number} y - Y坐标
     * @returns {Object|null} 地块对象或null
     */
    getPlot(x, y) {
        const key = `${x}_${y}`;
        return this.state.farm.plots[key] || null;
    }
    
    /**
     * 更新土地地块
     * @param {number} x - X坐标
     * @param {number} y - Y坐标
     * @param {Object} plotData - 地块数据
     * @returns {Promise<boolean>} 是否成功更新
     */
    async updatePlot(x, y, plotData) {
        const key = `${x}_${y}`;
        const updates = {
            farm: {
                plots: {
                    [key]: plotData
                }
            }
        };
        
        return await this.updateToServer(updates);
    }
    
    /**
     * 获取当前选中的工具
     * @returns {Object} 工具对象
     */
    getSelectedTool() {
        return this.state.tools.slots[this.state.tools.selected];
    }
    
    /**
     * 检查背包是否已满
     * @returns {boolean} 是否已满
     */
    isInventoryFull() {
        return this.state.inventory.items.length >= this.state.inventory.capacity;
    }
    
    /**
     * 添加物品到背包
     * @param {Object} item - 物品对象
     * @returns {Promise<boolean>} 是否成功添加
     */
    async addToInventory(item) {
        if (this.isInventoryFull()) {
            this.showNotification('背包已满！请前往仓库存储物品', 'error');
            return false;
        }
        
        const updates = {
            inventory: {
                items: [...this.state.inventory.items, item]
            }
        };
        
        return await this.updateToServer(updates);
    }
    
    /**
     * 更新游戏时间
     * @param {number} minutes - 增加的分钟数
     * @returns {Promise<boolean>} 是否成功更新
     */
    async updateGameTime(minutes) {
        const newTime = { ...this.state.gameTime };
        newTime.minute += minutes;
        
        // 处理时间进位
        while (newTime.minute >= 60) {
            newTime.minute -= 60;
            newTime.hour += 1;
        }
        
        while (newTime.hour >= 24) {
            newTime.hour -= 24;
            newTime.day += 1;
        }
        
        // 季节和天气逻辑（简化版）
        if (newTime.day > 28) {
            newTime.day = 1;
            const seasons = ['spring', 'summer', 'autumn', 'winter'];
            const currentIndex = seasons.indexOf(newTime.season);
            newTime.season = seasons[(currentIndex + 1) % 4];
            
            if (newTime.season === 'spring') {
                newTime.year += 1;
            }
        }
        
        // 随机天气变化
        if (Math.random() < 0.1) { // 10%几率天气变化
            const weathers = ['sunny', 'rainy', 'cloudy', 'stormy'];
            newTime.weather = weathers[Math.floor(Math.random() * weathers.length)];
        }
        
        const updates = {
            gameTime: newTime,
            progress: {
                totalPlayTime: this.state.progress.totalPlayTime + minutes
            }
        };
        
        return await this.updateToServer(updates);
    }
}

// UI管理器
class UIManager {
    constructor(gameState) {
        this.gameState = gameState;
        this.elements = {};
        this.notificationQueue = [];
        this.isNotificationShowing = false;
    }
    
    /**
     * 初始化UI元素引用
     */
    initializeElements() {
        // 顶部栏元素
        this.elements.timeDisplay = document.getElementById('time_display');
        this.elements.goldDisplay = document.getElementById('gold_display');
        this.elements.energyDisplay = document.getElementById('energy_display');
        
        // 工具栏元素
        this.elements.toolSlots = [
            document.getElementById('tool_slot_1'),
            document.getElementById('tool_slot_2'),
            document.getElementById('tool_slot_3'),
            document.getElementById('tool_slot_4'),
            document.getElementById('tool_slot_5')
        ];
        
        // 底部栏按钮
        this.elements.inventoryButton = document.getElementById('inventory_button');
        this.elements.menuButton = document.getElementById('menu_button');
        
        // 快速操作按钮
        this.elements.quickActions = [
            document.getElementById('quick_action_1'),
            document.getElementById('quick_action_2'),
            document.getElementById('quick_action_3'),
            document.getElementById('quick_action_4')
        ];
        
        // 通知区域
        this.elements.notificationArea = document.getElementById('notification_area');
        this.elements.notificationText = document.getElementById('notification_text');
        this.elements.interactionPrompt = document.getElementById('interaction_prompt');
        
        // 作物状态覆盖层
        this.elements.cropStatusOverlay = document.getElementById('crop_status_overlay');
        
        console.log('UI元素初始化完成');
    }
    
    /**
     * 更新游戏时间显示
     */
    updateTimeDisplay() {
        const time = this.gameState.state.gameTime;
        const seasonNames = {
            spring: '春',
            summer: '夏',
            autumn: '秋',
            winter: '冬'
        };
        
        const weatherIcons = {
            sunny: '☀️',
            rainy: '🌧️',
            cloudy: '☁️',
            stormy: '⛈️'
        };
        
        const timeString = `第${time.year}年 ${seasonNames[time.season]}季 第${time.day}天 ${time.hour.toString().padStart(2, '0')}:${time.minute.toString().padStart(2, '0')} ${weatherIcons[time.weather]}`;
        
        if (this.elements.timeDisplay) {
            this.elements.timeDisplay.textContent = timeString;
        }
    }
    
    /**
     * 更新金币显示
     */
    updateGoldDisplay() {
        if (this.elements.goldDisplay) {
            this.elements.goldDisplay.textContent = `金币: ${this.gameState.state.player.gold}`;
        }
    }
    
    /**
     * 更新体力显示
     */
    updateEnergyDisplay() {
        const player = this.gameState.state.player;
        if (this.elements.energyDisplay) {
            this.elements.energyDisplay.textContent = `体力: ${player.energy}/${player.maxEnergy}`;
            
            // 根据体力值改变颜色
            if (player.energy < 20) {
                this.elements.energyDisplay.style.color = '#ff4444';
            } else if (player.energy < 50) {
                this.elements.energyDisplay.style.color = '#ffaa00';
            } else {
                this.elements.energyDisplay.style.color = '#44ff44';
            }
        }
    }
    
    /**
     * 更新工具栏显示
     */
    updateToolbar() {
        const tools = this.gameState.state.tools;
        
        this.elements.toolSlots.forEach((slot, index) => {
            if (!slot) return;
            
            const tool = tools.slots[index];
            if (tool) {
                // 更新工具图标和名称
                const icon = this.getToolIcon(tool.id);
                slot.innerHTML = `${icon}<br><small>${tool.name}</small>`;
                
                // 高亮选中的工具
                if (index === tools.selected) {
                    slot.style.border = '2px solid #ffaa00';
                    slot.style.backgroundColor = 'rgba(255, 170, 0, 0.2)';
                } else {
                    slot.style.border = '1px solid #666';
                    slot.style.backgroundColor = 'rgba(255, 255, 255, 0.1)';
                }
                
                // 显示耐久度
                if (tool.durability < 30) {
                    slot.style.color = '#ff4444';
                }
            } else {
                slot.innerHTML = '空';
                slot.style.border = '1px dashed #666';
            }
        });
    }
    
    /**
     * 获取工具图标
     * @param {string} toolId - 工具ID
     * @returns {string} 图标字符
     */
    getToolIcon(toolId) {
        const icons = {
            hoe: '⛏️',
            watering_can: '🚰',
            axe: '🪓',
            pickaxe: '⛏️',
            fishing_rod: '🎣'
        };
        return icons[toolId] || '❓';
    }
    
    /**
     * 更新快速操作按钮
     */
    updateQuickActions() {
        const actions = [
            { icon: '🌱', label: '种植', action: 'plant' },
            { icon: '💧', label: '浇水', action: 'water' },
            { icon: '👋', label: '抚摸', action: 'pet' },
            { icon: '📦', label: '收获', action: 'harvest' }
        ];
        
        this.elements.quickActions.forEach((button, index) => {
            if (!button) return;
            
            const action = actions[index];
            if (action) {
                button.innerHTML = `${action.icon}<br><small>${action.label}</small>`;
                button.dataset.action = action.action;
            }
        });
    }
    
    /**
     * 显示通知
     * @param {string} message - 通知消息
     * @param {string} type - 通知类型: 'info', 'success', 'warning', 'error'
     * @param {number} duration - 显示时长(毫秒)
     */
    showNotification(message, type = 'info', duration = 3000) {
        this.notificationQueue.push({ message, type, duration });
        this.processNotificationQueue();
    }
    
    /**
     * 处理通知队列
     */
    processNotificationQueue() {
        if (this.isNotificationShowing || this.notificationQueue.length === 0) {
            return;
        }
        
        this.isNotificationShowing = true;
        const notification = this.notificationQueue.shift();
        
        // 设置通知样式
        const colors = {
            info: '#2196F3',
            success: '#4CAF50',
            warning: '#FF9800',
            error: '#F44336'
        };
        
        if (this.elements.notificationArea && this.elements.notificationText) {
            this.elements.notificationArea.style.backgroundColor = colors[notification.type];
            this