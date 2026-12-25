import json
from pathlib import Path

import streamlit as st

from pulse_data import (
    METRICS,
    available_periods,
    dashboard_data,
    geometric_history,
    transaction_category_state_flows,
)


st.set_page_config(
    page_title="PhonePe Pulse | Flow Analytics",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #08050f; }
    .block-container { max-width: 1680px; padding: 1.2rem 1.4rem 1.5rem; }
    [data-testid="stSidebar"] { background: #100a20; }
    [data-testid="stSelectbox"] label { color: #b9accd; }
    [data-testid="stSelectbox"] [data-baseweb="select"] > div:first-child {
        background: #1b1131 !important;
        border-color: #392758 !important;
        color: #f1eaff !important;
    }
    [data-testid="stSelectbox"] [data-baseweb="select"] input {
        color: #f1eaff !important;
        -webkit-text-fill-color: #f1eaff !important;
    }
    [data-testid="stSelectbox"] [data-baseweb="select"] svg { fill: #b9accd !important; }
    [data-testid="stSelectbox"] [role="group"] {
        background: #1b1131 !important;
        border: 1px solid #392758 !important;
        border-radius: 10px !important;
    }
    [data-testid="stSelectbox"] [role="combobox"] {
        color: #f1eaff !important;
        background: transparent !important;
        -webkit-text-fill-color: #f1eaff !important;
    }
    [data-testid="stSelectbox"] [role="group"] button {
        color: #b9accd !important;
        background: transparent !important;
        border: 0 !important;
    }
    [role="listbox"] {
        color: #f1eaff;
        background: #1b1131;
        border: 1px solid #392758;
    }
    [role="option"] { color: #f1eaff; }
    [role="option"][aria-selected="true"] { background: #392758; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Payment flows · time-scale analytics")
st.markdown(
    "Follow real category-to-state transaction flows, compare quarterly volume "
    "with payment value, and explore state contribution with a radial-gradient chart."
)

periods = available_periods()
if not periods:
    st.error("No quarterly Pulse data is available for the analytics screen.")
    st.stop()

try:
    history = geometric_history()
except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
    st.error(f"Could not load the quarterly Pulse history: {error}")
    st.stop()

latest_year, latest_quarter = periods[-1]
years = sorted({year for year, _ in periods})
state_names = sorted(
    state["name"] for state in history[-1]["transactions"]["states"]
)

controls = st.columns((1.1, 0.8, 0.8, 1.3))
with controls[0]:
    metric_key = st.selectbox(
        "Radial chart metric",
        options=list(METRICS),
        format_func=lambda key: METRICS[key]["label"],
    )
with controls[1]:
    year = st.selectbox(
        "Year",
        options=years,
        index=years.index(latest_year),
        format_func=str,
    )
with controls[2]:
    quarters = [quarter for period_year, quarter in periods if period_year == year]
    quarter = st.selectbox(
        "Quarter",
        options=quarters,
        index=quarters.index(latest_quarter)
        if year == latest_year
        else len(quarters) - 1,
        format_func=lambda value: f"Q{value}",
    )
with controls[3]:
    region = st.selectbox("Flow and time-series region", ["All India", *state_names])

try:
    radial_data = dashboard_data(metric_key, year, quarter)
    flows = transaction_category_state_flows(year, quarter)
except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
    st.error(f"Could not read the selected Pulse data: {error}")
    st.stop()

if region != "All India":
    flows = [flow for flow in flows if flow["target"] == region]

timeline = []
for period in history:
    transaction_data = period["transactions"]
    if region == "All India":
        transaction_state = None
        transaction_count = transaction_data["total"]
        payment_value = transaction_data["total_amount"]
    else:
        transaction_state = next(
            (
                state
                for state in transaction_data["state_transactions"]
                if state["name"] == region
            ),
            None,
        )
        transaction_count = transaction_state["count"] if transaction_state else 0
        payment_value = transaction_state["amount"] if transaction_state else 0
    timeline.append(
        {
            "year": period["year"],
            "quarter": period["quarter"],
            "transactions": transaction_count,
            "payment_value": payment_value,
        }
    )

chart_data = {
    "region": region,
    "year": year,
    "quarter": quarter,
    "radial_metric": radial_data["metric"],
    "radial_states": radial_data["map_states"],
    "sankey_flows": flows,
    "timeline": timeline,
}

script_path = Path(__file__).with_name("advanced_charts.js")
try:
    chart_script = script_path.read_text(encoding="utf-8")
except OSError as error:
    st.error(f"Could not load the advanced chart renderer: {error}")
    st.stop()

payload = json.dumps(chart_data, ensure_ascii=True, separators=(",", ":"))
payload = payload.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
chart_script = chart_script.replace("__ANALYTICS_DATA__", payload)

st.iframe(
    f"""
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js"></script>
    <style>
      * {{ box-sizing: border-box; }}
      html, body {{ margin: 0; min-height: 100%; background: #08050f; }}
      body {{ color: #f3edff; font-family: Inter, ui-sans-serif, system-ui, sans-serif; }}
      .advanced {{ display: grid; gap: 14px; padding: 4px; }}
      .chart-grid {{
        display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr);
        gap: 14px;
      }}
      .chart-card {{
        min-width: 0; padding: 18px 18px 10px; overflow: hidden;
        border: 1px solid #25183c; border-radius: 16px;
        background: radial-gradient(ellipse at 50% 0%, #17102a 0%, #0c0815 75%);
      }}
      .sankey-card {{ grid-column: 1 / -1; }}
      .chart-title {{ color: #f4eaff; font-size: 15px; font-weight: 800; }}
      .chart-subtitle {{ margin-top: 5px; color: #9c8db6; font-size: 11px; }}
      .chart {{ width: 100%; height: 390px; }}
      #sankey {{ height: 470px; }}
      .source {{ padding: 2px 3px 8px; color: #7f7290; font-size: 10px; }}
      .notice {{
        display: grid; min-height: 180px; place-items: center; padding: 18px;
        color: #c9bddc; font-size: 12px; text-align: center;
      }}
      @media (max-width: 850px) {{
        .chart-grid {{ grid-template-columns: 1fr; }}
        .sankey-card {{ grid-column: auto; }}
        .chart {{ height: 340px; }}
        #sankey {{ height: 440px; }}
      }}
      @media (max-width: 540px) {{
        .chart-card {{ padding: 14px 10px 8px; }}
        .chart {{ height: 310px; }}
        #sankey {{ height: 420px; }}
      }}
    </style>
    <main class="advanced">
      <section class="chart-grid">
        <article class="chart-card sankey-card">
          <div class="chart-title">Transaction category → state flows</div>
          <div class="chart-subtitle" id="sankey-subtitle"></div>
          <div class="chart" id="sankey"></div>
        </article>
        <article class="chart-card">
          <div class="chart-title">Quarterly transaction volume &amp; payment value</div>
          <div class="chart-subtitle" id="combo-subtitle"></div>
          <div class="chart" id="combo"></div>
        </article>
        <article class="chart-card">
          <div class="chart-title" id="radial-title">Radial-gradient state contribution</div>
          <div class="chart-subtitle" id="radial-subtitle"></div>
          <div class="chart" id="radial"></div>
        </article>
      </section>
      <div class="source" id="source-note"></div>
    </main>
    <script>{chart_script}</script>
    """,
    height="content",
    alt="Interactive PhonePe Pulse Sankey, time-scale combo, and radial-gradient charts",
)
