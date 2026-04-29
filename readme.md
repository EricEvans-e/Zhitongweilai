# 智控天眼：智能消费风控项目

智控天眼是一个面向电商消费场景的智能风控分析系统。项目围绕商品宣传文案、用户评论、价格历史和可选的大模型解释能力，自动识别商品可能存在的宣传不一致、评论水军、价格异常等风险，并通过 Web 前端提供可视化驾驶舱、报告中心和单商品详情页。

本项目已经从早期的单体 Streamlit 展示脚本重构为前后端分离架构：后端使用 FastAPI 统一提供分析接口，前端使用 React + Vite + TypeScript 承载交互界面，原有的训练、推理和风控算法保留在 `src/` 中，作为可复用的核心算法层。

## 项目定位

在真实消费平台中，商品风险往往不是单一信号造成的：宣传文案可能夸大承诺，评论区可能出现批量刷评，价格曲线也可能存在先涨价再打折的营销误导。智控天眼的目标是把这些分散信号合并成一份可解释、可追溯、可展示的商品风险报告。

项目适用于以下场景：

- 平台侧商品巡检与风险排序
- 消费者权益保护与异常商品预警
- 商家营销合规辅助检查
- NLP 风控模型训练、验证与演示
- 课程设计、竞赛作品或毕业设计展示

## 核心能力

### 1. 风控驾驶舱

前端提供总览式风控驾驶舱，用于快速查看商品总量、评论规模、平均风险分、高风险商品入口和风险分布。驾驶舱适合做全局巡检，也适合从风险排序中进入单商品深度分析。

### 2. 报告中心

报告中心基于后端聚合后的 `risk_report.json` 展示商品风险清单，支持按类目、风险等级、关键词、最低分数等条件筛选，并支持按风险分、评论数、商品 ID 排序。

### 3. 单商品详情

单商品详情页展示商品基础信息、综合风险分、风险等级、置信度、风险模块拆解、评论样本、价格历史和原始报告字段。用户可以从全局列表进入具体商品，查看系统判定风险的依据。

### 4. 宣传与评论一致性分析

一致性模块会抽取宣传文案中的强承诺表达，将宣传句与评论句做语义匹配，结合负面评论概率、负面词命中和语义证据，评估“宣传是否被评论侧反向证据削弱”。接口支持调整相似度阈值和证据数量，用于动态预览一致性风险。

### 5. 评论水军与模板化风险识别

水军风险模块会对评论做归一化处理，并结合重复文本、模板聚类、极短评论、极端情绪等信号计算刷评嫌疑。该模块输出可解释证据，便于定位异常评论簇。

### 6. 价格异常识别

价格风险模块读取商品历史价格序列，识别活动前明显涨价、活动期回落到基准价附近、当前价格异常偏高等情况，用于发现疑似“先涨后降”或异常高价。

### 7. 多模块风险融合

最终风险分由一致性风险、评论水军风险和价格风险加权融合得到。融合逻辑会根据商品类目使用不同权重，例如对参数敏感类商品更关注宣传一致性，对服务和内容类商品更关注评论异常。

### 8. 可选 LLM 分析与问答

项目支持通过环境变量接入兼容 OpenAI API 的大模型服务。开启后，系统可以为高风险商品生成简短风险解读，也可以在商品详情页基于商品上下文回答问题。未配置 LLM 时，相关能力会自动降级，不影响核心风控流程。

## 技术栈

| 层级 | 技术 |
| --- | --- |
| 后端服务 | FastAPI, Uvicorn, Pydantic |
| 数据处理 | pandas, numpy, scikit-learn |
| NLP 与模型 | jieba, transformers, torch, sentencepiece |
| 前端框架 | React 18, Vite, TypeScript |
| 前端数据与路由 | TanStack Query, React Router |
| 可视化 | ECharts, echarts-for-react |
| 测试 | pytest, Vitest, Testing Library |
| LLM 接入 | OpenAI Python SDK，支持自定义 Base URL |

## 目录结构

```text
.
├── backend/                 FastAPI 后端服务
│   └── app/
│       ├── api/             API 路由
│       ├── core/            配置、日志、异常处理
│       ├── domain/          风控领域封装
│       ├── providers/       LLM 提供方封装
│       ├── repositories/    CSV/JSON 数据读取
│       ├── schemas/         接口数据模型
│       └── services/        分析、报告、训练服务
├── frontend/                React + Vite 前端
│   └── src/
│       ├── api/             前端 API Client 与类型
│       ├── components/      通用组件
│       ├── pages/           首页、驾驶舱、报告中心、详情页
│       ├── routes/          路由配置
│       └── styles/          全局样式
├── src/                     原有训练、推理、风控算法
├── scripts/                 命令行脚本
├── data/demo/               Demo 数据与风险报告
├── docs/                    架构说明
├── tests/                   后端测试
├── app.py                   兼容旧 Streamlit 入口提示页
├── run.py                   训练入口
├── requirements.txt         Python 依赖
└── environment.yml          Conda 环境配置
```

## Demo 数据

仓库内置了可直接运行前后端的 Demo 数据：

- `data/demo/products.csv`：商品基础信息，当前包含 200 个商品
- `data/demo/reviews.csv`：评论数据，当前包含 66773 条评论
- `data/demo/price_history.csv`：价格历史，当前包含 12000 条价格记录
- `data/demo/risk_report.json`：已生成的风险报告，当前包含 200 个商品的分析结果

主要字段如下：

| 文件 | 关键字段 |
| --- | --- |
| `products.csv` | `product_id`, `cat`, `promo_text` |
| `reviews.csv` | `product_id`, `review_id`, `text`, `label`, `cat` |
| `price_history.csv` | `product_id`, `date`, `price`, `tag` |
| `risk_report.json` | `meta`, `items[].product_id`, `items[].risk` |

## 快速开始

### 1. 准备 Python 环境

建议使用 Python 3.10 或更高版本。

```powershell
pip install -r requirements.txt
```

如果使用 Conda，也可以执行：

```powershell
conda env update -f environment.yml
conda activate ztwl
```

### 2. 启动后端

在项目根目录执行：

```powershell
uvicorn backend.app.main:app --reload
```

默认地址：

- 后端服务：`http://127.0.0.1:8000`
- 健康检查：`http://127.0.0.1:8000/api/health`
- Swagger 文档：`http://127.0.0.1:8000/docs`

### 3. 启动前端

打开另一个终端：

```powershell
cd frontend
npm install
npm run dev
```

默认地址：

- 前端页面：`http://127.0.0.1:5173`

### 4. 访问页面

前端包含以下页面：

- `/`：项目首页
- `/dashboard`：风控驾驶舱
- `/report-center`：报告中心
- `/products/:productId`：单商品详情

## 常用命令

### 运行后端测试

```powershell
pytest
```

### 运行前端测试

```powershell
cd frontend
npm test
```

### 构建前端

```powershell
cd frontend
npm run build
```

### 生成 Demo 数据

```powershell
python scripts/make_demo_data.py
```

### 生成风险报告

```powershell
python scripts/run_risk_report.py
```

### 训练情感分类模型

```powershell
python run.py
```

也可以传入参数，例如：

```powershell
python run.py --clf_epochs 3 --clf_batch_size 16 --base_model hfl/chinese-roberta-wwm-ext
```

训练输出默认保存到 `models/`，运行结果保存为 `run_result.json`。这些文件通常较大，默认不纳入 Git。

## 后端接口

接口默认前缀为 `/api`。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/health` | 健康检查 |
| `GET` | `/api/dashboard/summary` | 获取总览统计 |
| `GET` | `/api/products` | 获取商品列表，支持筛选、搜索、排序和分页 |
| `GET` | `/api/products/{product_id}` | 获取单商品详情 |
| `GET` | `/api/products/{product_id}/risk` | 获取单商品风险摘要 |
| `GET` | `/api/products/{product_id}/consistency-preview` | 动态预览一致性风险 |
| `POST` | `/api/products/{product_id}/qa` | 基于商品上下文的 LLM 问答 |

商品列表接口支持的常用查询参数：

| 参数 | 说明 |
| --- | --- |
| `category` | 按商品类目筛选 |
| `risk_levels` | 按风险等级筛选，可多选 |
| `search` | 按商品 ID、类目或宣传文案搜索 |
| `min_score` | 最低风险分 |
| `sort_by` | 排序字段，可选 `score`、`reviews`、`product_id` |
| `page` | 页码 |
| `page_size` | 每页数量 |

一致性预览接口支持：

| 参数 | 说明 |
| --- | --- |
| `sim_threshold` | 语义相似度阈值，范围 `0.1` 到 `0.95` |
| `topn` | 保留的语义证据数量，范围 `1` 到 `30` |

## 环境变量

后端配置均可通过环境变量覆盖。

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `PROJECT_ROOT` | 项目根目录 | 项目根路径 |
| `DEMO_DIR` | `data/demo` | Demo 数据目录 |
| `RISK_REPORT_PATH` | `data/demo/risk_report.json` | 风险报告路径 |
| `PRODUCTS_CSV_PATH` | `data/demo/products.csv` | 商品 CSV |
| `REVIEWS_CSV_PATH` | `data/demo/reviews.csv` | 评论 CSV |
| `PRICE_HISTORY_CSV_PATH` | `data/demo/price_history.csv` | 价格历史 CSV |
| `MODEL_DIR` | `models/clf` | 情感分类模型目录 |
| `API_PREFIX` | `/api` | API 前缀 |
| `ALLOW_ORIGINS` | 本地前端地址 | CORS 白名单 |
| `ALLOW_ORIGIN_REGEX` | localhost/127.0.0.1 | CORS 正则 |
| `DEFAULT_PAGE_SIZE` | `20` | 默认分页大小 |
| `MAX_PAGE_SIZE` | `100` | 最大分页大小 |
| `DEFAULT_CONSISTENCY_THRESHOLD` | `0.45` | 默认一致性相似度阈值 |
| `DEFAULT_CONSISTENCY_TOPN` | `6` | 默认一致性证据数量 |

### LLM 配置

项目不会在源码中保存 API Key。需要大模型能力时，通过环境变量开启：

```powershell
$env:LLM_ENABLED="true"
$env:LLM_API_KEY="your-key"
$env:LLM_BASE_URL="https://your-base-url/v1"
$env:LLM_MODEL="gpt-4o-mini"
$env:LLM_TIMEOUT_SECONDS="45"
```

未开启或未配置密钥时，LLM 摘要和问答会降级返回提示，训练、报告生成、接口查询和前端展示不受影响。

## 风控流程

```text
商品宣传文案 + 用户评论 + 价格历史
        │
        ├── 情感推理：为评论生成负面概率
        ├── 一致性风险：宣传强承诺 + 评论反向证据 + 语义相似度
        ├── 水军风险：重复评论 + 模板聚类 + 极短评论 + 极端情绪
        └── 价格风险：先涨后降 + 异常高价
        │
        ▼
类目自适应权重融合
        │
        ▼
综合风险分、风险等级、置信度、证据与可选 LLM 解读
        │
        ▼
FastAPI 接口 + React 可视化展示
```

风险等级由分数映射得到，前端会展示中文标签和不同等级样式。综合分越高，代表商品越需要人工复核。

## 模型与大文件说明

为了保持 GitHub 仓库轻量，以下文件默认不会上传：

- `models/`：训练后的模型权重，可能超过 GitHub 单文件限制
- `frontend/node_modules/`：前端依赖目录，可通过 `npm install` 重新安装
- `frontend/dist/`：前端构建产物，可通过 `npm run build` 重新生成
- `*.zip`、`*.pdf`：本地打包文件和演示文档
- `run_result.json`：训练运行结果

如果需要重新生成模型，请执行 `python run.py`。如果只需要查看前端和接口效果，仓库内置的 Demo 风险报告已经足够直接运行。

## 开发说明

- 后端入口是 `backend/app/main.py`
- 后端接口统一挂载在 `backend/app/api/router.py`
- 商品分析聚合逻辑在 `backend/app/services/analysis_service.py`
- 风险报告生成逻辑在 `backend/app/services/report_service.py`
- 核心风控算法位于 `src/risk_consistency_semantic.py`、`src/risk_spam.py`、`src/risk_price.py`、`src/risk_fusion.py`
- 前端路由位于 `frontend/src/routes/router.tsx`
- 前端 API 调用封装位于 `frontend/src/api/client.ts`

新增风险模块时，建议按以下方式扩展：

1. 在 `src/` 中实现可独立测试的算法函数。
2. 在 `backend/app/domain/` 中做领域封装。
3. 在 `ReportGenerationService` 中生成模块结果。
4. 在 `AnalysisService` 和 `schemas/api.py` 中补充接口输出。
5. 在前端详情页或驾驶舱中增加展示组件。

## 项目亮点

- 前后端分离，展示层与算法层解耦
- 支持从训练、报告生成到 Web 展示的完整闭环
- 内置 Demo 数据，开箱即可运行
- 风险分数不只是黑盒输出，而是附带模块拆解与证据
- 支持类目自适应权重，适合不同商品类型的风险侧重点
- LLM 能力可选接入，未配置时不会影响基础功能

## 兼容说明

`app.py` 仍保留为旧 Streamlit 入口的提示页，但主界面已经迁移到 React 前端。旧的训练入口 `python run.py`、报告生成入口 `python scripts/run_risk_report.py` 和 Demo 数据生成入口 `python scripts/make_demo_data.py` 仍然可用。
