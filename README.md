# Trip Planner · 智能旅行助手

一个基于 **HelloAgents 框架**的智能旅行助手全栈项目：输入目的地、日期和偏好，系统自动生成完整的旅行行程（景点 + 餐饮 + 酒店 + 预算），并支持地图可视化、行程编辑和导出。

> 🎓 这是我在学习《Hello-Agents》过程中独立完成的实战项目，用于展示 AI Agent 工程能力。

## ✨ 核心功能

- **智能行程规划**：输入目的地、日期、偏好，自动生成完整行程
- **地图可视化**：景点标注 + 游览路线
- **预算计算**：门票 / 酒店 / 餐饮 / 交通费用自动汇总
- **行程编辑**：增删景点、调整顺序，地图与预算实时联动
- **导出**：保存为 PDF / 图片

## 🏗️ 技术架构

前后端分离，四层架构：

```
前端层   Vue3 + TypeScript
后端层   FastAPI
Agent层  HelloAgents（4 个专职 Agent 协作）
外部层   高德地图 API + Unsplash + LLM
```

## 🤖 多 Agent 协作设计

| Agent | 职责 |
|-------|------|
| 景点搜索 Agent | 找出目的地值得去的景点 |
| 天气查询 Agent | 查询出行期间的天气 |
| 酒店推荐 Agent | 按预算推荐酒店 |
| 行程规划 Agent | 编排者，整合前三者结果生成完整行程 |

## 🔌 MCP 集成

外部服务（高德地图、Unsplash）通过 **MCP（Model Context Protocol）** 统一接入，而非硬编码 API 调用，实现服务商可替换。

## 📁 项目结构

```
trip-planner/
├── backend/              # FastAPI 后端
│   └── app/
│       ├── agents/       # 多 Agent 实现
│       ├── api/          # API 路由
│       ├── models/       # Pydantic 数据模型
│       ├── services/     # 服务层
│       └── tools/        # MCP 工具
└── frontend/             # Vue3 前端
    └── src/
        ├── views/        # 页面组件
        ├── services/     # API 服务
        ├── types/        # TS 类型定义
        └── router/       # 路由
```

## 🚀 快速开始

> 文档完善中，详见 backend / frontend 各自的说明。

## 🎯 技术亮点

1. **多 Agent 协作**：职责单一 + 可并行 + 编排者模式
2. **MCP 协议集成**：外部服务统一接入，服务商可替换
3. **前后端分离**：Pydantic 数据契约 + TypeScript 类型对齐

## 📅 开发日志

> 按「每天一个阶段」的节奏推进，记录每个阶段的目标、产出与踩坑，作为项目成长记录与面试复盘材料。

### 阶段 0 · 项目初始化 ✅
- **产出**：项目目录骨架、`.gitignore`、README 蓝图
- **要点**：前后端分离结构（`backend/` + `frontend/`），后端按 `models / tools / agents / api / services` 分层

### 阶段 1 · Pydantic 数据模型 ✅
- **产出**：`backend/app/models/schemas.py`（9 个模型）+ `test_models.py`（6 项验证）
- **设计思路**：自底向上建模——`Location`（坐标）→ `Attraction/Meal/Hotel/WeatherInfo`（实体）→ `DayPlan/Budget/TripPlan`（聚合），输入与输出分离（`TripPlanRequest` vs `TripPlan`）
- **踩坑记录**：
  - Pydantic 2 默认做「宽松类型转换」，字符串 `"60"` 会自动转成 `int`；如需严格校验需显式配置 `strict` 模式
  - 列表字段默认值要用 `default_factory=list` 而非 `default=[]`，避免实例间共享同一列表
  - `field_validator` 配合 `mode="before"` 实现脏数据清洗（如高德温度 `"16°C"` → `16`）

### 阶段 2 · MCP 工具封装 ⏳
- **目标**：将高德地图 / Unsplash 封装为 MCP 工具，让 Agent 能调用真实数据
- **状态**：待开始（需先申请高德地图 Web 服务 Key、Unsplash Access Key）

### 阶段 3 · 多 Agent 协作 ⬜
- **目标**：规划 / 搜索 / 总结等多个专职 Agent 协作生成行程

### 阶段 4 · FastAPI 后端 ⬜
- **目标**：将 Agent 能力暴露为 HTTP API，承接前端请求

### 阶段 5 · Vue3 前端 ⬜
- **目标**：行程展示、地图可视化、预算联动

### 阶段 6 · 收尾 ⬜
- **目标**：README 完善、部署上线、简历话术沉淀
