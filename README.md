# PhonePe Pulse v2

An interactive dashboard for the PhonePe Pulse data in the local `pulse` folder. It
uses Streamlit for the controls and ECharts (JavaScript) for responsive, interactive
charts. Data is read directly from the JSON files; MySQL and a separate data import
step are not required.

The India choropleth sits beside the state leaderboard and follows the selected
metric, year, and quarter. Hover for state values; drag and scroll to explore the map.
Use **Open geometric India view** for a separate 3D state-activity screen with quarter
controls, autoplay, and interactive district/state activity bars. The district view
uses the local Pulse top-district rankings and plots only districts that match the
available boundary geometry; it does not invent coordinates for unmatched districts.
The **Flow & time-scale analytics** screen adds a category-to-state Sankey, a
quarterly transaction-volume/payment-value combo chart, and a radial-gradient
state contribution chart. The **Question Insights** screen answers ten common
questions about state rankings, category mix, growth, and transaction patterns
with interactive charts based on the local Pulse data.

## Run

From this directory, install the app dependency and start the dashboard:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run phonepe.py
```

Choose a metric, year, and quarter in the sidebar. Available periods are detected
from the local dataset. Use **Reload local data** after updating the Pulse files.
The `.venv` folder is ignored by Git.

ECharts is loaded from jsDelivr, and India state boundaries are loaded from the
[India states GeoJSON gist](https://gist.github.com/jbrobst/56c13bbbf9d97d187fea01ca62ea5112).
District centroids are bundled from [geoBoundaries India ADM2](https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/IND/ADM2/geoBoundaries-IND-ADM2_simplified.geojson)
and are licensed under ODbL 1.0; attribution and source metadata are in
`district_centroids.json`. An internet connection is needed for ECharts and the
state map boundary; Pulse metric data remains local and is not uploaded.
