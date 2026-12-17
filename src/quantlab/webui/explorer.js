const byId = id => document.getElementById(id);
const strategy = byId("strategy");
const dialog = document.querySelector("dialog");
let info, period, metric = "equity";

function showPeriod(row) {
  period = row;
  for (const button of byId("periods").children)
    button.setAttribute("aria-pressed", button.value === period?.Period);
  byId("metrics").hidden = !row;
  byId("no-performance").hidden = !!row;
  showChart();
  if (!row) return;

  for (const [id, key] of Object.entries({pnl:"PnL", dd:"Max DD", sharpe:"Sharpe", wins:"Win Rate", trades:"# Trades"})) {
    const value = row[key];
    const valid = Number.isFinite(parseFloat(value));
    byId(id).textContent = valid ? (id === "pnl" && parseFloat(value) > 0 ? "+" : "") + value : "—";
    byId(id).classList.toggle("loss", valid && parseFloat(value) < 0);
  }
  const diff = row["vs B&H"];
  byId("benchmark").textContent = Number.isFinite(parseFloat(diff))
    ? diff.replace("%", " pp") + " vs buy & hold" : "";
}

function showChart() {
  const chart = byId("chart");
  chart.replaceChildren();
  for (const button of byId("measure").children)
    button.setAttribute("aria-pressed", button.value === metric);
  const yearly = metric !== "equity";
  const holdout = !yearly && period?.holdout;
  const start = yearly ? info.years?.[0]?.startYear : period?.startYear;
  const end = yearly ? info.years?.at(-1)?.endYear : period?.endYear;
  byId("chart-title").textContent = yearly ? "Yearly breakdown" : "Equity curve";
  const range = !start ? "" : start === end ? start : start + "–" + end;
  byId("chart-range").textContent = holdout ? range + " · Holdout" : range;
  byId("chart-range").classList.toggle("holdout", !!holdout);
  if (yearly) showYears(chart);
  else showCurve(chart, info.curves?.[period?.Period], byId("chart-range").textContent, holdout);
}

// The two report types are independent runs. Keep years on their own scale.
function showYears(chart) {
  const rows = info.years || [];
  const values = rows.map(row => parseFloat(row[metric]?.replaceAll(",", "")));
  const numbers = values.filter(Number.isFinite);
  if (!numbers.length) {
    chart.innerHTML = '<p class="empty">No matching robustness report.</p>';
    return;
  }
  const peak = Math.max(...numbers.map(Math.abs)) || 1;
  const step = tickStep(peak);
  const high = Math.ceil(Math.max(0, ...numbers) / step) * step;
  const min = Math.min(0, ...numbers);
  const low = min < 0 ? min - step * 0.55 : 0; // room for the label under the lowest bar
  const scale = value => 100 * (value - low) / (high - low || 1);
  const plot = document.createElement("div");
  plot.className = "plot";
  chart.append(plot);
  for (let i = Math.ceil(low / step); i <= Math.round(high / step); i++) {
    gridLine(plot, scale(i * step), +(i * step).toFixed(3) + "%", i === 0);
  }
  rows.forEach((row, i) => {
    const n = values[i];
    const column = document.createElement("div");
    column.className = row.holdout ? "column holdout" : "column";
    if (period && row.startYear >= period.startYear && row.endYear <= period.endYear)
      column.classList.add("in-period");
    const year = document.createElement("span");
    year.textContent = row.Period;
    if (row.holdout) column.title = row.Period + " · Holdout";
    const bar = document.createElement("div");
    bar.className = n < 0 ? "bar-value negative" : "bar-value";
    if (!n) bar.style.minHeight = "0";
    const label = document.createElement("b");
    label.textContent = Number.isFinite(n) ? row[metric] : "—";
    bar.style.bottom = scale(Math.min(n || 0, 0)) + "%";
    bar.style.height = Math.abs(scale(n || 0) - scale(0)) + "%";
    bar.append(label);
    column.append(year, bar);
    plot.append(column);
  });
}

function update() {
  info = JSON.parse(strategy.selectedOptions[0].dataset.info);
  byId("symbol").textContent = info.symbol || "—";
  byId("selected").textContent = strategy.selectedOptions[0].textContent;
  byId("settings").replaceChildren(byId("costs-" + strategy.value).content.cloneNode(true));
  byId("run-btn").disabled = !!info.invalid;
  const holdouts = info.holdouts?.length ? " Includes holdouts (" + info.holdouts.join(", ") + ")." : "";
  byId("notice").textContent = info.invalid ? "" : "This replaces the selected reports." + holdouts;
  for (const row of document.querySelectorAll("tr[data-id]"))
    row.classList.toggle("selected", row.dataset.id === strategy.value);
  const rows = info.performance || [];
  byId("legend").hidden = !info.holdouts?.length;
  byId("periods").replaceChildren();
  for (const row of rows) {
    const button = document.createElement("button");
    button.value = row.Period;
    button.textContent = row.Period.replace("-", "–");
    if (row.holdout) {
      button.className = "holdout";
      button.title = button.textContent + " · Holdout";
      button.setAttribute("aria-label", button.title);
    }
    button.onclick = () => showPeriod(row);
    byId("periods").append(button);
  }
  showPeriod(rows.find(row => row.Period === period?.Period) || rows.findLast(row => !row.holdout) || rows.at(-1));
}

strategy.onchange = update;
for (const button of document.querySelectorAll(".pick")) {
  button.onclick = () => {
    strategy.value = button.value;
    update();
    strategy.focus({preventScroll:true});
    window.scrollTo(0, 0);
  };
}
for (const button of byId("measure").children) {
  button.onclick = () => { metric = button.value; showChart(); };
}
update();

const submit = byId("run-btn");
const close = byId("close");
const cancel = byId("cancel");
let running = false, refresh = false;
byId("open").onclick = () => dialog.showModal();
close.onclick = cancel.onclick = () => dialog.close();
dialog.oncancel = event => { if (running) event.preventDefault(); };
dialog.onclose = () => {
  if (refresh) {
    sessionStorage.setItem("quantlab-selection", strategy.value);
    location.reload();
  }
};
const saved = sessionStorage.getItem("quantlab-selection");
if (saved) {
  sessionStorage.removeItem("quantlab-selection");
  if (Array.from(strategy.options).some(option => option.value === saved)) {
    strategy.value = saved;
    update();
  }
}

byId("backtest-form").onsubmit = async event => {
  event.preventDefault();
  if (running || info.invalid || refresh) return;
  const body = new URLSearchParams(new FormData(event.currentTarget));
  const status = byId("status"), output = byId("output");
  const started = Date.now();
  running = submit.disabled = cancel.disabled = close.disabled = byId("variant").disabled = true;
  status.textContent = "Running backtest…";
  output.hidden = true;
  const clock = setInterval(() => {
    status.textContent = "Running backtest… " + Math.floor((Date.now() - started) / 1000) + "s";
  }, 1000);
  try {
    const response = await fetch("/run", {method:"POST", body});
    const text = await response.text();
    if (!response.ok) throw new Error(text || response.statusText);
    const [log, result] = text.split("---RESULT---");
    const fragment = document.createElement("template");
    fragment.innerHTML = result || "";
    const success = fragment.content.querySelector('[data-status="success"]');
    output.textContent = new DOMParser().parseFromString(log, "text/html").body.textContent;
    output.hidden = !log.trim();
    status.textContent = success ? "Completed in " + ((Date.now() - started) / 1000).toFixed(1) + "s" : "Backtest failed";
    if (success) {
      refresh = true;
      submit.hidden = true;
      cancel.textContent = "Done";
      byId("result").replaceChildren(fragment.content);
    }
  } catch (error) {
    status.textContent = "Backtest failed. " + error.message;
  } finally {
    clearInterval(clock);
    running = submit.disabled = cancel.disabled = close.disabled = false;
    byId("variant").disabled = refresh;
  }
};
