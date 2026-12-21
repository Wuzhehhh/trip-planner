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

### 首次初始化（仅新电脑第一次运行需要）
```bash
# 后端：复制模板并填入真实 AMAP_KEY 与 DEEPSEEK_API_KEY
cd backend
cp .env.example .env
pip install -r requirements.txt

# 前端：安装依赖
cd ../frontend
npm install
```

### 日常启动（已配置好 `.env` 后，每次只需跑下面两步）

**1. 启动后端（FastAPI · 8000 端口）**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```
启动后可访问：[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)（Swagger 交互文档）与 [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)（健康检查）。

**2. 启动前端（Vue3 + TypeScript · 5173 端口）**
```bash
cd frontend
npm run dev
```
启动后浏览器打开：[http://localhost:5173](http://localhost:5173)。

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

### 阶段 2 · MCP 工具封装 ✅
- **产出**：`backend/app/tools/config.py`、`amap_tool.py`（高德真实景点/天气 API）、`mcp_server.py`（`FastMCP` 工具注册）
- **要点**：配置与业务解耦（`.env` + `.env.example` + `ToolConfig`），真实地理坐标与天气清洗入模

### 阶段 3 · 多 Agent 协作 ✅
- **产出**：`backend/app/agents/llm_client.py`、`workers.py`（景点/天气/酒店三专员）、`planner.py`（总管编排者）
- **要点**：
  - OpenAI 兼容客户端 + JSON Mode 统一封装
  - 三个无依赖 Worker 使用 `ThreadPoolExecutor` 并发调度降耗时
  - WeatherAgent 采用「本地字典优先 + LLM 兜底」策略控成本
  - 总管输出经 `TripPlan.model_validate_json()` 强校验，失败触发 Self-Correction 自动修正重试

### 阶段 4 · FastAPI 后端 ✅
- **产出**：`backend/app/main.py`、`api/trip.py`、`services/trip_service.py`
- **要点**：路由层（`api/`）- 服务层（`services/`）- Agent 层（`agents/`）三层解耦；配置 CORS 中间件；提供 `GET /health` 健康检查、`POST /api/trip/plan` 行程接口与 `/docs` 自动 Swagger 文档

### 阶段 5 · Vue3 前端 ✅
- **产出**：`frontend/src/types/trip.ts`、`services/tripApi.ts`、`App.vue`、`style.css`
- **要点**：TypeScript 类型与后端 Pydantic 模型 100% 对齐；Apple 极简毛玻璃顶栏 + 便当盒 Bento Grid 展板；`/health` 实时状态灯；支持纯前端切换天数、移除景点/餐食实时重算预算、高德定位直达与导出 PDF

### 阶段 6 · 收尾与面试沉淀 ✅
- **产出**：完善双阶段启动文档（首次初始化 / 日常启动防误覆盖 `.env`）、四层全链路复盘、简历 STAR 亮点与一面高频深挖话术沉淀
- **AI 协作方式**：按「架构定契约 → 分阶段推进 → Swagger / 端到端实测排错 → 逐层原理复盘」模式与 AI 协作，确保全链路无黑盒代码
