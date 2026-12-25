import json
from pathlib import Path

import streamlit as st

from pulse_data import (
    METRICS,
    available_periods,
    clear_data_cache,
    dashboard_data,
)


st.set_page_config(
    page_title="PhonePe Pulse | India payments",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root { color-scheme: dark; }
    .stApp { background: #080b12; }
    [data-testid="stSidebar"] { background: #0e1320; }
    [data-testid="stSidebar"] label, [data-testid="stSidebar"] p {
        color: #c5ccda;
    }
    [data-testid="stSidebar"] h2 { color: #f5f7fb; }
    [data-testid="stSidebar"] [data-baseweb="select"] > div:first-child {
        background: #151d2b !important;
        border-color: #2b3850 !important;
        color: #eef2fa !important;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] input {
        color: #eef2fa !important;
        -webkit-text-fill-color: #eef2fa;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] svg { fill: #9aa8bd !important; }
    [data-testid="stSidebar"] button {
        border-color: #2b3850;
        color: #eef2fa;
        background: #151d2b;
    }
    [data-testid="stSidebar"] button:hover {
        border-color: #a84dff;
        color: #d3a7ff;
    }
    .block-container { max-width: 1540px; padding-top: 2rem; }
    h1 { letter-spacing: -0.04em; }
    </style>
    """,
    unsafe_allow_html=True,
)


periods = available_periods()
if not periods:
    st.error("No quarterly transaction data found under pulse\\data.")
    st.stop()

latest_year, latest_quarter = periods[-1]
years = sorted({year for year, _ in periods})

with st.sidebar:
    st.markdown("## ⚡ PhonePe Pulse")
    st.caption("India digital payments · Local dataset")
    st.page_link(
        "pages/Advanced Analytics.py",
        label="Open flow & time-series analytics",
        icon=":material/insights:",
    )
    st.page_link(
        "pages/Question Insights.py",
        label="Explore question insights",
        icon=":material/quiz:",
    )
    st.page_link(
        "pages/Geometric India.py",
        label="Open geometric India view",
        icon=":material/explore:",
    )
    st.markdown("---")
    metric_key = st.selectbox(
        "Explore metric",
        options=list(METRICS),
        format_func=lambda key: METRICS[key]["label"],
    )
    year = st.selectbox(
        "Year",
        options=years,
        index=years.index(latest_year),
        format_func=str,
    )
    quarters = [quarter for period_year, quarter in periods if period_year == year]
    quarter = st.selectbox(
        "Quarter",
        options=quarters,
        index=quarters.index(latest_quarter) if year == latest_year else len(quarters) - 1,
        format_func=lambda value: f"Q{value}",
    )
    st.markdown("---")
    st.caption(f"Data available: {periods[0][0]} Q{periods[0][1]} – {latest_year} Q{latest_quarter}")
    if st.button("Reload local data", use_container_width=True):
        clear_data_cache()
        st.rerun()

st.title("PhonePe Pulse")
st.markdown(
    "### India’s digital payments, at a glance\n"
    "Explore quarterly performance, category mix and state-level activity."
)

try:
    data = dashboard_data(metric_key, year, quarter)
except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
    st.error(f"Could not read the selected Pulse data: {error}")
    st.stop()

charts_path = Path(__file__).with_name("charts.js")
try:
    chart_script = charts_path.read_text(encoding="utf-8")
except OSError as error:
    st.error(f"Could not load the chart renderer: {error}")
    st.stop()

payload = json.dumps(data, ensure_ascii=True, separators=(",", ":"))
payload = payload.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
chart_script = chart_script.replace("__PULSE_DATA__", payload)

st.iframe(
    f"""
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js"></script>
    <style>
          .phonepe-viz, .phonepe-viz * {{ box-sizing: border-box; }}
          .phonepe-viz {{
            color: #eef2fa;
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
            display: grid;
            gap: 16px;
          }}
          .phonepe-viz .summary {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 14px;
          }}
          .phonepe-viz .card {{
            min-width: 0;
            padding: 20px;
            border: 1px solid #222b3c;
            border-radius: 16px;
            background: linear-gradient(145deg, #121a29, #0d1320);
            box-shadow: 0 12px 30px #0000001c;
          }}
          .phonepe-viz .metric-label {{
            color: #8f9bb0;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: .12em;
            text-transform: uppercase;
          }}
          .phonepe-viz .metric-value {{
            margin-top: 12px;
            color: #f5f7fb;
            font-size: clamp(22px, 3vw, 32px);
            font-weight: 750;
            letter-spacing: -.04em;
            overflow-wrap: anywhere;
          }}
          .phonepe-viz .metric-detail {{ margin-top: 7px; color: #8f9bb0; font-size: 12px; }}
          .phonepe-viz .charts {{
            display: grid;
            grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr);
            gap: 16px;
          }}
          .phonepe-viz .chart-card {{ padding: 20px 20px 12px; }}
          .phonepe-viz .chart-heading {{ font-size: 15px; font-weight: 700; }}
          .phonepe-viz .chart-subtitle {{ margin-top: 5px; color: #8f9bb0; font-size: 12px; }}
          .phonepe-viz .chart {{ width: 100%; height: 330px; }}
          .phonepe-viz .footer {{ padding: 2px 3px 8px; color: #778398; font-size: 11px; }}
          .phonepe-viz .notice {{
            padding: 18px;
            border: 1px solid #493d28;
            border-radius: 12px;
            color: #e8c98d;
            background: #201b12;
          }}
          @media (max-width: 760px) {{
            .phonepe-viz .summary {{ grid-template-columns: 1fr; }}
            .phonepe-viz .charts {{ grid-template-columns: 1fr; }}
            .phonepe-viz .chart {{ height: 290px; }}
          }}
    </style>
        <main class="phonepe-viz">
          <section class="summary" id="summary"></section>
          <section class="charts">
            <article class="card chart-card">
              <div class="chart-heading" id="trend-title">Payment activity over time</div>
              <div class="chart-subtitle" id="trend-subtitle">Annual trend across the available Pulse data</div>
              <div id="trend" class="chart"></div>
            </article>
            <article class="card chart-card">
              <div class="chart-heading" id="mix-title">Where activity comes from</div>
              <div class="chart-subtitle" id="mix-subtitle">Selected quarter · interactive breakdown</div>
              <div id="mix" class="chart"></div>
            </article>
            <article class="card chart-card">
              <div class="chart-heading">India activity map</div>
              <div class="chart-subtitle" id="map-subtitle">State-level activity · hover or zoom to explore</div>
              <div id="india-map" class="chart"></div>
            </article>
            <article class="card chart-card">
              <div class="chart-heading">State leaderboard</div>
              <div class="chart-subtitle">Leading states for the selected quarter · hover for exact values</div>
              <div id="states" class="chart"></div>
            </article>
          </section>
          <div class="footer" id="data-note">Source: PhonePe Pulse local dataset</div>
        </main>
        <script>{chart_script}</script>
    """,
    height="content",
    alt="Interactive PhonePe Pulse dashboard charts",
)
