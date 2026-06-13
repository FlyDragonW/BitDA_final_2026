const money = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
const integer = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });

const palette = {
  stablecoin: "#1f8a70",
  dex: "#247ba0",
  nft: "#d96c2c",
  external: "#66737d"
};

function shortAddress(address) {
  if (!address) return "unknown";
  return `${address.slice(0, 6)}...${address.slice(-4)}`;
}

function setText(id, value) {
  document.getElementById(id).textContent = value;
}

function drawLineChart(canvas, rows) {
  const ctx = canvas.getContext("2d");
  const width = canvas.clientWidth * window.devicePixelRatio;
  const height = canvas.clientHeight * window.devicePixelRatio;
  canvas.width = width;
  canvas.height = height;
  ctx.clearRect(0, 0, width, height);

  const padding = { top: 24, right: 24, bottom: 42, left: 58 };
  const dates = [...new Set(rows.map((row) => row.block_date))];
  const segments = [...new Set(rows.map((row) => row.watched_segment))];
  const values = rows.map((row) => Number(row.volume_eth || 0));
  const max = Math.max(...values, 1);
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;

  ctx.strokeStyle = "#dce3e8";
  ctx.lineWidth = 1;
  ctx.font = `${12 * window.devicePixelRatio}px Inter, sans-serif`;
  ctx.fillStyle = "#66737d";

  for (let i = 0; i <= 4; i += 1) {
    const y = padding.top + (plotHeight * i) / 4;
    ctx.beginPath();
    ctx.moveTo(padding.left, y);
    ctx.lineTo(width - padding.right, y);
    ctx.stroke();
    ctx.fillText(integer.format(max * (1 - i / 4)), 8, y + 4);
  }

  segments.forEach((segment) => {
    const byDate = new Map(
      rows.filter((row) => row.watched_segment === segment).map((row) => [row.block_date, Number(row.volume_eth || 0)])
    );
    ctx.strokeStyle = palette[segment] || palette.external;
    ctx.lineWidth = 3 * window.devicePixelRatio;
    ctx.beginPath();
    dates.forEach((date, index) => {
      const x = padding.left + (dates.length === 1 ? 0 : (plotWidth * index) / (dates.length - 1));
      const y = padding.top + plotHeight - ((byDate.get(date) || 0) / max) * plotHeight;
      if (index === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();
  });

  const legendY = height - 16 * window.devicePixelRatio;
  segments.forEach((segment, index) => {
    const x = padding.left + index * 126 * window.devicePixelRatio;
    ctx.fillStyle = palette[segment] || palette.external;
    ctx.fillRect(x, legendY - 9, 10 * window.devicePixelRatio, 10 * window.devicePixelRatio);
    ctx.fillStyle = "#66737d";
    ctx.fillText(segment, x + 16 * window.devicePixelRatio, legendY);
  });
}

function renderAlerts(alerts) {
  const node = document.getElementById("alerts");
  node.innerHTML = "";
  alerts.slice(0, 8).forEach((alert) => {
    const li = document.createElement("li");
    li.innerHTML = `<strong>${alert.watched_label} ${alert.watchlist_direction}</strong>
      <span>${money.format(alert.value_eth)} ETH - ${shortAddress(alert.counterparty)} - ${alert.alert_type}</span>`;
    node.appendChild(li);
  });
}

function renderBars(rows) {
  const node = document.getElementById("counterpartyBars");
  node.innerHTML = "";
  const max = Math.max(...rows.map((row) => Number(row.volume_eth || 0)), 1);
  rows.slice(0, 10).forEach((row) => {
    const width = Math.max(4, (Number(row.volume_eth || 0) / max) * 100);
    const div = document.createElement("div");
    div.className = "bar-row";
    div.innerHTML = `<strong>${row.watched_label} ${row.watchlist_direction}</strong>
      <span>${shortAddress(row.counterparty)} - ${money.format(row.volume_eth)} ETH - ${integer.format(row.tx_count)} tx</span>
      <div class="bar-track"><div class="bar-fill" style="width:${width}%"></div></div>`;
    node.appendChild(div);
  });
}

function renderFlows(rows) {
  const node = document.getElementById("flows");
  node.innerHTML = "";
  rows.slice(0, 20).forEach((row) => {
    const tr = document.createElement("tr");
    const directionClass = row.watchlist_direction === "out" ? "out" : "";
    tr.innerHTML = `<td>${new Date(row.block_timestamp).toISOString().slice(0, 16).replace("T", " ")}</td>
      <td>${row.watched_label}</td>
      <td><span class="pill ${directionClass}">${row.watchlist_direction}</span></td>
      <td class="mono">${shortAddress(row.counterparty)}</td>
      <td>${money.format(row.value_eth)} ETH</td>
      <td>${money.format(row.gas_price_gwei)} gwei</td>`;
    node.appendChild(tr);
  });
}

fetch("assets/demo-data.json")
  .then((response) => response.json())
  .then((data) => {
    const summary = data.summary;
    setText("transactions", integer.format(summary.transactions));
    setText("watchlistVolume", `${money.format(summary.watchlist_volume_eth)} ETH`);
    setText("counterparties", integer.format(summary.counterparties));
    setText("avgGas", `${money.format(summary.avg_gas_price_gwei)} gwei`);
    setText("volumeTotal", `${money.format(summary.volume_eth)} ETH total`);
    setText("alertCount", `${integer.format(data.alerts.length)} alerts`);
    setText("flowCount", `${integer.format(data.recent_flows.length)} rows`);

    drawLineChart(document.getElementById("volumeChart"), data.daily_flow);
    renderAlerts(data.alerts);
    renderBars(data.counterparties);
    renderFlows(data.recent_flows);

    window.addEventListener("resize", () => drawLineChart(document.getElementById("volumeChart"), data.daily_flow));
  });

