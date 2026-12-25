const analytics = __ANALYTICS_DATA__;
const numberFormat = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
const compactFormat = new Intl.NumberFormat("en-IN", {
  notation: "compact",
  maximumFractionDigits: 1,
});
const currencyFormat = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});

function formatCount(value) {
  return numberFormat.format(value || 0);
}

function compactCount(value) {
  return compactFormat.format(value || 0);
}

function formatMetric(value) {
  return analytics.radial_metric.unit === "rupees"
    ? currencyFormat.format(value || 0)
    : formatCount(value);
}

function compactCurrency(value) {
  return `₹${compactFormat.format(value || 0)}`;
}

function safeText(value) {
  const node = document.createElement("span");
  node.textContent = value == null ? "" : String(value);
  return node.innerHTML;
}

function showNotice(targetId, message) {
  const target = document.getElementById(targetId);
  target.innerHTML = "";
  const notice = document.createElement("div");
  notice.className = "notice";
  notice.textContent = message;
  target.append(notice);
}

function buildSankey() {
  const subtitle = document.getElementById("sankey-subtitle");
  const regionLabel =
    analytics.region === "All India" ? "All India" : analytics.region;
  subtitle.textContent =
    `${regionLabel} · Q${analytics.quarter} ${analytics.year} · transaction count`;

  if (!analytics.sankey_flows.length) {
    showNotice("sankey", "No category-to-state flow data is available for this period.");
    return null;
  }

  const stateTotals = new Map();
  analytics.sankey_flows.forEach((flow) => {
    stateTotals.set(
      flow.target,
      (stateTotals.get(flow.target) || 0) + flow.value,
    );
  });
  const keepStates =
    analytics.region === "All India"
      ? new Set(
          [...stateTotals.entries()]
            .sort((left, right) => right[1] - left[1])
            .slice(0, 12)
            .map(([state]) => state),
        )
      : new Set(stateTotals.keys());

  const combined = new Map();
  analytics.sankey_flows.forEach((flow) => {
    const target =
      analytics.region === "All India" && !keepStates.has(flow.target)
        ? "Other states"
        : flow.target;
    const key = `${flow.source}\u0000${target}`;
    combined.set(key, (combined.get(key) || 0) + flow.value);
  });
  const links = [...combined.entries()].map(([key, value]) => {
    const [source, target] = key.split("\u0000");
    return { source, target, value };
  });
  const categories = [...new Set(links.map((link) => link.source))];
  const targets = [...new Set(links.map((link) => link.target))];
  const categoryColors = {
    P2P: "#b46aff",
    Retail: "#37d6c1",
    Utility: "#ffb454",
  };
  const stateColors = [
    "#7386ff",
    "#f276a9",
    "#6ac9ff",
    "#c29aff",
    "#8fda73",
    "#ff8f69",
    "#51cbb4",
    "#d6a64e",
    "#9f88ff",
    "#f57dbd",
    "#64a9ff",
    "#a2c46e",
  ];
  const nodes = [
    ...categories.map((name) => ({
      name,
      itemStyle: { color: categoryColors[name] || "#b46aff" },
    })),
    ...targets.map((name, index) => ({
      name,
      itemStyle: {
        color: name === "Other states" ? "#55476b" : stateColors[index % stateColors.length],
      },
    })),
  ];
  const chart = echarts.init(document.getElementById("sankey"));
  chart.setOption({
    animationDuration: 850,
    tooltip: {
      trigger: "item",
      backgroundColor: "#17102a",
      borderColor: "#49366b",
      textStyle: { color: "#f4eaff" },
      formatter: (item) => {
        const value = formatCount(item.value);
        if (item.data && item.data.source) {
          return `${safeText(item.data.source)} → ${safeText(item.data.target)}<br/><b>${value}</b> transactions`;
        }
        return `${safeText(item.name)}<br/><b>${value}</b> transactions`;
      },
    },
    series: [
      {
        type: "sankey",
        orient: "horizontal",
        nodeAlign: "justify",
        left: 12,
        right: 118,
        top: 16,
        bottom: 20,
        nodeWidth: 13,
        nodeGap: 10,
        layoutIterations: 48,
        draggable: true,
        data: nodes,
        links,
        itemStyle: { borderWidth: 0.6, borderColor: "#ffffff66" },
        lineStyle: { color: "gradient", opacity: 0.28, curveness: 0.5 },
        label: {
          color: "#d8d0e7",
          fontSize: 10,
          formatter: (item) =>
            item.name.length > 22 ? `${item.name.slice(0, 20)}…` : item.name,
        },
        emphasis: { focus: "adjacency" },
      },
    ],
  });
  return chart;
}

function buildCombo() {
  const subtitle = document.getElementById("combo-subtitle");
  const first = analytics.timeline[0];
  const last = analytics.timeline[analytics.timeline.length - 1];
  subtitle.textContent =
    `${analytics.region} · Q${first.quarter} ${first.year} – Q${last.quarter} ${last.year} · drag the slider to zoom`;

  if (!analytics.timeline.length) {
    showNotice("combo", "No quarterly transaction history is available.");
    return null;
  }

  const transactionSeries = analytics.timeline.map((item) => [
    Date.UTC(item.year, (item.quarter - 1) * 3, 1),
    item.transactions,
  ]);
  const valueSeries = analytics.timeline.map((item) => [
    Date.UTC(item.year, (item.quarter - 1) * 3, 1),
    item.payment_value,
  ]);
  const chart = echarts.init(document.getElementById("combo"));
  chart.setOption({
    animationDuration: 750,
    color: ["#a46aff", "#ffae58"],
    grid: { top: 52, left: 18, right: 22, bottom: 60, containLabel: true },
    legend: {
      top: 8,
      textStyle: { color: "#c5b9d8", fontSize: 10 },
      itemWidth: 12,
      itemHeight: 8,
    },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "cross", lineStyle: { color: "#a99abb" } },
      backgroundColor: "#17102a",
      borderColor: "#49366b",
      textStyle: { color: "#f4eaff" },
      formatter: (items) => {
        const date = new Date(Number(items[0].axisValue));
        const quarter = Math.floor(date.getUTCMonth() / 3) + 1;
        const heading = `${date.getUTCFullYear()} Q${quarter}`;
        const lines = items.map((item) => {
          const value =
            item.seriesName === "Payment value"
              ? currencyFormat.format(item.value[1])
              : formatCount(item.value[1]);
          return `${safeText(item.seriesName)}: <b>${value}</b>`;
        });
        return `${heading}<br/>${lines.join("<br/>")}`;
      },
    },
    xAxis: {
      type: "time",
      boundaryGap: false,
      splitNumber: 8,
      axisLabel: {
        color: "#9c8db6",
        formatter: (value) => {
          const date = new Date(Number(value));
          let year = date.getUTCFullYear();
          let quarter = Math.floor(date.getUTCMonth() / 3) + 1;
          if (date.getUTCMonth() === 11 && date.getUTCDate() >= 30) {
            year += 1;
            quarter = 1;
          }
          return `Q${quarter} '${String(year).slice(-2)}`;
        },
      },
      axisLine: { lineStyle: { color: "#392b50" } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    yAxis: [
      {
        type: "value",
        name: "Transactions",
        nameTextStyle: { color: "#a99abb", fontSize: 9 },
        axisLabel: { color: "#9c8db6", formatter: compactCount },
        splitLine: { lineStyle: { color: "#2b203d", type: "dashed" } },
      },
      {
        type: "value",
        name: "Payment value",
        nameTextStyle: { color: "#a99abb", fontSize: 9 },
        axisLabel: { color: "#9c8db6", formatter: compactCurrency },
        splitLine: { show: false },
      },
    ],
    dataZoom: [
      { type: "inside", xAxisIndex: 0, filterMode: "none" },
      {
        type: "slider",
        xAxisIndex: 0,
        height: 14,
        bottom: 8,
        borderColor: "transparent",
        backgroundColor: "#1d1530",
        fillerColor: "#b46aff44",
        handleStyle: { color: "#c69aff" },
        textStyle: { color: "#8f80a5", fontSize: 9 },
      },
    ],
    series: [
      {
        name: "Transactions",
        type: "bar",
        yAxisIndex: 0,
        data: transactionSeries,
        barMaxWidth: 14,
        itemStyle: {
          borderRadius: [4, 4, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "#d08bff" },
            { offset: 1, color: "#6940bd" },
          ]),
        },
        emphasis: { focus: "series" },
      },
      {
        name: "Payment value",
        type: "line",
        yAxisIndex: 1,
        data: valueSeries,
        smooth: 0.24,
        showSymbol: false,
        lineStyle: { width: 3, color: "#ffb454" },
        itemStyle: { color: "#ffd08a" },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "#ffb45442" },
            { offset: 1, color: "#ffb45400" },
          ]),
        },
        emphasis: { focus: "series" },
      },
    ],
  });
  return chart;
}

function buildRadial() {
  const metric = analytics.radial_metric;
  document.getElementById("radial-title").textContent =
    `Radial-gradient · ${metric.label} by state`;
  document.getElementById("radial-subtitle").textContent =
    `Top 12 states and remaining states · Q${analytics.quarter} ${analytics.year}`;

  if (!analytics.radial_states.length) {
    showNotice("radial", "No state contribution data is available for this period.");
    return null;
  }

  const sortedStates = [...analytics.radial_states].sort(
    (left, right) => right.value - left.value,
  );
  const visibleStates = sortedStates.slice(0, 12);
  const otherValue = sortedStates
    .slice(12)
    .reduce((total, state) => total + state.value, 0);
  const rows = [...visibleStates];
  if (otherValue) rows.push({ name: "Other states", value: otherValue });

  const palette = [
    ["#6841c7", "#d0a6ff"],
    ["#126e75", "#52e0ca"],
    ["#9a4c26", "#ffc16b"],
    ["#3c57a5", "#8cb6ff"],
    ["#8b315c", "#ff9bbd"],
    ["#45692c", "#a9e178"],
    ["#64418c", "#d2a4ff"],
    ["#216b86", "#79d7ff"],
    ["#8c5c22", "#f7cb76"],
    ["#76404c", "#ffa0a5"],
    ["#3b6c66", "#7ee0c0"],
    ["#6d4d7e", "#d8a8e8"],
    ["#483e58", "#9282a8"],
  ];
  const chart = echarts.init(document.getElementById("radial"));
  chart.setOption({
    animationDuration: 900,
    tooltip: {
      trigger: "item",
      backgroundColor: "#17102a",
      borderColor: "#49366b",
      textStyle: { color: "#f4eaff" },
      formatter: (item) =>
        `${safeText(item.name)}<br/><b>${formatMetric(item.value)}</b> · ${item.percent}%`,
    },
    legend: {
      type: "scroll",
      orient: "vertical",
      right: 0,
      top: "middle",
      width: "37%",
      itemWidth: 10,
      itemHeight: 10,
      textStyle: { color: "#c5b9d8", fontSize: 10 },
    },
    series: [
      {
        type: "pie",
        roseType: "radius",
        radius: ["24%", "76%"],
        center: ["36%", "52%"],
        minAngle: 2,
        itemStyle: {
          borderColor: "#0c0815",
          borderWidth: 2,
          borderRadius: 4,
          color: (item) => {
            const [inner, outer] = palette[item.dataIndex % palette.length];
            return new echarts.graphic.RadialGradient(0.5, 0.5, 0.9, [
              { offset: 0, color: inner },
              { offset: 1, color: outer },
            ]);
          },
        },
        label: { show: false },
        emphasis: {
          scale: true,
          scaleSize: 7,
          label: {
            show: true,
            position: "outside",
            color: "#f4eaff",
            fontSize: 10,
            formatter: "{b}",
          },
        },
        data: rows,
      },
    ],
  });
  return chart;
}

if (typeof echarts === "undefined") {
  ["sankey", "combo", "radial"].forEach((target) =>
    showNotice(target, "The chart library did not load. Check your internet connection and reload."),
  );
} else {
  const charts = [buildSankey(), buildCombo(), buildRadial()].filter(Boolean);
  document.getElementById("source-note").textContent =
    "Source: local PhonePe Pulse data · Sankey category totals reconcile with national totals";
  const resizeCharts = () => charts.forEach((chart) => chart.resize());
  if ("ResizeObserver" in window) {
    new ResizeObserver(resizeCharts).observe(document.body);
  } else {
    window.addEventListener("resize", resizeCharts);
  }
}
