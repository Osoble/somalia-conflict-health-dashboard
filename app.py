import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# -----------------------------
# Page setup
# -----------------------------
st.set_page_config(
    page_title="Somalia Conflict Health Burden Dashboard",
    layout="wide"
)

# -----------------------------
# Password protection
# -----------------------------
def check_password():
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False

    if st.session_state["password_correct"]:
        return True

    st.title("Somalia Conflict-Related Health Burden Dashboard")
    st.write("Please enter the password to access the dashboard.")

    password = st.text_input("Password", type="password")

    if st.button("Login"):
        if password == "somalia2026":
            st.session_state["password_correct"] = True
            st.rerun()
        else:
            st.error("Incorrect password. Please try again.")

    return False


if not check_password():
    st.stop()

# -----------------------------
# Dashboard title
# -----------------------------
st.title("Somalia Conflict-Related Health Burden Dashboard")
st.write(
    "Interactive one-page dashboard showing conflict-related deaths and DALYs in Somalia, "
    "2006–2023, with uncertainty and forecasted deaths through 2027."
)

# -----------------------------
# Load data
# -----------------------------
BASE_DIR = Path(__file__).parent

df = pd.read_csv(BASE_DIR / "cleaned_somalia_conflict_burden.csv")
forecast = pd.read_csv(BASE_DIR / "forecast_somalia_conflict_deaths.csv")
summary = pd.read_csv(BASE_DIR / "summary_findings.csv")

forecast["ds"] = pd.to_datetime(forecast["ds"])
forecast["year"] = forecast["ds"].dt.year

# -----------------------------
# Fixed age groups
# -----------------------------
broad_age_groups = ["<5 years", "5-14 years", "15-49 years", "50-69 years", "70+ years"]

age_group_map = {
    "Under 5": ["<5 years"],
    "5-14": ["5-14 years"],
    "15-24": ["15-19 years", "20-24 years"],
    "25-34": ["25-29 years", "30-34 years"],
    "35-44": ["35-39 years", "40-44 years"],
    "45-54": ["45-49 years", "50-54 years"],
    "55-64": ["55-59 years", "60-64 years"],
    "65+": ["65-69 years", "70-74 years", "75-79 years", "80+ years"]
}

# -----------------------------
# Sidebar filters
# -----------------------------
st.sidebar.header("Filters")

selected_measure = st.sidebar.selectbox(
    "Measure",
    ["Deaths", "DALYs"]
)

selected_metric = st.sidebar.selectbox(
    "Metric",
    ["Number", "Rate"]
)

selected_sex = st.sidebar.multiselect(
    "Sex",
    sorted(df["sex"].dropna().unique()),
    default=sorted(df["sex"].dropna().unique())
)

year_range = st.sidebar.slider(
    "Year range",
    int(df["year"].min()),
    int(df["year"].max()),
    (int(df["year"].min()), int(df["year"].max()))
)

# Shared filtered data
filtered_df = df[
    (df["measure"] == selected_measure) &
    (df["metric"] == selected_metric) &
    (df["sex"].isin(selected_sex)) &
    (df["year"] >= year_range[0]) &
    (df["year"] <= year_range[1])
]

filtered_broad = filtered_df[filtered_df["age_group"].isin(broad_age_groups)]

# -----------------------------
# KPI cards
# -----------------------------
st.subheader("Key Indicators")

total_value = filtered_broad["val"].sum()
latest_year = int(filtered_broad["year"].max()) if len(filtered_broad) > 0 else None

yearly_total = filtered_broad.groupby("year", as_index=False)["val"].sum()

if len(yearly_total) > 0:
    highest_year = int(yearly_total.loc[yearly_total["val"].idxmax(), "year"])
    highest_value = yearly_total["val"].max()
else:
    highest_year = None
    highest_value = 0

col1, col2, col3 = st.columns(3)
col1.metric("Total estimated burden", f"{total_value:,.0f}")
col2.metric("Latest year in filter", latest_year)
col3.metric("Highest burden year", f"{highest_year} ({highest_value:,.0f})")

st.divider()

# =====================================================
# Row 1: Trend and sex comparison
# =====================================================
row1_col1, row1_col2 = st.columns(2)

with row1_col1:
    trend_data = filtered_broad.groupby("year", as_index=False)["val"].sum()

    fig_trend = px.line(
        trend_data,
        x="year",
        y="val",
        markers=True,
        title=f"{selected_measure} Trend Over Time"
    )

    fig_trend.update_layout(
        xaxis_title="Year",
        yaxis_title=selected_measure,
        height=360,
        margin=dict(l=20, r=20, t=60, b=40)
    )

    st.plotly_chart(fig_trend, use_container_width=True)

with row1_col2:
    sex_data = df[
        (df["measure"] == selected_measure) &
        (df["metric"] == selected_metric) &
        (df["age_group"].isin(broad_age_groups)) &
        (df["year"] >= year_range[0]) &
        (df["year"] <= year_range[1])
    ].groupby(["year", "sex"], as_index=False)["val"].sum()

    fig_sex = px.line(
        sex_data,
        x="year",
        y="val",
        color="sex",
        markers=True,
        title=f"{selected_measure} by Sex"
    )

    fig_sex.update_layout(
        xaxis_title="Year",
        yaxis_title=selected_measure,
        height=360,
        margin=dict(l=20, r=20, t=60, b=40)
    )

    st.plotly_chart(fig_sex, use_container_width=True)

# =====================================================
# Row 2: Age charts
# =====================================================
row2_col1, row2_col2 = st.columns(2)

with row2_col1:
    age_2023 = df[
        (df["measure"] == "Deaths") &
        (df["metric"] == "Number") &
        (df["year"] == 2023) &
        (df["age_group"].isin(broad_age_groups))
    ].groupby("age_group", as_index=False)["val"].sum()

    age_2023["age_group"] = pd.Categorical(
        age_2023["age_group"],
        categories=broad_age_groups,
        ordered=True
    )

    age_2023 = age_2023.sort_values("val", ascending=True)

    fig_age_2023 = px.bar(
        age_2023,
        x="val",
        y="age_group",
        orientation="h",
        text=age_2023["val"].round(0),
        title="Deaths by Age Group in 2023"
    )

    fig_age_2023.update_traces(
        texttemplate="%{text:,.0f}",
        textposition="outside"
    )

    fig_age_2023.update_layout(
        xaxis_title="Number of deaths",
        yaxis_title="Age group",
        height=360,
        margin=dict(l=20, r=70, t=60, b=40)
    )

    st.plotly_chart(fig_age_2023, use_container_width=True)

with row2_col2:
    cumulative_age_deaths = []

    for new_group, original_groups in age_group_map.items():
        total_deaths = df[
            (df["measure"] == "Deaths") &
            (df["metric"] == "Number") &
            (df["age_group"].isin(original_groups))
        ]["val"].sum()

        cumulative_age_deaths.append({
            "age_group": new_group,
            "total_deaths": total_deaths
        })

    cumulative_age_deaths = pd.DataFrame(cumulative_age_deaths)

    fig_cum_age = px.bar(
        cumulative_age_deaths,
        x="age_group",
        y="total_deaths",
        text=cumulative_age_deaths["total_deaths"].round(0),
        title="Cumulative Deaths by Detailed Age Group, 2006–2023"
    )

    fig_cum_age.update_traces(
        texttemplate="%{text:,.0f}",
        textposition="outside"
    )

    fig_cum_age.update_layout(
        xaxis_title="Age group",
        yaxis_title="Total estimated deaths",
        height=360,
        margin=dict(l=20, r=20, t=60, b=40)
    )

    st.plotly_chart(fig_cum_age, use_container_width=True)

# =====================================================
# Row 3: High/low years and uncertainty
# =====================================================
row3_col1, row3_col2 = st.columns(2)

with row3_col1:
    deaths_trend = df[
        (df["measure"] == "Deaths") &
        (df["metric"] == "Number") &
        (df["age_group"].isin(broad_age_groups))
    ].groupby("year", as_index=False)["val"].sum()

    top_5 = deaths_trend.sort_values("val", ascending=False).head(5)
    bottom_5 = deaths_trend.sort_values("val", ascending=True).head(5)

    top_5["group"] = "Highest"
    bottom_5["group"] = "Lowest"

    high_low_years = pd.concat([top_5, bottom_5], ignore_index=True)

    high_low_years["group_order"] = high_low_years["group"].map({
        "Highest": 0,
        "Lowest": 1
    })

    high_low_years = high_low_years.sort_values(
        ["group_order", "val"],
        ascending=[True, False]
    ).reset_index(drop=True)

    high_low_years["y_pos"] = list(range(len(high_low_years)))[::-1]

    colors = {
        "Highest": "darkred",
        "Lowest": "lightgray"
    }

    fig_lollipop = go.Figure()

    for _, row in high_low_years.iterrows():
        fig_lollipop.add_trace(go.Scatter(
            x=[0, row["val"]],
            y=[row["y_pos"], row["y_pos"]],
            mode="lines",
            line=dict(color=colors[row["group"]], width=5),
            showlegend=False,
            hoverinfo="skip"
        ))

        fig_lollipop.add_trace(go.Scatter(
            x=[row["val"]],
            y=[row["y_pos"]],
            mode="markers+text",
            marker=dict(size=12, color=colors[row["group"]]),
            text=[f"{row['val']:,.0f}"],
            textposition="middle right",
            showlegend=False,
            hovertemplate=(
                "Year: " + str(int(row["year"])) +
                "<br>Deaths: " + f"{row['val']:,.0f}" +
                "<extra></extra>"
            )
        ))

    fig_lollipop.update_layout(
        title="Highest and Lowest Death Years",
        xaxis_title="Number of deaths",
        yaxis_title="Year",
        yaxis=dict(
            tickmode="array",
            tickvals=high_low_years["y_pos"],
            ticktext=high_low_years["year"].astype(int).astype(str)
        ),
        xaxis=dict(
            range=[0, high_low_years["val"].max() * 1.2]
        ),
        height=410,
        margin=dict(l=20, r=80, t=60, b=40)
    )

    st.plotly_chart(fig_lollipop, use_container_width=True)

with row3_col2:
    death_uncertainty = df[
        (df["measure"] == "Deaths") &
        (df["metric"] == "Number") &
        (df["age_group"].isin(broad_age_groups))
    ].groupby("year", as_index=False)[["val", "lower", "upper"]].sum()

    fig_uncertainty = go.Figure()

    fig_uncertainty.add_trace(go.Scatter(
        x=death_uncertainty["year"],
        y=death_uncertainty["upper"],
        mode="lines",
        line=dict(width=0),
        showlegend=False
    ))

    fig_uncertainty.add_trace(go.Scatter(
        x=death_uncertainty["year"],
        y=death_uncertainty["lower"],
        mode="lines",
        fill="tonexty",
        line=dict(width=0),
        name="Uncertainty interval"
    ))

    fig_uncertainty.add_trace(go.Scatter(
        x=death_uncertainty["year"],
        y=death_uncertainty["val"],
        mode="lines+markers",
        name="Estimated deaths"
    ))

    fig_uncertainty.update_layout(
        title="Deaths with Uncertainty Interval",
        xaxis_title="Year",
        yaxis_title="Number of deaths",
        height=410,
        margin=dict(l=20, r=20, t=60, b=40)
    )

    st.plotly_chart(fig_uncertainty, use_container_width=True)

# =====================================================
# Row 4: Forecast and summary
# =====================================================
row4_col1, row4_col2 = st.columns([2, 1])

with row4_col1:
    historical = df[
        (df["measure"] == "Deaths") &
        (df["metric"] == "Number") &
        (df["age_group"].isin(broad_age_groups))
    ].groupby("year", as_index=False)["val"].sum()

    future_forecast = forecast[forecast["year"] >= 2024].copy()

    fig_forecast = go.Figure()

    fig_forecast.add_trace(go.Scatter(
        x=historical["year"],
        y=historical["val"],
        mode="lines",
        name="Historical deaths",
        line=dict(color="black", width=3)
    ))

    fig_forecast.add_trace(go.Scatter(
        x=future_forecast["year"],
        y=future_forecast["yhat"],
        mode="lines",
        name="Forecasted deaths",
        line=dict(color="blue", width=3)
    ))

    fig_forecast.add_trace(go.Scatter(
        x=list(future_forecast["year"]) + list(future_forecast["year"])[::-1],
        y=list(future_forecast["yhat_upper"]) + list(future_forecast["yhat_lower"])[::-1],
        fill="toself",
        fillcolor="rgba(255, 0, 0, 0.20)",
        line=dict(color="rgba(255,255,255,0)"),
        hoverinfo="skip",
        name="Forecast uncertainty"
    ))

    fig_forecast.add_vline(
        x=2023.5,
        line_dash="dash",
        line_color="red",
        line_width=2
    )

    fig_forecast.add_annotation(
        x=2023.8,
        y=max(historical["val"].max(), future_forecast["yhat_upper"].max()) * 0.98,
        text="Forecast starts",
        showarrow=False,
        font=dict(color="red", size=12),
        xanchor="left"
    )

    fig_forecast.update_layout(
        title="Historical and Forecasted Deaths, 2006–2027",
        xaxis_title="Year",
        yaxis_title="Number of deaths",
        height=410,
        margin=dict(l=20, r=20, t=60, b=40)
    )

    st.plotly_chart(fig_forecast, use_container_width=True)

with row4_col2:
    st.subheader("Summary Findings")
    st.dataframe(
        summary,
        use_container_width=True,
        hide_index=True,
        height=350
    )

# -----------------------------
# Interpretation note
# -----------------------------
st.info(
    "All graphs are coordinated through the sidebar filters. The dashboard shows that conflict-related deaths and DALYs increased over time, "
    "with the highest burden in 2023. Males and younger age groups carried the largest direct mortality burden. Forecast results should be interpreted as trend-based projections, not exact predictions."
)
