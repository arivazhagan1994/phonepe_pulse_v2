const history = __PULSE_HISTORY__;
const districtCentroids = __DISTRICT_CENTROIDS__;
const INDIA_GEOJSON_URL =
  "https://gist.githubusercontent.com/jbrobst/56c13bbbf9d97d187fea01ca62ea5112/raw/e388c4cae20aa53cb5090210a42ebb9b765c0a36/india_states.geojson";
const countFormat = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
const croreFormat = new Intl.NumberFormat("en-IN", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const currencyFormat = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});
const metricLabels = {
  transactions: "Transactions",
  users: "Registered users",
  merchants: "Registered merchants",
};

let periodIndex = history.length - 1;
let metricKey = "transactions";
let selectedRegion = "All India";
let selectedTab = "districts";
let autoplayTimer = null;
let mapChart = null;
let geoFeatures = null;
let viewDistance = 125;

function formatCount(value) {
  return countFormat.format(value || 0);
}

function formatCrores(value) {
  return `₹${croreFormat.format((value || 0) / 10000000)} Cr`;
}

function safeText(value) {
  const node = document.createElement("span");
  node.textContent = value == null ? "" : String(value);
  return node.innerHTML;
}

function normalizePlace(value) {
  return String(value || "")
    .toLowerCase()
    .replace(/&/g, " and ")
    .replace(/\b(?:district|islands?)\b/g, " ")
    .replace(/[^a-z0-9]/g, "");
}

const districtNameAliases = new Map([
  ["andhrapradesh|visakhapatnam", "vishakhapatnam"],
  ["andhrapradesh|ananthapuramu", "anantapur"],
  ["andhrapradesh|ysrcadapa", "kadapaysr"],
  ["bihar|purbichamparan", "purbachamparan"],
  ["bihar|purnea", "purnia"],
  ["chhattisgarh|balodabazarbhatapara", "balodabazar"],
  ["gujarat|ahmedabad", "ahmadabad"],
  ["haryana|gurugram", "gurgaon"],
  ["jammuandkashmir|baramulla", "baramula"],
  ["jammuandkashmir|budgam", "badgam"],
  ["jharkhand|hazaribag", "hazaribagh"],
  ["karnataka|bengaluruurban", "bangalore"],
  ["karnataka|bengalururural", "bangalorerural"],
  ["karnataka|belagavi", "belgaum"],
  ["karnataka|kalaburagi", "gulbarga"],
  ["karnataka|mysuru", "mysore"],
  ["karnataka|shivamogga", "shimoga"],
  ["karnataka|tumakuru", "tumkur"],
  ["karnataka|vijayapura", "bijapur"],
  ["maharashtra|ahilyanagar", "ahmadnagar"],
  ["maharashtra|raigad", "raigarh"],
  ["mizoram|siaha", "saiha"],
  ["odisha|angul", "anugul"],
  ["odisha|jajpur", "jajapur"],
  ["tamilnadu|chengalpattu", "chengalputtu"],
  ["tamilnadu|tiruvallur", "thiruvallur"],
  ["telangana|hyderabad", "hydrabad"],
  ["tripura|sepahijala", "sipahijula"],
  ["tripura|unakoti", "unokoti"],
  ["uttarakhand|haridwar", "hardwar"],
  ["westbengal|howrah", "haora"],
  ["westbengal|malda", "maldah"],
]);

function districtKey(state, name) {
  const stateKey = normalizePlace(state);
  const nameKey = normalizePlace(name);
  const alias = districtNameAliases.get(`${stateKey}|${nameKey}`) || nameKey;
  return `${stateKey}|${alias}`;
}

const centroidCounts = new Map();
districtCentroids.forEach((district) => {
  const key = districtKey(district.state, district.name);
  centroidCounts.set(key, (centroidCounts.get(key) || 0) + 1);
});
const uniqueDistrictCentroids = districtCentroids.filter(
  (district) => centroidCounts.get(districtKey(district.state, district.name)) === 1,
);

function currentPeriod() {
  return history[periodIndex];
}

function metricData() {
  return currentPeriod()[metricKey];
}

function selectedMetricState() {
  return metricData().states.find((state) => state.name === selectedRegion);
}

function populateControls() {
  const regionSelect = document.getElementById("region");
  const stateNames = new Set();
  history.forEach((period) => {
    period.transactions.states.forEach((state) => stateNames.add(state.name));
  });
  ["All India", ...Array.from(stateNames).sort()].forEach((name) => {
    const option = document.createElement("option");
    option.value = name;
    option.textContent = name;
    regionSelect.append(option);
  });

  const periodSelect = document.getElementById("period");
  history.forEach((period, index) => {
    const option = document.createElement("option");
    option.value = String(index);
    option.textContent = `Q${period.quarter} ${period.year}`;
    periodSelect.append(option);
  });
  periodSelect.value = String(periodIndex);

  regionSelect.addEventListener("change", () => {
    selectedRegion = regionSelect.value;
    render();
  });
  document.getElementById("metric").addEventListener("change", (event) => {
    metricKey = event.target.value;
    render();
  });
  periodSelect.addEventListener("change", () => {
    periodIndex = Number(periodSelect.value);
    render();
  });
  document.getElementById("previous").addEventListener("click", () => {
    setPeriod(periodIndex - 1);
  });
  document.getElementById("next").addEventListener("click", () => {
    setPeriod(periodIndex + 1);
  });
  document.getElementById("autoplay").addEventListener("click", toggleAutoplay);
  document.getElementById("zoom-in").addEventListener("click", () => changeZoom(-16));
  document.getElementById("zoom-out").addEventListener("click", () => changeZoom(16));
  document.getElementById("recenter").addEventListener("click", () => {
    viewDistance = 125;
    renderMap();
  });
  document.querySelectorAll(".tab").forEach((button) => {
    button.addEventListener("click", () => {
      selectedTab = button.dataset.tab;
      render();
    });
  });
}

function setPeriod(index) {
  periodIndex = Math.max(0, Math.min(history.length - 1, index));
  document.getElementById("period").value = String(periodIndex);
  render();
}

function toggleAutoplay() {
  const button = document.getElementById("autoplay");
  if (autoplayTimer) {
    window.clearInterval(autoplayTimer);
    autoplayTimer = null;
    button.textContent = "▶ Autoplay";
    return;
  }
  button.textContent = "Ⅱ Pause";
  autoplayTimer = window.setInterval(
    () => setPeriod((periodIndex + 1) % history.length),
    2400,
  );
}

function changeZoom(delta) {
  viewDistance = Math.max(68, Math.min(230, viewDistance + delta));
  if (mapChart) {
    mapChart.setOption({ geo3D: { viewControl: { distance: viewDistance } } });
  }
}

function renderStat(label, value) {
  return `<div><div class="stat-label">${safeText(label)}</div><div class="stat-value">${safeText(value)}</div></div>`;
}

function renderCategories(period) {
  const categories = period.transactions.categories || [];
  document.getElementById("category-heading").textContent = "CATEGORIES · INDIA";
  document.getElementById("category-list").innerHTML = categories.length
    ? categories
        .map(
          (category) =>
            `<div class="category-row"><span class="category-name">${safeText(category.name)} transactions</span><span class="category-value">${formatCount(category.value)}</span></div>`,
        )
        .join("")
    : '<div class="empty">No category breakdown for this quarter.</div>';
}

function renderSummary() {
  const period = currentPeriod();
  const selected = selectedMetricState();
  const transactionState = period.transactions.state_transactions.find(
    (state) => state.name === selectedRegion,
  );
  const value = selected ? selected.value : metricData().total;
  const title = metricLabels[metricKey];
  const place = selectedRegion === "All India" ? "All India" : selectedRegion;

  document.getElementById("location-name").textContent = place;
  document.getElementById("panel-title").textContent = title;
  document.getElementById("primary-label").textContent =
    selectedRegion === "All India" ? `All India ${title.toLowerCase()}` : `${place} · ${title.toLowerCase()}`;
  document.getElementById("primary-value").textContent = formatCount(value);

  if (metricKey === "transactions") {
    const transactionCount = transactionState ? transactionState.count : period.transactions.total;
    const paymentAmount = transactionState
      ? transactionState.amount
      : period.transactions.total_amount;
    const average = transactionCount ? paymentAmount / transactionCount : 0;
    document.getElementById("stat-grid").innerHTML =
      renderStat("TOTAL PAYMENT VALUE", formatCrores(paymentAmount)) +
      renderStat("AVG. TRANSACTION VALUE", currencyFormat.format(average));
  } else {
    const nationalValue = metricData().total;
    const leadingState = metricData().leaders[0];
    document.getElementById("stat-grid").innerHTML =
      renderStat("ALL INDIA TOTAL", formatCount(nationalValue)) +
      renderStat(
        "LEADING STATE",
        leadingState ? leadingState.name : "—",
      );
  }

  renderCategories(period);
  renderRankings();
}

function renderRankings() {
  const data = metricData();
  const isStates = selectedTab === "states";
  const entities = isStates
    ? data.leaders
    : data.districts
        .filter(
          (entity) =>
            selectedRegion === "All India" ||
            normalizePlace(entity.state) === normalizePlace(selectedRegion),
        )
        .sort((left, right) => right.value - left.value);
  document.querySelectorAll(".tab").forEach((button) => {
    button.classList.toggle("active", button.dataset.tab === selectedTab);
  });
  document.getElementById("rank-heading").textContent = isStates
    ? `TOP STATES BY ${metricLabels[metricKey].toUpperCase()}`
    : `TOP DISTRICTS BY ${metricLabels[metricKey].toUpperCase()}`;
  document.getElementById("rank-list").innerHTML = entities.length
    ? entities
        .slice(0, 10)
        .map(
          (entity, index) => {
            const name =
              !isStates && selectedRegion === "All India"
                ? `${entity.name} · ${entity.state}`
                : entity.name;
            return `<div class="rank-row"><span class="rank-name"><span class="rank-index">${index + 1}</span>${safeText(name)}</span><span class="rank-value">${formatCount(entity.value)}</span></div>`;
          },
        )
        .join("")
    : '<div class="empty">No district data is available for this period.</div>';
}

function ringCentroid(ring) {
  let twiceArea = 0;
  let longitudeSum = 0;
  let latitudeSum = 0;
  for (let index = 0; index < ring.length - 1; index += 1) {
    const [longitude, latitude] = ring[index];
    const [nextLongitude, nextLatitude] = ring[index + 1];
    const cross = longitude * nextLatitude - nextLongitude * latitude;
    twiceArea += cross;
    longitudeSum += (longitude + nextLongitude) * cross;
    latitudeSum += (latitude + nextLatitude) * cross;
  }
  if (Math.abs(twiceArea) < 0.000001) {
    const points = ring.slice(0, -1);
    return [
      points.reduce((sum, point) => sum + point[0], 0) / points.length,
      points.reduce((sum, point) => sum + point[1], 0) / points.length,
    ];
  }
  return [longitudeSum / (3 * twiceArea), latitudeSum / (3 * twiceArea)];
}

function featureCentroid(feature) {
  const geometry = feature.geometry;
  const polygons =
    geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;
  let weightedLongitude = 0;
  let weightedLatitude = 0;
  let totalArea = 0;
  polygons.forEach((polygon) => {
    const ring = polygon[0];
    const centroid = ringCentroid(ring);
    let twiceArea = 0;
    for (let index = 0; index < ring.length - 1; index += 1) {
      twiceArea +=
        ring[index][0] * ring[index + 1][1] -
        ring[index + 1][0] * ring[index][1];
    }
    const area = Math.abs(twiceArea);
    weightedLongitude += centroid[0] * area;
    weightedLatitude += centroid[1] * area;
    totalArea += area;
  });
  return [weightedLongitude / totalArea, weightedLatitude / totalArea];
}

function renderMap() {
  if (!mapChart || !geoFeatures) return;

  const isDistricts = selectedTab === "districts";
  let bars;
  if (isDistricts) {
    if (!uniqueDistrictCentroids.length) {
      document.getElementById("map-status").textContent =
        "No district centroid data is available.";
      return;
    }

    const districts = metricData().districts.filter(
      (district) =>
        selectedRegion === "All India" ||
        normalizePlace(district.state) === normalizePlace(selectedRegion),
    );
    const values = new Map();
    const duplicateKeys = new Set();
    districts.forEach((district) => {
      const key = districtKey(district.state, district.name);
      if (values.has(key)) duplicateKeys.add(key);
      else values.set(key, district);
    });
    duplicateKeys.forEach((key) => values.delete(key));
    bars = uniqueDistrictCentroids
      .map((feature) => {
        const district = values.get(
          districtKey(feature.state, feature.name),
        );
        if (!district) return null;
        return {
          name: district.name,
          state: district.state,
          actualValue: district.value,
          value: [feature.longitude, feature.latitude, 0],
        };
      })
      .filter(Boolean);
  } else {
    const states = metricData().states;
    const values = new Map(states.map((state) => [state.name, state.value]));
    bars = geoFeatures
      .map((feature) => {
        const name = feature.properties.name;
        const value = values.get(name) || 0;
        if (!value) return null;
        const [longitude, latitude] = featureCentroid(feature);
        return { name, actualValue: value, value: [longitude, latitude, 0] };
      })
      .filter(Boolean);
  }
  const maxValue = Math.max(...bars.map((bar) => bar.actualValue), 1);
  bars.forEach((bar) => {
    bar.value[2] = Math.max(
      isDistricts ? 3 : 8,
      Math.sqrt(bar.actualValue / maxValue) * 150,
    );
  });
  document.getElementById("map-status").textContent = isDistricts
    ? `${formatCount(bars.length)} district columns · Pulse ranking data`
    : `${formatCount(bars.length)} state columns`;

  mapChart.setOption(
    {
      animationDuration: 650,
      backgroundColor: "transparent",
      tooltip: {
        backgroundColor: "#1b1131",
        borderColor: "#7452a8",
        textStyle: { color: "#f4eaff" },
        formatter: (item) => {
          const location = item.data.state
            ? `${safeText(item.data.name)} · ${safeText(item.data.state)}`
            : safeText(item.name);
          const value = formatCount(item.data.actualValue);
          return `${location}<br/><b>${safeText(value)}</b>`;
        },
      },
      visualMap: {
        show: false,
        min: 0,
        max: 160,
        dimension: 2,
        inRange: { color: ["#337a9a", "#54c9bb", "#ffbf4a", "#f25b38"] },
      },
      geo3D: {
        map: "phonepe-india-3d",
        roam: true,
        shading: "lambert",
        label: { show: false },
        itemStyle: {
          color: "#17243c",
          borderColor: "#557294",
          borderWidth: 0.65,
          opacity: 0.92,
        },
        emphasis: {
          itemStyle: { color: "#56427e", borderColor: "#ffd08a" },
        },
        light: {
          main: { intensity: 1.15, shadow: true, alpha: 38, beta: 25 },
          ambient: { intensity: 0.42 },
        },
        viewControl: {
          projection: "perspective",
          alpha: 48,
          beta: 0,
          distance: viewDistance,
          minDistance: 68,
          maxDistance: 230,
          autoRotate: false,
          rotateSensitivity: 1,
          zoomSensitivity: 1,
          panSensitivity: 1,
        },
      },
      series: [
        {
          type: "bar3D",
          coordinateSystem: "geo3D",
          data: bars,
          barSize: isDistricts ? 0.55 : 1.4,
          minHeight: 5,
          shading: "lambert",
          itemStyle: { opacity: 0.92 },
          emphasis: { itemStyle: { color: "#fff1bd", opacity: 1 } },
          label: { show: false },
        },
      ],
    },
    true,
  );
}

function render() {
  const period = currentPeriod();
  document.getElementById("period").value = String(periodIndex);
  document.getElementById("previous").disabled = periodIndex === 0;
  document.getElementById("next").disabled = periodIndex === history.length - 1;
  document.getElementById("metric").value = metricKey;
  document.getElementById("region").value = selectedRegion;
  document.getElementById("legend-title").textContent =
    `${selectedTab === "districts" ? "DISTRICT" : "STATE"} ${metricLabels[metricKey].toUpperCase()} INTENSITY`;
  renderSummary();
  renderMap();
}

function showMapError(error) {
  const map = document.getElementById("india-map");
  map.innerHTML = `<div style="padding:24px;color:#ffbd8b;font:13px system-ui">Could not load India map geometry: ${safeText(error.message || error)}</div>`;
}

if (typeof echarts === "undefined" || typeof echarts.registerMap !== "function") {
  showMapError("ECharts or ECharts GL did not load. Check your internet connection.");
} else {
  populateControls();
  render();
  fetch(INDIA_GEOJSON_URL)
    .then((response) => {
      if (!response.ok) throw new Error(`Boundary request failed (${response.status})`);
      return response.json();
    })
    .then((geoJson) => {
      if (!Array.isArray(geoJson.features) || !geoJson.features.length) {
        throw new Error("Boundary data is empty");
      }
      geoFeatures = geoJson.features.map((feature) => ({
        ...feature,
        properties: { ...feature.properties, name: feature.properties.ST_NM },
      }));
      echarts.registerMap("phonepe-india-3d", {
        type: "FeatureCollection",
        features: geoFeatures,
      });
      mapChart = echarts.init(document.getElementById("india-map"));
      mapChart.on("click", (item) => {
        const state = item.data && item.data.state
          ? item.data.state
          : geoFeatures.some((feature) => feature.properties.name === item.name)
            ? item.name
            : null;
        if (state) {
          selectedRegion = state;
          render();
        }
      });
      renderMap();
      new ResizeObserver(() => mapChart && mapChart.resize()).observe(
        document.querySelector(".map-card"),
      );
    })
    .catch(showMapError);
}
