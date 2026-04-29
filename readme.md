# 智能消费风控项目

本项目已从原来的单体 Streamlit 展示脚本重构为：

- `FastAPI` 后端
- `React + Vite + TypeScript` 前端
- 保留原有 `src/` 风控、训练、推理逻辑
- 保留原有 CLI 用法

## 目录结构

```text
backend/                 FastAPI 后端
frontend/                React 前端
src/                     原有训练/推理/风控逻辑
scripts/                 兼容 CLI 脚本
data/demo/               Demo 数据与 risk_report.json
models/                  训练输出模型
tests/                   后端与前端测试
docs/architecture.md     架构说明
```

## 保留的原有能力

- 训练入口：`python run.py`
- 风控报告生成：`python scripts/run_risk_report.py`
- Demo 数据生成：`python scripts/make_demo_data.py`

## 新增启动方式

### 1. Python 环境

```powershell
conda activate ztwl
pip install -r requirements.txt
```

也可以直接使用：

```powershell
conda env update -f environment.yml
```

### 2. 启动后端

```powershell
uvicorn backend.app.main:app --reload
```

默认地址：

- `http://127.0.0.1:8000`
- 健康检查：`http://127.0.0.1:8000/api/health`

### 3. 启动前端

```powershell
cd frontend
npm install
npm run dev
```

默认地址：

- `http://127.0.0.1:5173`

## 主要接口

- `GET /api/health`
- `GET /api/dashboard/summary`
- `GET /api/products`
- `GET /api/products/{product_id}`
- `GET /api/products/{product_id}/risk`
- `GET /api/products/{product_id}/consistency-preview`
- `POST /api/products/{product_id}/qa`

## LLM 配置

项目不再允许在源码中硬编码 API Key。通过环境变量配置：

```powershell
$env:LLM_ENABLED="true"
$env:LLM_API_KEY="your-key"
$env:LLM_BASE_URL="https://your-base-url/v1"
$env:LLM_MODEL="gpt-4o-mini"
```

未配置时，LLM 功能会自动降级，不影响训练、报告生成和分析接口。

## 兼容说明

- `app.py` 现在是兼容提示页，不再承担主界面职责
- 新前端只做展示与交互，风险计算逻辑统一由后端服务提供
- 原始 `risk_report.json` 语义保留，前端不再直接读取本地文件
