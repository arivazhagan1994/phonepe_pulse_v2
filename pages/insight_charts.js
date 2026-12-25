const data = __INSIGHT_DATA__;
const chartElement = document.getElementById("chart");
const chart = echarts.init(chartElement, null, { renderer: "canvas" });
const colors = ["#a855f7", "#ec4899", "#f97316", "#fbbf24", "#34d399", "#38bdf8", "#818cf8"];
const compactNumber = new Intl.NumberFormat("en-IN", {
  notation: "compact",
  maximumFractionDigits: 2,
});
const fullNumber = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });
const unitFormat = (value) => {
  if (data.unit === "rupees") return `₹${compactNumber.format(value)}`;
  if (data.unit === "average_rupees") return `₹${fullNumber.format(value)}`;
  return compactNumber.format(value);
};

document.getElementById("chart-title").textContent = data.chart_title;
document.getElementById("chart-subtitle").textContent = data.chart_subtitle;

const common = {
  animationDuration: 850,
  animationEasing: "cubicOut",
  textStyle: { color: "#b9accd", fontFamily: "Inter, system-ui, sans-serif" },
  tooltip: {
    trigger: "axis",
    backgroundColor: "#170f27",
    borderColor: "#513c72",
    textStyle: { color: "#f5edff" },
    valueFormatter: (value) => unitFormat(value),
  },
  grid: { left: 24, right: 24, top: 28, bottom: 42, containLabel: true },
};

let option;
if (data.kind === "donut") {
  option = {
    ...common,
    tooltip: {
      ...common.tooltip,
      trigger: "item",
      formatter: (item) =>
        `${item.name}<br/><b>${unitFormat(item.value)}</b> · ${item.percent}%`,
    },
    legend: {
      bottom: 0,
      left: "center",
      textStyle: { color: "#c5b8d7" },
      pageTextStyle: { color: "#c5b8d7" },
      type: "scroll",
    },
    series: [{
      type: "pie",
      radius: ["43%", "72%"],
      center: ["50%", "44%"],
      avoidLabelOverlap: true,
      itemStyle: {
        borderColor: "#100a1c",
        borderWidth: 3,
        borderRadius: 5,
      },
      label: {
        color: "#f2eaff",
        formatter: (item) => `${item.name}\n${item.percent}%`,
      },
      labelLine: { lineStyle: { color: "#75628f" } },
      emphasis: {
        scale: true,
        scaleSize: 8,
        itemStyle: { shadowBlur: 24, shadowColor: "#a855f755" },
      },
      data: data.labels.map((name, index) => ({
        name,
        value: data.values[index],
        itemStyle: { color: colors[index % colors.length] },
      })),
    }],
  };
} else if (data.kind === "line") {
  const series = {
    name: data.chart_title,
    type: "line",
    smooth: 0.28,
    showSymbol: data.labels.length < 20,
    symbolSize: 8,
    lineStyle: {
      width: 3,
      color: "#c084fc",
      shadowBlur: 14,
      shadowColor: "#a855f744",
    },
    itemStyle: { color: "#e879f9", borderColor: "#f5d0fe", borderWidth: 2 },
    areaStyle: {
      color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
        { offset: 0, color: "#a855f755" },
        { offset: 1, color: "#a855f702" },
      ]),
    },
    data: data.values,
  };
  if (Number.isInteger(data.highlight_index)) {
    series.markPoint = {
      symbol: "pin",
      symbolSize: 48,
      itemStyle: { color: "#f97316" },
      label: { color: "#fff", formatter: "Peak" },
      data: [{ coord: [data.labels[data.highlight_index], data.values[data.highlight_index]] }],
    };
  }
  option = {
    ...common,
    grid: { ...common.grid, left: 28, right: 28, bottom: data.labels.length > 20 ? 78 : 42 },
    xAxis: {
      type: "category",
      boundaryGap: false,
      data: data.labels,
      axisLabel: {
        color: "#a99ab9",
        rotate: data.labels.length > 16 ? 40 : 0,
        interval: data.labels.length > 32 ? Math.ceil(data.labels.length / 16) : "auto",
      },
      axisLine: { lineStyle: { color: "#392758" } },
      axisTick: { show: false },
    },
    yAxis: {
      type: "value",
      axisLabel: { color: "#a99ab9", formatter: unitFormat },
      splitLine: { lineStyle: { color: "#ffffff12", type: "dashed" } },
    },
    dataZoom: data.labels.length > 20
      ? [{ type: "inside" }, { type: "slider", height: 18, bottom: 12, borderColor: "#392758" }]
      : [],
    series: [series],
  };
} else {
  option = {
    ...common,
    grid: { ...common.grid, left: 100, right: 38, top: 12, bottom: 22 },
    xAxis: {
      type: "value",
      axisLabel: { color: "#a99ab9", formatter: unitFormat },
      splitLine: { lineStyle: { color: "#ffffff12", type: "dashed" } },
    },
    yAxis: {
      type: "category",
      inverse: true,
      data: data.labels,
      axisLabel: { color: "#e3d8ef", width: 86, overflow: "truncate" },
      axisLine: { show: false },
      axisTick: { show: false },
    },
    series: [{
      type: "bar",
      data: data.values.map((value, index) => ({
        value,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: colors[index % colors.length] + "99" },
            { offset: 1, color: colors[index % colors.length] },
          ]),
          borderRadius: [0, 7, 7, 0],
        },
      })),
      barMaxWidth: 25,
      showBackground: true,
      backgroundStyle: { color: "#ffffff08", borderRadius: [0, 7, 7, 0] },
      label: {
        show: true,
        position: "right",
        color: "#d9cce9",
        formatter: (item) => unitFormat(item.value),
      },
      emphasis: { focus: "self", itemStyle: { shadowBlur: 14, shadowColor: "#c084fc55" } },
    }],
  };
}

chart.setOption(option);
new ResizeObserver(() => chart.resize()).observe(chartElement);
