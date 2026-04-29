# 智能消费风控项目结构

## 新结构

- `backend/app/main.py`
  - FastAPI 启动入口
- `backend/app/api`
  - 只读分析接口
- `backend/app/services`
  - 报告生成、训练封装、分析聚合
- `backend/app/repositories`
  - CSV/JSON 数据读取与缓存
- `frontend`
  - Vite + React + TypeScript 新前端
- `src`
  - 原有训练、推理、风控逻辑，作为兼容域模块保留
- `scripts`
  - 兼容 CLI 入口

## 保留内容

- `python run.py`
  - 仍用于训练
- `python scripts/run_risk_report.py`
  - 仍用于生成 `risk_report.json`
- `src/*`
  - 核心算法逻辑未改写，只做服务化复用

## 新增启动方式

- 后端：`uvicorn backend.app.main:app --reload`
- 前端：`cd frontend && npm install && npm run dev`

## LLM 配置

使用环境变量，不再在源码中保存密钥：

- `LLM_ENABLED=true`
- `LLM_API_KEY=...`
- `LLM_BASE_URL=...`
- `LLM_MODEL=gpt-4o-mini`
