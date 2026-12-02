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
