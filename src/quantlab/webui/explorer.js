const byId = id => document.getElementById(id);
const strategy = byId("strategy");
const peer = byId("peer");
const dialog = document.querySelector("dialog");
const reports = new Map(Array.from(strategy.options, o => [o.value, JSON.parse(o.dataset.info)]));
let info, other, period, metric = "equity";

const numeric = value => parseFloat(value?.replaceAll(",", ""));
function displayMetric(row, key) {
  const value = row?.[key], n = numeric(value);
  if (!Number.isFinite(n)) return "—";
  if (["Max DD ($)", "Final equity", "Costs"].includes(key))
    return n.toLocaleString("en-US", {style:"currency", currency:"USD"});
  return value;
}
const matching = (rows, row) => row && rows?.find(r => r.Period === row.Period &&
  r.startYear === row.startYear && r.endYear === row.endYear && r.holdout === row.holdout);

function compareMetrics(a, b) {
  const body = byId("comparison").tBodies[0];
  body.replaceChildren();
  for (const [label, key] of [["Net return","PnL"], ["Final equity","Final equity"],
                               ["Max drawdown","Max DD"], ["Max DD ($)","Max DD ($)"],
                               ["Underwater","Underwater"], ["Costs","Costs"], ["Sharpe","Sharpe"],
                               ["Win rate","Win Rate"], ["Exposure","Exposure%"], ["Trades","# Trades"]]) {
    const row = body.insertRow();
    row.insertCell().textContent = label;
    for (const [current, rival] of [[a,b], [b,a]]) {
      const cell = row.insertCell();
      cell.textContent = displayMetric(current, key);
      if (["PnL", "Max DD", "Max DD ($)", "Sharpe"].includes(key) && numeric(current?.[key]) > numeric(rival?.[key]))
        cell.className = "better";
    }
  }
}

function showPeriod(row) {
  period = row;
  for (const button of byId("periods").children)
    button.setAttribute("aria-pressed", button.value === period?.Period);
  byId("metrics").hidden = !row || !!other;
  byId("comparison").hidden = !row || !other;
  byId("no-performance").hidden = !!row;
  byId("continuous-note").hidden = !row?.continuous;
  showChart();
  if (!row) return;
  if (other) return compareMetrics(row, matching(other.performance, row));

  for (const [id, key] of Object.entries({pnl:"PnL", dd:"Max DD", "dd-usd":"Max DD ($)", final:"Final equity",
      costs:"Costs", underwater:"Underwater", sharpe:"Sharpe", wins:"Win Rate", trades:"# Trades"})) {
    const n = numeric(row[key]);
    byId(id).textContent = (id === "pnl" && n > 0 ? "+" : "") + displayMetric(row, key);
    byId(id).classList.toggle("loss", n < 0);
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
  const drawdown = metric === "drawdown";
  const yearly = !drawdown && metric !== "equity";
  const holdout = !yearly && period?.holdout;
  const start = yearly ? info.years?.[0]?.startYear : period?.startYear;
  const end = yearly ? info.years?.at(-1)?.endYear : period?.endYear;
  byId("chart-title").textContent = yearly ? "Yearly breakdown" : drawdown ? "Drawdown" : other ? "Equity curves" : "Equity curve";
  const range = !start ? "" : start === end ? start : start + "–" + end;
  byId("chart-range").textContent = holdout ? range + " · Holdout" : range;
  byId("chart-range").classList.toggle("holdout", !!holdout);
  if (yearly) showYears(chart);
  else {
    const first = info.curves?.[period?.Period];
    const second = matching(other?.performance, period) && other.curves?.[period.Period];
    if (other && (!first?.length || !second?.length || first[0][0] !== second[0][0] ||
                  first.at(-1)[0] !== second.at(-1)[0])) {
      chart.innerHTML = '<p class="empty">Both strategies need saved curves covering the same dates.</p>';
      return;
    }
    showCurve(chart, first, byId("chart-range").textContent, holdout, second, drawdown);
  }
}

// The two report types are independent runs. Keep years on their own scale.
function showYears(chart) {
  const rows = info.years || [];
  const values = rows.map(row => other ? [row[metric], matching(other.years, row)?.[metric]] : [row[metric]]);
  const numbers = values.flat().map(numeric).filter(Number.isFinite);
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
  plot.className = other ? "plot paired" : "plot";
  chart.append(plot);
  for (let i = Math.ceil(low / step); i <= Math.round(high / step); i++) {
    gridLine(plot, scale(i * step), +(i * step).toFixed(3) + "%", i === 0);
  }
  rows.forEach((row, i) => {
    const column = document.createElement("div");
    column.className = row.holdout ? "column holdout" : "column";
    if (period && row.startYear >= period.startYear && row.endYear <= period.endYear)
      column.classList.add("in-period");
    const year = document.createElement("span");
    year.textContent = row.Period;
    if (row.holdout) column.title = row.Period + " · Holdout";
    column.append(year);
    for (const value of values[i]) {
      const n = numeric(value);
      const bar = document.createElement("div");
      bar.className = n < 0 ? "bar-value negative" : "bar-value";
      if (!n) bar.style.minHeight = "0";
      const label = document.createElement("b");
      label.textContent = Number.isFinite(n) ? value : "—";
      bar.style.bottom = scale(Math.min(n || 0, 0)) + "%";
      bar.style.height = Math.abs(scale(n || 0) - scale(0)) + "%";
      column.append(bar);
      (other ? column : bar).append(label);
    }
    plot.append(column);
  });
}

function updateComparison() {
  // Selecting the other strategy as primary swaps the pair.
  const previous = peer.value === strategy.value ? peer.dataset.primary : peer.value;
  peer.dataset.primary = strategy.value;
  const choices = Array.from(strategy.options).filter(option => {
    const data = reports.get(option.value);
    return option.value !== strategy.value && data.symbol === info.symbol && (data.performance?.length || data.years?.length);
  });
  peer.replaceChildren(...choices.map(o => new Option(o.textContent, o.value)));
  const preferred = [previous, "ma_crossover", "current"].find(id => choices.some(o => o.value === id));
  if (preferred) peer.value = preferred;
  const available = peer.length && (info.performance?.length || info.years?.length);
  if (!available) byId("pair").hidden = true;
  other = byId("pair").hidden ? null : reports.get(peer.value);
  byId("compare").hidden = !!other || !available;
  byId("series").hidden = !other;
  if (other) {
    [strategy, peer].forEach((select, i) => {
      const name = select.selectedOptions[0].textContent.split(" (")[0];
      byId("series").children[i].textContent = name;
      byId("comparison").tHead.rows[0].cells[i+1].textContent = name;
    });
  }
}

function update() {
  info = reports.get(strategy.value);
  updateComparison();
  byId("symbol").textContent = info.symbol || "—";
  byId("selected").textContent = strategy.selectedOptions[0].textContent;
  byId("settings").replaceChildren(byId("costs-" + strategy.value).content.cloneNode(true));
  byId("run-btn").disabled = !!info.invalid;
  const holdouts = info.holdouts?.length ? " Includes holdouts (" + info.holdouts.join(", ") + ")." : "";
  byId("notice").textContent = info.invalid ? "" : "This replaces the selected reports." + holdouts;
  for (const row of document.querySelectorAll("tr[data-id]")) {
    row.classList.toggle("selected", row.dataset.id === strategy.value);
    row.classList.toggle("compared", !!other && row.dataset.id === peer.value);
  }
  const rows = info.performance || [];
  byId("legend").hidden = !info.holdouts?.length;
  byId("periods").replaceChildren();
  for (const row of rows) {
    const button = document.createElement("button");
    button.value = row.Period;
    button.textContent = row.Period.replace("-", "–");
    if (row.continuous) {
      button.title = "One account from " + row.startYear + " through " + row.endYear + " · Includes holdouts";
    } else if (row.holdout) {
      button.className = "holdout";
      button.title = button.textContent + " · Holdout";
      button.setAttribute("aria-label", button.title);
    }
    button.onclick = () => showPeriod(row);
    byId("periods").append(button);
  }
  showPeriod(rows.find(row => row.Period === period?.Period) ||
    rows.findLast(row => !row.holdout && !row.continuous) || rows.at(-1));
}

byId("compare").onclick = () => {
  byId("pair").hidden = false;
  update();
  peer.focus();
};
byId("remove").onclick = () => {
  byId("pair").hidden = true;
  update();
  byId("compare").focus();
};
strategy.onchange = peer.onchange = update;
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
