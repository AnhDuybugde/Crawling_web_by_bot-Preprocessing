import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import streamlit as st
import pandas as pd
from utils.db_utils import get_data
from utils.plot_utils import plot_chart
from datetime import datetime

st.title("📊 Visualization Dashboard")

# Load dữ liệu từ SQL Server
df = get_data()
st.write("### Dữ liệu mẫu", df.head())

# Chọn loại biểu đồ
chart_type = st.selectbox(
    "Chọn loại biểu đồ:",
    ["Histogram", "Boxplot", "Scatter", "Bar", "Heatmap (corr)"]
)

# Chọn cột
all_cols = df.columns.tolist()

# Ẩn chọn cột khi là Heatmap
if chart_type == "Heatmap (corr)":
    x_col, y_col = None, None
    st.info("🔍 Heatmap sẽ tự động dùng toàn bộ các cột số trong dữ liệu.")
else:
    x_col = st.selectbox("Chọn cột X:", all_cols)
    y_col = st.selectbox("Chọn cột Y:", all_cols) if chart_type in ["Boxplot", "Scatter", "Bar"] else None

# ======================================================
# 🧠 Bấm nút vẽ -> lưu thông tin vào session_state
# ======================================================
if st.button("Vẽ biểu đồ"):
    st.session_state["chart_info"] = {
        "chart_type": chart_type,
        "x_col": x_col,
        "y_col": y_col
    }
    plot_chart(df, x_col, y_col, chart_type)

# ======================================================
# 💾 Nút lưu biểu đồ (hiện ra nếu đã từng vẽ)
# ======================================================
if "chart_info" in st.session_state:
    info = st.session_state["chart_info"]
    if st.button("💾 Lưu biểu đồ"):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"{info['chart_type']}_{info['x_col']}_{info['y_col'] or 'none'}_{timestamp}.png"
        save_path = os.path.join(os.path.dirname(__file__), '..', 'plots', file_name)
        save_path = os.path.abspath(save_path)
        plot_chart(df, info['x_col'], info['y_col'], info['chart_type'], save_path=save_path)