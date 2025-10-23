import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
import streamlit as st
import os

def plot_chart(df, x_col, y_col=None, chart_type="Histogram", save_path=None):
    """
    Hàm vẽ biểu đồ cho dataframe df
    chart_type: "Histogram", "Boxplot", "Scatter", "Bar", "Heatmap (corr)"
    Nếu save_path != None thì lưu ảnh vào đó.
    """
    plt.figure(figsize=(10, 6))
    sns.set(font_scale=0.8)

    if chart_type == "Histogram":
        data = df[x_col].copy()
        if data.isnull().sum() > 0:
            data = data.fillna("Missing")
            sns.countplot(x=data)
        else:
            sns.histplot(data, bins=30, kde=True)
        plt.xlabel(x_col)
        plt.ylabel("Frequency / Count")

    elif chart_type == "Boxplot":
        data = df.copy()
        if y_col and data[y_col].isnull().any():
            data[y_col] = data[y_col].fillna("Missing")
        if data[x_col].isnull().any() and pd.api.types.is_categorical_dtype(data[x_col]):
            data[x_col] = data[x_col].fillna("Missing")
        if y_col:
            sns.boxplot(x=data[x_col], y=data[y_col])
        else:
            sns.boxplot(x=data[x_col])

    elif chart_type == "Scatter":
        sns.scatterplot(x=df[x_col], y=df[y_col])

    elif chart_type == "Bar":
        data = df.copy()
        if df[x_col].isnull().any():
            data[x_col] = data[x_col].fillna("Missing")
        if df[y_col].isnull().any():
            data[y_col] = df[y_col].fillna(0)
        sns.barplot(x=data[x_col], y=data[y_col])

    elif chart_type == "Heatmap (corr)":
        data = df.copy()

        # Encode object/category → numeric
        for col in data.select_dtypes(include=["object", "category"]).columns:
            data[col] = data[col].astype("category").cat.codes

        # Chỉ giữ numeric
        data = data.select_dtypes(include=["int", "float"]).copy()

        # Bỏ cột toàn NaN hoặc chỉ có 1 giá trị
        data = data.loc[:, data.nunique(dropna=True) > 1]
        data = data.fillna(-1)

        if data.shape[1] < 2:
            st.warning("⚠️ Không đủ cột số để tính tương quan (ít hơn 2 cột).")
        else:
            # Log-transform các cột skewed
            log_transformed = []
            for col in data.columns:
                if abs(data[col].skew()) > 1:
                    data[col] = np.log1p(data[col].clip(lower=0))
                    log_transformed.append(col)

            # Tính corr
            corr = data.corr()

            if corr.isnull().all().all():
                st.warning("⚠️ Ma trận tương quan toàn NaN — có thể do dữ liệu hằng hoặc thiếu biến số.")

    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()

    # ✅ Lưu biểu đồ nếu có đường dẫn
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        plt.savefig(save_path, bbox_inches='tight')
        st.success(f"📁 Biểu đồ đã được lưu vào: `{save_path}`")

    st.pyplot(plt)
