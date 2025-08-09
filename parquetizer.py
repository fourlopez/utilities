# parquet_maker_sidebar.py

import io
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Parquetizer", layout="wide")


# --- Sidebar controls ---
st.sidebar.header("Parquetizer")
file = st.sidebar.file_uploader("Upload a CSV or Excel file", type=["csv", "xlsx", "xls"])

def read_uploaded(f, sheet=None):
    name = f.name.lower()
    if name.endswith(".csv"):
        return pd.read_csv(f)
    elif name.endswith((".xlsx", ".xls")):
        return pd.read_excel(f, sheet_name=sheet)
    else:
        raise ValueError("Unsupported file type")

def summarize_dataframe(df: pd.DataFrame):
    st.subheader("Preview")
    st.dataframe(df, use_container_width=True)

    st.subheader("Dataset Summary")
    duplicate_count = df.duplicated().sum()
    st.code(f"Shape: {(df.shape[0], df.shape[1])}, Duplicate Rows: {duplicate_count}")
    st.code("Columns: " + ", ".join(map(str, df.columns)))

    rows = []
    for col in df.columns:
        s = df[col]
        dtype = s.dtype
        non_null = s.notnull().sum()
        nulls = s.isnull().sum()
        uniq = s.nunique()

        total = mean = minv = maxv = modev = ""
        if pd.api.types.is_numeric_dtype(s):
            total = s.sum()
            mean = s.mean()
            minv = s.min()
            maxv = s.max()
            modev = s.mode().iloc[0] if not s.mode().empty else ""
        elif pd.api.types.is_object_dtype(s) or pd.api.types.is_categorical_dtype(s):
            modev = s.mode().iloc[0] if not s.mode().empty else ""

        rows.append([col, dtype, non_null, nulls, uniq, total, mean, modev, minv, maxv])

    summary_df = pd.DataFrame(rows, columns=[
        "Column", "Type", "Non-Null", "Null Count", "Unique",
        "Total", "Mean", "Mode", "Min", "Max"
    ])
    st.subheader("Column Summary")
    st.dataframe(summary_df, use_container_width=True)

def to_parquet_bytes(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    df.to_parquet(buf, engine="pyarrow", index=False)
    return buf.getvalue()

if file:
    sheet = None
    if file.name.lower().endswith((".xlsx", ".xls")):
        xls = pd.ExcelFile(file)
        sheet = st.selectbox("Select sheet", xls.sheet_names, index=0)
        file.seek(0)  # reset pointer after ExcelFile peek

    try:
        df = read_uploaded(file, sheet=sheet)
        summarize_dataframe(df)

        # Combined "Parquetize and Download" button
        parquet_bytes = to_parquet_bytes(df)
        out_name = f"{Path(file.name).stem}.parquet"
        st.sidebar.download_button(
            "Parquetize & Download",
            data=parquet_bytes,
            file_name=out_name,
            mime="application/octet-stream",
        )
    except Exception as e:
        st.error(str(e))
else:
    st.info("Upload a CSV or Excel file in the sidebar to begin.")
