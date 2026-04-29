# -*- coding: utf-8 -*-
from __future__ import annotations

import streamlit as st


st.set_page_config(page_title="智能消费风控天眼", page_icon=":warning:", layout="wide")

st.title("智能消费风控天眼")
st.info("主界面已迁移到新的前后端结构。")

st.markdown(
    """
    当前兼容入口仅保留启动说明，原有训练、报告生成和风控逻辑均已保留并迁移到新的服务层。

    推荐启动方式：

    - 后端：`uvicorn backend.app.main:app --reload`
    - 前端：`cd frontend && npm install && npm run dev`
    - 训练：`python run.py`
    - 报告生成：`python scripts/run_risk_report.py`
    """
)
