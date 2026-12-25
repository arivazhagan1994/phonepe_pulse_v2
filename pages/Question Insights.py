import html
import json
from pathlib import Path

import streamlit as st

from pulse_data import (
    available_periods,
    dashboard_data,
    geometric_history,
)


st.set_page_config(
    page_title="PhonePe Pulse | Question Insights",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #08050f; color: #f3edff; }
    [data-testid="stAppViewContainer"] { color: #f3edff; }
    .block-container { max-width: 1540px; padding: 1.4rem 1.5rem 1.7rem; }
    [data-testid="stSidebar"] { background: #100a20; }
    [data-testid="stMain"] h1, [data-testid="stMain"] p { color: #f3edff; }
    [data-testid="stSelectbox"] label { color: #b9accd; }
    [data-testid="stSelectbox"] .react-aria-ComboBox > div {
        background: #1b1131 !important;
        border-color: #392758 !important;
        color: #f1eaff !important;
        border-radius: 10px !important;
    }
    [data-testid="stSelectbox"] [role="combobox"] {
        color: #f1eaff !important;
        background: #1b1131 !important;
        -webkit-text-fill-color: #f1eaff !important;
    }
    [role="listbox"] {
        color: #f1eaff;
        background: #1b1131;
        border: 1px solid #392758;
    }
    [role="option"] { color: #f1eaff; }
    [role="option"][aria-selected="true"] { background: #392758; }
    [data-testid="stSelectbox"] [data-baseweb="select"] input {
        color: #f1eaff !important;
        -webkit-text-fill-color: #f1eaff !important;
    }
    [data-testid="stSelectbox"] [data-baseweb="select"] svg { fill: #b9accd !important; }
    .answer-card {
        margin: .5rem 0 1rem; padding: 22px 24px;
        border: 1px solid #392758; border-radius: 16px;
        background: radial-gradient(ellipse at 5% 0%, #21143b, #100a1c 75%);
    }
    .answer-label {
        color: #aa91ca; font-size: 11px; font-weight: 800;
        letter-spacing: .14em; text-transform: uppercase;
    }
    .answer-value {
        margin-top: 9px; color: #f5edff; font-size: clamp(24px, 4vw, 36px);
        font-weight: 800; letter-spacing: -.04em;
    }
    .answer-detail { margin-top: 8px; color: #b9accd; font-size: 14px; }
    .chart-shell {
        padding: 18px 18px 10px; border: 1px solid #25183c; border-radius: 16px;
        background: radial-gradient(ellipse at 50% 0%, #17102a, #0c0815 75%);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("PhonePe Pulse · Question Insights")
st.markdown(
    "Choose a question to get a direct answer and explore the data behind it."
)

periods = available_periods()
if not periods:
    st.error("No quarterly Pulse data is available under pulse\\data.")
    st.stop()

try:
    history = geometric_history()
except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
    st.error(f"Could not load the quarterly Pulse history: {error}")
    st.stop()

questions = [
    ("volume_leader", "Which state had the most transactions?"),
    ("value_leader", "Which state had the highest payment value?"),
    ("category_leader", "Which payment category was used most?"),
    ("user_leader", "Which state had the most registered users?"),
    ("merchant_leader", "Which state had the most registered merchants?"),
    ("annual_volume", "How has transaction volume changed by year?"),
    ("annual_value", "How has payment value changed by year?"),
    ("average_ticket", "Which state had the highest average transaction value?"),
    ("top_five_share", "What share of transactions came from the top five states?"),
    ("busiest_quarter", "Which quarter had the most transactions?"),
]

latest_year, latest_quarter = periods[-1]
years = sorted({year for year, _ in periods})
filters = st.columns((2.3, 0.8, 0.8))
with filters[0]:
    question_id = st.selectbox(
        "Choose a question",
        options=[item[0] for item in questions],
        format_func=lambda key: dict(questions)[key],
    )
with filters[1]:
    year = st.selectbox(
        "Year",
        options=years,
        index=years.index(latest_year),
        format_func=str,
    )
with filters[2]:
    quarters = [period_quarter for period_year, period_quarter in periods if period_year == year]
    quarter = st.selectbox(
        "Quarter",
        options=quarters,
        index=quarters.index(latest_quarter)
        if year == latest_year
        else len(quarters) - 1,
        format_func=lambda value: f"Q{value}",
    )

selected_period = next(
    item for item in history if item["year"] == year and item["quarter"] == quarter
)
try:
    volume = dashboard_data("transaction_volume", year, quarter)
    payment_value = dashboard_data("transaction_value", year, quarter)
    users = dashboard_data("registered_users", year, quarter)
    merchants = dashboard_data("registered_merchants", year, quarter)
except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
    st.error(f"Could not prepare the selected Pulse insights: {error}")
    st.stop()

transaction = selected_period["transactions"]
volume_states = volume["states"]
value_states = payment_value["states"]
user_states = users["states"]
merchant_states = merchants["states"]

annual = {}
for item in history:
    year_label = str(item["year"])
    row = annual.setdefault(year_label, {"volume": 0, "value": 0})
    row["volume"] += item["transactions"]["total"]
    row["value"] += item["transactions"]["total_amount"]

best_quarter = max(
    history,
    key=lambda item: item["transactions"]["total"],
)
state_ticket_values = [
    {
        "name": item["name"],
        "value": item["amount"] / item["count"],
    }
    for item in transaction["state_transactions"]
    if item["count"] > 0
]
state_ticket_values.sort(key=lambda item: item["value"], reverse=True)
top_five = volume_states[:5]
top_five_total = sum(item["value"] for item in top_five)
top_five_share = (
    top_five_total / transaction["total"] * 100
    if transaction["total"]
    else 0
)


def ranked_insight(states, title, unit, answer_prefix):
    ranked = states[:10]
    if not ranked:
        return {
            "answer": "No state data available",
            "detail": f"No state-level {unit} records were found for {year} Q{quarter}.",
            "chart_title": title,
            "chart_subtitle": f"Selected quarter · {year} Q{quarter}",
            "kind": "bar",
            "unit": unit,
            "labels": [],
            "values": [],
        }
    leader = ranked[0]
    return {
        "answer": f"{leader['name']} · {answer_prefix}",
        "detail": f"Leading state in {year} Q{quarter}; compare the top ten states below.",
        "chart_title": title,
        "chart_subtitle": f"Selected quarter · {year} Q{quarter} · top 10 states",
        "kind": "bar",
        "unit": unit,
        "labels": [item["name"] for item in ranked],
        "values": [item["value"] for item in ranked],
    }


insights = {
    "volume_leader": ranked_insight(
        volume_states,
        "Transactions by state",
        "count",
        f"{volume_states[0]['value']:,} transactions" if volume_states else "",
    ),
    "value_leader": ranked_insight(
        value_states,
        "Payment value by state",
        "rupees",
        (
            f"₹{value_states[0]['value'] / 10000000:,.2f} Cr"
            if value_states
            else ""
        ),
    ),
    "user_leader": ranked_insight(
        user_states,
        "Registered users by state",
        "count",
        f"{user_states[0]['value']:,} users" if user_states else "",
    ),
    "merchant_leader": ranked_insight(
        merchant_states,
        "Registered merchants by state",
        "count",
        f"{merchant_states[0]['value']:,} merchants" if merchant_states else "",
    ),
}

categories = transaction["categories"]
top_category = max(categories, key=lambda item: item["value"]) if categories else None
insights["category_leader"] = {
    "answer": (
        f"{top_category['name']} · {top_category['value']:,} transactions"
        if top_category
        else "No category data available"
    ),
    "detail": f"Payment-category mix for {year} Q{quarter}, measured by transaction count.",
    "chart_title": "Transaction mix by category",
    "chart_subtitle": f"Selected quarter · {year} Q{quarter}",
    "kind": "donut",
    "unit": "count",
    "labels": [item["name"] for item in categories],
    "values": [item["value"] for item in categories],
}

year_labels = list(annual)
insights["annual_volume"] = {
    "answer": f"{len(year_labels)} years of transaction history",
    "detail": "Each year sums the available quarters; the newest year may be partial.",
    "chart_title": "Annual transaction volume",
    "chart_subtitle": "Sum of available quarters in each year",
    "kind": "line",
    "unit": "count",
    "labels": year_labels,
    "values": [annual[label]["volume"] for label in year_labels],
}
insights["annual_value"] = {
    "answer": f"{len(year_labels)} years of payment-value history",
    "detail": "Each year sums the available quarters; the newest year may be partial.",
    "chart_title": "Annual payment value",
    "chart_subtitle": "Sum of available quarters in each year",
    "kind": "line",
    "unit": "rupees",
    "labels": year_labels,
    "values": [annual[label]["value"] for label in year_labels],
}

best_ticket = state_ticket_values[0] if state_ticket_values else None
insights["average_ticket"] = {
    "answer": (
        f"{best_ticket['name']} · ₹{best_ticket['value']:,.2f} per transaction"
        if best_ticket
        else "No state transaction data available"
    ),
    "detail": f"Payment value divided by transaction count for {year} Q{quarter}.",
    "chart_title": "Average payment value per transaction",
    "chart_subtitle": f"Selected quarter · {year} Q{quarter} · top 10 states",
    "kind": "bar",
    "unit": "average_rupees",
    "labels": [item["name"] for item in state_ticket_values[:10]],
    "values": [item["value"] for item in state_ticket_values[:10]],
}

insights["top_five_share"] = {
    "answer": f"{top_five_share:.1f}% of transactions",
    "detail": (
        f"The five leading states contributed {top_five_total:,} of "
        f"{transaction['total']:,} transactions in {year} Q{quarter}."
    ),
    "chart_title": "Transaction share · top five states",
    "chart_subtitle": f"Selected quarter · {year} Q{quarter}",
    "kind": "donut",
    "unit": "count",
    "labels": [item["name"] for item in top_five] + ["Other states"],
    "values": [item["value"] for item in top_five]
    + [max(transaction["total"] - top_five_total, 0)],
}

history_labels = [
    f"{item['year']} Q{item['quarter']}" for item in history
]
insights["busiest_quarter"] = {
    "answer": (
        f"{best_quarter['year']} Q{best_quarter['quarter']} · "
        f"{best_quarter['transactions']['total']:,} transactions"
    ),
    "detail": f"Highest total among all {len(history)} quarters in the local Pulse history.",
    "chart_title": "Quarterly transaction volume",
    "chart_subtitle": "All available quarters · peak period highlighted",
    "kind": "line",
    "unit": "count",
    "labels": history_labels,
    "values": [item["transactions"]["total"] for item in history],
    "highlight_index": history.index(best_quarter),
}

insight = insights[question_id]
st.markdown(
    f"""
    <section class="answer-card">
      <div class="answer-label">Answer · {html.escape(str(year))} Q{quarter}</div>
      <div class="answer-value">{html.escape(insight["answer"])}</div>
      <div class="answer-detail">{html.escape(insight["detail"])}</div>
    </section>
    """,
    unsafe_allow_html=True,
)

chart_path = Path(__file__).with_name("insight_charts.js")
try:
    chart_script = chart_path.read_text(encoding="utf-8")
except OSError as error:
    st.error(f"Could not load the insight chart renderer: {error}")
    st.stop()

payload = json.dumps(insight, ensure_ascii=True, separators=(",", ":"))
payload = payload.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
chart_script = chart_script.replace("__INSIGHT_DATA__", payload)
st.iframe(
    f"""
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js"></script>
    <style>
      * {{ box-sizing: border-box; }}
      html, body {{ margin: 0; min-height: 100%; background: #08050f; }}
      body {{ color: #f3edff; font-family: Inter, ui-sans-serif, system-ui, sans-serif; }}
      .chart-shell {{ padding: 18px; border: 1px solid #25183c; border-radius: 16px;
        background: radial-gradient(ellipse at 50% 0%, #17102a, #0c0815 75%); }}
      .chart-title {{ color: #f4eaff; font-size: 15px; font-weight: 800; }}
      .chart-subtitle {{ margin-top: 5px; color: #9c8db6; font-size: 11px; }}
      #chart {{ width: 100%; height: 440px; }}
      @media (max-width: 650px) {{ #chart {{ height: 360px; }} }}
    </style>
    <section class="chart-shell">
      <div class="chart-title" id="chart-title"></div>
      <div class="chart-subtitle" id="chart-subtitle"></div>
      <div id="chart"></div>
    </section>
    <script>{chart_script}</script>
    """,
    height="content",
    alt="Interactive PhonePe Pulse question insight chart",
)

st.caption(
    "Source: local PhonePe Pulse data · Period-specific answers follow the selected year and quarter."
)
