"""CivicPulse dashboard: date, category and area filters, ranked table, trend."""
from pathlib import Path

import pandas as pd
import streamlit as st

# EDIT THESE to match your project
DATA_PATH = Path(__file__).parent / "data" / "data.parquet"
DATE_COL = "date"
CATEGORY_COL = "category"
AREA_COL = "area"

st.set_page_config(page_title="CivicPulse", layout="wide")
st.title("CivicPulse - Service Analytics")


@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_parquet(DATA_PATH)
    missing = {DATE_COL, CATEGORY_COL, AREA_COL} - set(df.columns)
    if missing:
        raise ValueError(f"Columns not found: {missing}. Available: {list(df.columns)}")
    df[DATE_COL] = pd.to_datetime(df[DATE_COL], errors="coerce")
    df = df.dropna(subset=[DATE_COL])
    df[[CATEGORY_COL, AREA_COL]] = df[[CATEGORY_COL, AREA_COL]].fillna("Unknown").astype(str)
    return df


try:
    df = load_data()
except (FileNotFoundError, ValueError) as err:
    st.error(f"Could not load data. {err}")
    st.stop()

if df.empty:
    st.warning("The data file has no rows with a valid date.")
    st.stop()

# Filters (an empty selection means "all")
first, last = df[DATE_COL].min().date(), df[DATE_COL].max().date()
dates = st.sidebar.date_input("Date range", (first, last), min_value=first, max_value=last)
categories = st.sidebar.multiselect("Category", sorted(df[CATEGORY_COL].unique()))
areas = st.sidebar.multiselect("Area", sorted(df[AREA_COL].unique()))

if len(dates) != 2:
    st.info("Pick an end date.")
    st.stop()

mask = df[DATE_COL].dt.date.between(dates[0], dates[1])
if categories:
    mask &= df[CATEGORY_COL].isin(categories)
if areas:
    mask &= df[AREA_COL].isin(areas)
view = df[mask]

if view.empty:
    st.warning("No records match these filters. Widen the date range or clear a filter.")
    st.stop()

col1, col2, col3 = st.columns(3)
col1.metric("Records", f"{len(view):,}")
col2.metric("Top area", view[AREA_COL].mode().iat[0])
col3.metric("Top category", view[CATEGORY_COL].mode().iat[0])

# Ranking: area and category pairs by number of records
st.subheader("Ranked by number of records")
ranked = (
    view.groupby([AREA_COL, CATEGORY_COL])
    .size()
    .reset_index(name="records")
    .sort_values("records", ascending=False)
    .reset_index(drop=True)
)
ranked["share %"] = (ranked["records"] / len(view) * 100).round(1)
ranked.index += 1
st.dataframe(ranked, width="stretch")
st.download_button("Download table as CSV", ranked.to_csv(index_label="rank"), "ranked.csv", "text/csv")

st.subheader("Trend")
period = st.radio("Group by", ["Day", "Week", "Month"], horizontal=True)
freq = {"Day": "D", "Week": "W", "Month": "MS"}[period]
trend = view.groupby([pd.Grouper(key=DATE_COL, freq=freq), CATEGORY_COL]).size().unstack(fill_value=0)
# keep empty periods visible as zero
trend = trend.asfreq(freq, fill_value=0)
st.line_chart(trend)
