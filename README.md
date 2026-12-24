<div align="center">

# 安心保 · 智能保险顾问与保险商城

**基于 LangGraph 多 Agent 编排的智能保险咨询 / 推荐 / 投保演示平台**

FastAPI · LangGraph · LangChain · Milvus RAG · PostgreSQL · React + Ant Design

</div>

---

## 项目简介

「安心保」是一个面向保险场景的智能客服与保险商城演示项目，由三部分组成：

| 模块 | 说明 |
| --- | --- |
| `agent-service` | 基于 FastAPI + LangGraph 的智能保险顾问后端：意图路由、多 Agent 编排、RAG 条款问答、方案推荐与人工确认、SSE 流式输出 |
| `frontend` | React 18 + Ant Design 保险商城与智能顾问前端：产品商城、AI 顾问对话、方案确认卡片、引用溯源展示 |
| `deploy` | Docker Compose 一键部署 PostgreSQL（自动初始化表结构与演示数据）、Milvus 向量库与 Attu 控制台 |

## 核心特性

- **多 Agent 编排**：LangGraph `StateGraph` 实现意图路由（规则寒暄 + LLM 结构化输出）与工作流分发（闲聊 / 推荐方案 / 理赔 / 转人工 / 兜底）
- **RAG 条款问答**：条款 PDF 经 MinerU 解析、父子块切分入库 Milvus（稠密 + BM25 稀疏混合检索 + 重排），回答带 `[ref-001]` 引用溯源
- **方案推荐与人工确认**：子 Agent 调用工具查询候选产品、推荐保险组合，通过 LangGraph `interrupt` 中断等待用户在前端确认（approve / reject）后保存方案
- **流式对话**：基于 LangGraph v3 流事件协议 + FastAPI SSE，实时推送 `message` / `additional_info` / `interrupt` / `done` 事件
- **会话持久化**：消息与图状态由 `AsyncPostgresSaver` 检查点保存，支持历史回放与中断恢复

## 系统架构

```mermaid
flowchart LR
    FE[React 前端] -->|SSE /api/v1/chat| API[FastAPI agent-service]
    API --> ORCH[LangGraph 主图编排]
    ORCH --> ROUTE[route 意图识别]
    ROUTE --> CHAT[chitchat 闲聊]
    ROUTE --> ADV[recommendation_plan 保险顾问子 Agent]
    ROUTE --> CLAIM[claim 理赔]
    ROUTE --> HUMAN[human_handoff 转人工]
    ROUTE --> FB[fallback 兜底]
    ADV --> T1[query_candidate_products]
    ADV --> T2[query_product_clause]
    ADV --> T3[save_insurance_plan]
    T2 --> RAG[(Milvus 条款向量库)]
    T3 --> PG[(PostgreSQL)]
    API --> PG
```

### 主图工作流

```mermaid
flowchart TD
    START((START)) --> route
    route -->|规则命中寒暄/闲聊| END1((END))
    route -->|recommendation_plan| advisor[保险顾问子 Agent<br/>create_agent + 3 个工具]
    route --> claim[claim 理赔]
    route --> human_handoff[human_handoff 转人工]
    route --> fallback[fallback 兜底]
    advisor --> END2((END))
    claim --> END3((END))
    human_handoff --> END4((END))
    fallback --> END5((END))
```

保险顾问工具：

| 工具 | 作用 |
| --- | --- |
| `query_candidate_products` | 按险种 / 保费预算查询候选产品，并通过自定义事件推送产品卡片 |
| `query_product_clause` | 条款 RAG 检索，返回带 `ref-xxx` 编号的条款片段（含引用事件） |
| `save_insurance_plan` | `interrupt` 中断等待用户确认方案（approve / reject），确认后写入 `insurance_plans` / `insurance_plan_items` |

## 技术栈

| 层 | 技术 |
| --- | --- |
| 后端框架 | Python 3.14 · FastAPI · Uvicorn |
| Agent 编排 | LangGraph（StateGraph / create_agent / interrupt / Checkpointer）· LangChain |
| 模型服务 | DeepSeek（对话）· DashScope（Embedding、Milvus 重排） |
| 数据存储 | PostgreSQL 16（业务数据 + LangGraph 检查点）· Milvus v3（混合检索） |
| 文档解析 | MinerU · pypdf |
| 前端 | React 18 · TypeScript · Vite · Ant Design |
| 部署 | Docker Compose（PostgreSQL / Milvus / etcd / MinIO / Attu） |

## 目录结构

```text
hm-insurance/
├── agent-service/              # 智能保险顾问后端（FastAPI + LangGraph）
│   ├── app/
│   │   ├── agents/             # 意图路由、子 Agent、工具、主图编排
│   │   ├── core/               # 配置与日志
│   │   ├── infra/              # 数据库与 LangGraph Checkpointer
│   │   ├── modules/            # 业务模块：product / chat / chat_thread / insurance_plan
│   │   └── rag/                # RAG 管道、检索器
│   ├── data/raw/               # 条款与费率表 PDF 原始数据
│   ├── notebook/               # 学习示例 Notebook
│   ├── scripts/ingest_rag.py   # RAG 知识库构建脚本
│   └── .env.example
├── frontend/                   # React + Ant Design 保险商城前端
├── deploy/                     # Docker Compose 与 PostgreSQL 初始化脚本
│   ├── docker-compose.yml
│   ├── postgres/init/          # 业务库 / Agent 库初始化 SQL（含演示数据）
│   └── milvus/user.yaml.example
└── README.md
```

## 快速开始

### 1. 启动基础设施

```powershell
cd deploy
Copy-Item milvus/user.yaml.example milvus/user.yaml   # 填写真实 DashScope apikey（Milvus 重排使用）
docker compose up -d
```

- PostgreSQL `localhost:5432`（自动初始化业务表结构、12 个演示产品与演示数据）
- Milvus `localhost:19530`；Attu 控制台 `http://localhost:3000`

### 2. 启动后端 agent-service

```powershell
cd agent-service
Copy-Item .env.example .env                           # 填写 DEEPSEEK_API_KEY、DASHSCOPE_API_KEY、MINERU_TOKEN 等
uv sync
uv run python scripts/ingest_rag.py                   # 首次运行：构建 RAG 条款知识库
uv run python -m app.main                             # 启动：http://127.0.0.1:8001
```

API 文档：`http://127.0.0.1:8001/docs`

### 3. 启动前端

```powershell
cd frontend
npm install
npm run dev                                           # http://localhost:5173
```

## 核心接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 健康检查 |
| GET | `/api/v1/products` | 产品分页列表（可按险种过滤） |
| GET/POST/PATCH/DELETE | `/api/v1/chat-threads` | 会话管理 |
| GET | `/api/v1/chat-threads/{id}/messages` | 会话消息历史（含附加信息与中断） |
| POST | `/api/v1/chat` | 流式对话（SSE） |

SSE 事件类型：`message`（文本增量）· `additional_info`（产品卡片 / 条款引用）· `interrupt`（方案确认）· `done`（结束）

## 环境变量

完整配置项见 [`agent-service/.env.example`](agent-service/.env.example)（数据库、DeepSeek、DashScope、Milvus、MinerU 等）。

## 安全说明

- `.env`、`deploy/milvus/user.yaml` 等含密钥的本地配置已被 `.gitignore` 忽略，仓库只保留 `.example` 模板
- 请勿在代码、提交历史或 Issue 中泄露任何 API Key
