const pulse = __PULSE_DATA__;
const numberFormat = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 1 });
const compactFormat = new Intl.NumberFormat("en-IN", {
  notation: "compact",
  maximumFractionDigits: 1,
});
const currencyFormat = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});
const indiaGeoJsonUrl =
  "https://gist.githubusercontent.com/jbrobst/56c13bbbf9d97d187fea01ca62ea5112/raw/e388c4cae20aa53cb5090210a42ebb9b765c0a36/india_states.geojson";

function formatted(value) {
  return pulse.metric.unit === "rupees"
    ? currencyFormat.format(value)
    : numberFormat.format(value);
}

function compact(value) {
  return pulse.metric.unit === "rupees"
    ? `₹${compactFormat.format(value)}`
    : compactFormat.format(value);
}

function addSummary(label, value, detail) {
  const card = document.createElement("article");
  card.className = "card";

  const title = document.createElement("div");
  title.className = "metric-label";
  title.textContent = label;

  const amount = document.createElement("div");
  amount.className = "metric-value";
  amount.textContent = value;

  const caption = document.createElement("div");
  caption.className = "metric-detail";
  caption.textContent = detail;

  card.append(title, amount, caption);
  document.getElementById("summary").append(card);
}

function showNotice(targetId, message) {
  const target = document.getElementById(targetId);
  target.innerHTML = "";
  const notice = document.createElement("div");
  notice.className = "notice";
  notice.textContent = message;
  target.append(notice);
}

function buildSummary() {
  document.getElementById("data-note").textContent =
    pulse.metric.unit === "rupees"
      ? "Source: PhonePe Pulse local dataset · Transaction amounts in ₹"
      : `Source: PhonePe Pulse local dataset · ${pulse.metric.label}`;

  addSummary(
    pulse.metric.summary,
    formatted(pulse.total),
    `India · ${pulse.year} Q${pulse.quarter}`,
  );
  addSummary(
    "Leading state",
    pulse.top_state ? pulse.top_state.name : "No state data",
    pulse.top_state ? formatted(pulse.top_state.value) : "Unavailable for this period",
  );
  addSummary(
    "Selected quarter",
    `Q${pulse.quarter} ${pulse.year}`,
    `Top ${pulse.states.length} states ranked`,
  );
}

function buildTrend() {
  const isRegistered = pulse.metric.label.startsWith("Registered");
  document.getElementById("trend-title").textContent = isRegistered
    ? `${pulse.metric.label} growth`
    : "Payment activity over time";
  document.getElementById("trend-subtitle").textContent = isRegistered
    ? "Latest available quarter each year · cumulative registrations"
    : `Annual totals from quarterly Pulse data${
        pulse.partial_years.length
          ? ` · Partial-year totals: ${pulse.partial_years.join(", ")}`
          : ""
      }`;

  if (!pulse.annual.length) {
    showNotice("trend", "No annual data is available for this metric.");
    return;
  }

  const chart = echarts.init(document.getElementById("trend"));
  chart.setOption({
    animationDuration: 700,
    grid: { top: 24, left: 18, right: 18, bottom: 52, containLabel: true },
    tooltip: {
      trigger: "axis",
      backgroundColor: "#151d2b",
      borderColor: "#2b3850",
      textStyle: { color: "#eef2fa" },
      formatter: (items) =>
        `${items[0].axisValue}<br/><b>${formatted(items[0].value)}</b>`,
    },
    xAxis: {
      type: "category",
      boundaryGap: false,
      data: pulse.annual.map((item) => item.year),
      axisLabel: { color: "#8f9bb0" },
      axisLine: { lineStyle: { color: "#293449" } },
      axisTick: { show: false },
    },
    yAxis: {
      type: "value",
      scale: true,
      axisLabel: { color: "#8f9bb0", formatter: compact },
      splitLine: { lineStyle: { color: "#202a3a", type: "dashed" } },
    },
    dataZoom: [
      { type: "inside", filterMode: "none" },
      {
        type: "slider",
        height: 16,
        bottom: 6,
        borderColor: "transparent",
        backgroundColor: "#182234",
        fillerColor: "#a84dff44",
        handleStyle: { color: "#b46aff" },
        textStyle: { color: "#778398" },
      },
    ],
    series: [
      {
        name: pulse.metric.label,
        type: "line",
        smooth: 0.3,
        symbol: "circle",
        symbolSize: 8,
        data: pulse.annual.map((item) => item.value),
        lineStyle: { width: 3, color: "#b46aff" },
        itemStyle: { color: "#d3a7ff", borderColor: "#111827", borderWidth: 2 },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "#a84dff66" },
            { offset: 1, color: "#a84dff05" },
          ]),
        },
        emphasis: { focus: "series", scale: 1.4 },
      },
    ],
  });
  return chart;
}

function buildMix() {
  const title = document.getElementById("mix-title");
  const subtitle = document.getElementById("mix-subtitle");
  const isTransactions = pulse.metric.label.startsWith("Transaction");
  title.textContent = isTransactions ? "Payment category mix" : "State contribution";
  subtitle.textContent = isTransactions
    ? "Transactions by category · hover for count and share"
    : "Top states in this quarter · hover for exact values";

  if (!pulse.categories.length) {
    showNotice("mix", "No category breakdown is available for this period.");
    return;
  }

  const chart = echarts.init(document.getElementById("mix"));
  chart.setOption({
    animationDuration: 700,
    color: ["#b46aff", "#37d6c1", "#ffb454", "#528cff", "#ff6d9c", "#89db69"],
    tooltip: {
      trigger: "item",
      backgroundColor: "#151d2b",
      borderColor: "#2b3850",
      textStyle: { color: "#eef2fa" },
      formatter: (item) =>
        `${item.name}<br/><b>${numberFormat.format(item.value)}</b> · ${item.percent}%`,
    },
    legend: {
      type: "scroll",
      orient: "vertical",
      right: 0,
      top: "middle",
      width: "38%",
      textStyle: { color: "#b7c1d2" },
    },
    series: [
      {
        type: "pie",
        radius: ["48%", "76%"],
        center: ["34%", "50%"],
        minAngle: 3,
        itemStyle: { borderColor: "#111827", borderWidth: 3, borderRadius: 5 },
        label: { show: false },
        emphasis: {
          scale: true,
          scaleSize: 7,
          label: { show: true, color: "#f5f7fb", fontWeight: 700 },
        },
        data: pulse.categories,
      },
    ],
  });
  return chart;
}

function buildStates() {
  if (!pulse.states.length) {
    showNotice("states", "No state-level data is available for this period.");
    return;
  }

  const chart = echarts.init(document.getElementById("states"));
  const states = [...pulse.states].reverse();
  chart.setOption({
    animationDuration: 700,
    grid: { top: 12, left: 24, right: 32, bottom: 12, containLabel: true },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      backgroundColor: "#151d2b",
      borderColor: "#2b3850",
      textStyle: { color: "#eef2fa" },
      formatter: (items) =>
        `${items[0].name}<br/><b>${formatted(items[0].value)}</b>`,
    },
    xAxis: {
      type: "value",
      axisLabel: { color: "#8f9bb0", formatter: compact },
      splitLine: { lineStyle: { color: "#202a3a", type: "dashed" } },
    },
    yAxis: {
      type: "category",
      data: states.map((state) => state.name),
      axisLabel: { color: "#c5ccda", width: 160, overflow: "truncate" },
      axisLine: { show: false },
      axisTick: { show: false },
    },
    series: [
      {
        type: "bar",
        data: states.map((state) => state.value),
        barMaxWidth: 20,
        showBackground: true,
        backgroundStyle: { color: "#192337", borderRadius: [0, 6, 6, 0] },
        itemStyle: {
          borderRadius: [0, 6, 6, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: "#6240d8" },
            { offset: 1, color: "#37d6c1" },
          ]),
        },
        emphasis: { focus: "self" },
      },
    ],
  });
  return chart;
}

function buildIndiaMap(charts) {
  const subtitle = document.getElementById("map-subtitle");
  subtitle.textContent =
    `${pulse.metric.label} by state · Hover for values, drag to pan, scroll to zoom`;

  if (!pulse.map_states.length) {
    showNotice("india-map", "No state-level data is available for this period.");
    return;
  }

  const chart = echarts.init(document.getElementById("india-map"));
  fetch(indiaGeoJsonUrl)
    .then((response) => {
      if (!response.ok) {
        throw new Error(`Map boundary request failed (${response.status})`);
      }
      return response.json();
    })
    .then((geoJson) => {
      if (!Array.isArray(geoJson.features) || !geoJson.features.length) {
        throw new Error("Map boundary data is empty");
      }

      const features = geoJson.features.map((feature) => ({
        ...feature,
        properties: {
          ...feature.properties,
          name: feature.properties.ST_NM,
        },
      }));
      echarts.registerMap("phonepe-india", { ...geoJson, features });

      chart.setOption({
        animationDuration: 700,
        tooltip: {
          trigger: "item",
          backgroundColor: "#151d2b",
          borderColor: "#2b3850",
          textStyle: { color: "#eef2fa" },
          formatter: (item) =>
            item.value == null
              ? `${item.name}<br/>No data`
              : `${item.name}<br/><b>${formatted(item.value)}</b>`,
        },
        visualMap: {
          type: "continuous",
          min: 0,
          max: Math.max(...pulse.map_states.map((state) => state.value), 1),
          orient: "horizontal",
          left: "center",
          bottom: 0,
          calculable: false,
          text: ["HIGH", "LOW"],
          textStyle: { color: "#aab5c8", fontSize: 10 },
          inRange: {
            color: ["#182337", "#4258af", "#a84dff", "#37d6c1"],
          },
        },
        series: [
          {
            type: "map",
            map: "phonepe-india",
            data: pulse.map_states,
            roam: true,
            scaleLimit: { min: 0.8, max: 5 },
            layoutCenter: ["50%", "46%"],
            layoutSize: "100%",
            itemStyle: {
              areaColor: "#182337",
              borderColor: "#62708a",
              borderWidth: 0.8,
            },
            emphasis: {
              label: { show: false },
              itemStyle: { areaColor: "#37d6c1", borderColor: "#eaf7ff" },
            },
            select: { disabled: true },
          },
        ],
      });
      charts.push(chart);
    })
    .catch((error) => {
      chart.dispose();
      showNotice("india-map", `India map unavailable: ${error.message}`);
    });
}

if (typeof echarts === "undefined") {
  showNotice("summary", "The chart library did not load. Check your internet connection and reload.");
} else {
  buildSummary();
  const charts = [buildTrend(), buildMix(), buildStates()].filter(Boolean);
  buildIndiaMap(charts);
  const resizeCharts = () => charts.forEach((chart) => chart.resize());
  if ("ResizeObserver" in window) {
    new ResizeObserver(resizeCharts).observe(document.body);
  } else {
    window.addEventListener("resize", resizeCharts);
  }
}
