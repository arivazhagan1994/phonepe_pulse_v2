import json
from pathlib import Path

import streamlit as st

from pulse_data import geometric_history


st.set_page_config(
    page_title="PhonePe Pulse | Geometric India",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .stApp { background: #08050f; }
    .block-container { max-width: 1800px; padding: 1rem 1.4rem 1.5rem; }
    [data-testid="stSidebar"] { background: #100a20; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Explore India · Geometric view")
if st.button("← Back to Pulse dashboard"):
    st.switch_page("phonepe.py")

try:
    history = geometric_history()
except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
    st.error(f"Could not load the Pulse history for the map: {error}")
    st.stop()

if not history:
    st.error("No quarterly Pulse data is available for the geometric map.")
    st.stop()

centroid_path = Path(__file__).resolve().parents[1] / "district_centroids.json"
try:
    centroid_data = json.loads(centroid_path.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError) as error:
    st.error(f"Could not load district map coordinates: {error}")
    st.stop()

if not isinstance(centroid_data, dict) or not isinstance(
    centroid_data.get("features"), list
):
    st.error("The district map coordinate data has an invalid format.")
    st.stop()

map_script_path = Path(__file__).resolve().parents[1] / "geometric_map.js"
try:
    map_script = map_script_path.read_text(encoding="utf-8")
except OSError as error:
    st.error(f"Could not load the geometric map renderer: {error}")
    st.stop()

payload = json.dumps(history, ensure_ascii=True, separators=(",", ":"))
payload = payload.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
map_script = map_script.replace("__PULSE_HISTORY__", payload)
centroid_payload = json.dumps(
    centroid_data["features"], ensure_ascii=True, separators=(",", ":")
)
centroid_payload = centroid_payload.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
map_script = map_script.replace("__DISTRICT_CENTROIDS__", centroid_payload)

st.iframe(
    f"""
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/echarts-gl@2.0.9/dist/echarts-gl.min.js"></script>
    <style>
      * {{ box-sizing: border-box; }}
      html, body {{ margin: 0; min-height: 100%; background: #08050f; }}
      body {{ color: #f3edff; font-family: Inter, ui-sans-serif, system-ui, sans-serif; }}
      button, select {{ font: inherit; }}
      .screen {{ display: grid; gap: 12px; min-height: 760px; padding: 6px; }}
      .toolbar {{
        display: flex; flex-wrap: wrap; align-items: end; gap: 9px;
        padding: 8px 0 4px;
      }}
      .control {{ display: grid; gap: 5px; }}
      .control label {{ color: #9c8db6; font-size: 9px; font-weight: 700; letter-spacing: .12em; }}
      select, .control-button {{
        height: 36px; border: 1px solid #392758; border-radius: 11px;
        color: #f1eaff; background: #1b1131; padding: 0 12px;
      }}
      select {{ min-width: 126px; }}
      #region {{ min-width: 140px; }}
      #period {{ min-width: 112px; }}
      .control-button {{ cursor: pointer; font-weight: 700; }}
      .control-button:hover {{ border-color: #b46aff; color: #ffd28b; }}
      .control-button:disabled {{ cursor: not-allowed; opacity: .38; }}
      .period-buttons {{ display: flex; gap: 5px; }}
      .period-buttons button {{ width: 36px; padding: 0; font-size: 18px; }}
      #autoplay {{ min-width: 102px; }}
      .workspace {{
        display: grid; grid-template-columns: minmax(0, 1fr) 335px; gap: 14px;
        min-height: 690px;
      }}
      .map-card, .info-panel {{
        min-width: 0; border: 1px solid #25183c; border-radius: 16px;
        background: radial-gradient(ellipse at 50% 43%, #141025 0%, #0c0815 72%);
      }}
      .map-card {{ position: relative; min-height: 690px; overflow: hidden; }}
      #india-map {{ position: absolute; inset: 0; width: 100%; height: 100%; }}
      .map-status {{
        position: absolute; z-index: 2; top: 16px; right: 16px; max-width: 90%;
        padding: 8px 11px; border: 1px solid #392758; border-radius: 10px;
        color: #d3c9df; background: #1b1131eF; font-size: 10px;
      }}
      .map-controls {{
        position: absolute; z-index: 2; left: 18px; bottom: 86px;
        display: flex; overflow: hidden; border: 1px solid #392758;
        border-radius: 10px; background: #1b1131eF;
      }}
      .map-controls button {{
        width: 39px; height: 35px; border: 0; border-right: 1px solid #392758;
        color: #f1eaff; background: transparent; cursor: pointer; font-size: 18px;
      }}
      .map-controls button:last-child {{ width: auto; padding: 0 11px; border: 0; font-size: 11px; }}
      .map-legend {{
        position: absolute; left: 18px; bottom: 16px; width: 245px;
        padding: 11px 13px; border: 1px solid #392758; border-radius: 11px;
        background: #1b1131eF; pointer-events: none;
      }}
      .legend-title {{ margin-bottom: 7px; color: #9c8db6; font-size: 9px; font-weight: 700; letter-spacing: .12em; }}
      .legend-gradient {{ height: 7px; border-radius: 8px; background: linear-gradient(90deg, #337a9a, #54c9bb, #ffbf4a, #f25b38); }}
      .legend-labels {{ display: flex; justify-content: space-between; margin-top: 5px; color: #c9bddc; font-size: 9px; }}
      .info-panel {{
        display: flex; flex-direction: column; gap: 14px; padding: 18px;
        background: #1a1030;
      }}
      .location {{ color: #b9accd; font-size: 11px; }}
      .location strong {{ display: block; margin-top: 3px; color: #ff9a42; font-size: 16px; }}
      .section-title {{ color: #ff9a42; font-size: 17px; font-weight: 800; }}
      .eyebrow {{ color: #a99abb; font-size: 10px; }}
      .hero-number {{ margin-top: 4px; color: #ff9a42; font-size: 25px; font-weight: 850; letter-spacing: -.03em; }}
      .stat-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 13px; }}
      .stat-label {{ color: #a99abb; font-size: 9px; }}
      .stat-value {{ margin-top: 4px; color: #ff9a42; font-size: 14px; font-weight: 800; }}
      .divider {{ height: 1px; background: #47345f; }}
      .category-list, .rank-list {{ display: grid; gap: 10px; }}
      .category-row, .rank-row {{ display: flex; align-items: baseline; justify-content: space-between; gap: 10px; }}
      .category-name, .rank-name {{ overflow: hidden; color: #d3c9df; font-size: 10px; font-weight: 650; text-overflow: ellipsis; white-space: nowrap; }}
      .category-value, .rank-value {{ flex: none; color: #ff9a42; font-size: 10px; font-weight: 800; }}
      .category-heading {{ color: #ece5f4; font-size: 10px; font-weight: 800; letter-spacing: .06em; }}
      .tabs {{ display: flex; gap: 7px; }}
      .tab {{
        padding: 6px 12px; border: 1px solid #392758; border-radius: 20px;
        color: #b8acc8; background: transparent; cursor: pointer; font-size: 9px; font-weight: 700;
      }}
      .tab.active {{ border-color: #b46aff; color: #f4eaff; background: #291a45; }}
      .rank-row {{ min-height: 19px; }}
      .rank-index {{ display: inline-block; width: 18px; color: #a777ee; }}
      .empty {{ color: #b9accd; font-size: 11px; }}
      .source {{ color: #7f7290; font-size: 9px; }}
      @media (max-width: 900px) {{
        .screen {{ min-height: 0; }}
        .brand {{ flex-basis: 100%; }}
        .workspace {{ grid-template-columns: 1fr; }}
        .map-card {{ min-height: 590px; }}
        .info-panel {{ min-height: 650px; }}
      }}
      @media (max-width: 540px) {{
        .toolbar {{ align-items: stretch; }}
        .control {{ flex: 1 1 44%; }}
        .period-buttons {{ flex: 1 1 auto; }}
        .period-buttons button:last-child {{ flex: 1; }}
        .map-card {{ min-height: 500px; }}
      }}
    </style>
    <main class="screen">
      <header class="toolbar">
        <div class="control"><label for="region">REGION</label><select id="region"></select></div>
        <div class="control"><label for="metric">METRIC</label><select id="metric">
          <option value="transactions">Transactions</option>
          <option value="users">Registered users</option>
          <option value="merchants">Registered merchants</option>
        </select></div>
        <div class="control"><label for="period">QUARTER</label><select id="period"></select></div>
        <div class="period-buttons">
          <button class="control-button" id="previous" title="Previous quarter" aria-label="Previous quarter">‹</button>
          <button class="control-button" id="next" title="Next quarter" aria-label="Next quarter">›</button>
        </div>
        <button class="control-button" id="autoplay">▶ Autoplay</button>
      </header>
      <div class="workspace">
        <section class="map-card">
          <div id="india-map"></div>
          <div class="map-status" id="map-status" aria-live="polite">Loading map data…</div>
          <div class="map-controls">
            <button id="zoom-out" aria-label="Zoom out">−</button>
            <button id="zoom-in" aria-label="Zoom in">+</button>
            <button id="recenter">⟲ &nbsp; Recenter</button>
          </div>
          <div class="map-legend">
            <div class="legend-title" id="legend-title">ACTIVITY INTENSITY</div>
            <div class="legend-gradient"></div>
            <div class="legend-labels"><span>LOW</span><span>HIGH</span></div>
          </div>
        </section>
        <aside class="info-panel">
          <div class="location"><span>India</span><strong id="location-name">All India</strong></div>
          <div>
            <div class="section-title" id="panel-title">Transactions</div>
            <div class="eyebrow" id="primary-label">All PhonePe transactions</div>
            <div class="hero-number" id="primary-value">—</div>
          </div>
          <div class="stat-grid" id="stat-grid"></div>
          <div class="divider"></div>
          <div>
            <div class="category-heading" id="category-heading">CATEGORIES · INDIA</div>
            <div class="category-list" id="category-list"></div>
          </div>
          <div class="divider"></div>
          <div class="tabs">
            <button class="tab" data-tab="states">States</button>
            <button class="tab active" data-tab="districts">Districts</button>
          </div>
          <div class="category-heading" id="rank-heading">TOP STATES BY TRANSACTIONS</div>
          <div class="rank-list" id="rank-list"></div>
          <div class="source">PhonePe Pulse district rankings · matching district centroids from GeoJSON</div>
        </aside>
      </div>
    </main>
    <script>{map_script}</script>
    """,
    height=900,
    alt="PhonePe Pulse interactive 3D geometric India map",
)
