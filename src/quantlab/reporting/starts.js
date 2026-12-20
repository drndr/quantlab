// Monthly account restarts, in chronological order. Keyboard and pointer share the same selection.
(() => {
  const plot = document.getElementById("start-plot");
  const rows = JSON.parse(plot.dataset.starts);
  const buttons = [...document.querySelectorAll(".start-options button")];
  const money = new Intl.NumberFormat("en-US", {style:"currency", currency:"USD"});
  const month = row => new Date(row.start + "-01T00:00Z").toLocaleDateString("en-US",
    {month:"short", year:"numeric", timeZone:"UTC"});
  const format = (key, n) => n == null ? "—" : key === "sharpe" ? n.toFixed(2) :
    key === "dd" ? n.toFixed(2) + "%" : money.format(n);
  const bars = [];
  let index;

  function inspect(i) {
    index = Math.max(0, Math.min(i, rows.length - 1));
    const row = rows[index];
    bars.forEach((bar, j) => bar.classList.toggle("selected", index === j));
    const detail = document.getElementById("start-detail");
    detail.replaceChildren();
    function item(label, value, style = "") {
      const field = document.createElement("span");
      field.append(label + " ");
      const b = document.createElement("b");
      b.textContent = value;
      b.className = style;
      field.append(b);
      detail.append(field);
    }
    item("Start", month(row), "actual");
    item("Net P&L", format("pnl", row.pnl));
    item("Sharpe", format("sharpe", row.sharpe));
    item("Max DD", format("dd", row.dd) + " / " + format("dollars", row.dollars));
    item("Min equity", format("minimum", row.minimum));
    item("", row.survived ? "Survived" : "Failed", row.survived ? "gain" : "loss");
    plot.setAttribute("aria-valuenow", index);
    plot.setAttribute("aria-valuetext", [...detail.children].map(c => c.textContent).join(", "));
  }

  function draw(button) {
    const key = button.dataset.key;
    buttons.forEach(b => b.setAttribute("aria-pressed", b === button));
    plot.setAttribute("aria-label", button.textContent + " by start month");
    plot.replaceChildren();
    bars.length = 0;
    const values = rows.map(r => r[key]).filter(Number.isFinite).sort((a,b) => a-b);
    const mid = Math.floor(values.length / 2);
    const median = values.length % 2 ? values[mid] : (values[mid-1] + values[mid]) / 2;
    const worst = values.length ? rows.findIndex(r => r[key] === values[0]) : 0;
    document.getElementById("start-median").textContent = values.length ? format(key, median) : "—";
    document.getElementById("start-worst").textContent = format(key, values[0]);
    document.getElementById("worst-month").textContent = values.length ? "· " + month(rows[worst]) : "";
    const min = Math.min(0, ...values), max = Math.max(0, ...values);
    const step = tickStep(max - min || 1);
    const low = Math.floor(min / step), high = max === min ? 1 : Math.ceil(max / step);
    const y = n => 100 * (n / step - low) / (high - low);
    for (let j = low; j <= high; j++) {
      const n = +(j * step).toFixed(4);
      const label = key === "dd" ? n + "%" : key === "sharpe" ? n :
        n.toLocaleString("en-US",{style:"currency",currency:"USD",minimumFractionDigits:0});
      gridLine(plot, y(n), label, j === 0);
    }
    rows.forEach((row, i) => {
      const n = row[key];
      const bar = document.createElement("div");
      bar.className = "start-bar";
      const rect = document.createElement("i");
      rect.style.bottom = Math.min(y(0), y(n)) + "%";
      rect.style.height = Math.abs(y(n) - y(0)) + "%";
      if (n == null) rect.hidden = true;
      if (!row.survived || (key === "dd" ? n < -20 : key !== "dollars" && n < 0))
        rect.className = "loss";
      bar.append(rect);
      plot.append(bar);
      bars.push(bar);
    });
    const ticks = Math.min(rows.length, 5);
    for (let i = 0; i < ticks; i++) {
      const t = Math.round(i * (rows.length - 1) / Math.max(1, ticks - 1));
      const tick = document.createElement("span");
      tick.className = "date";
      tick.textContent = month(rows[t]).replace(" 20", " ’");
      tick.style.left = (t + .5) * 100 / rows.length + "%";
      tick.style.transform = "translateX(" + (i === 0 ? 0 : i === ticks-1 ? -100 : -50) + "%)";
      plot.append(tick);
    }
    if (!values.length) plot.insertAdjacentHTML("beforeend", '<span class="empty">No defined values</span>');
    inspect(worst);
  }

  plot.onpointermove = plot.onpointerdown = event => {
    const bounds = plot.getBoundingClientRect();
    inspect(Math.floor((event.clientX - bounds.left) * rows.length / bounds.width));
  };
  plot.onkeydown = event => {
    const target = {ArrowLeft:index-1, ArrowDown:index-1, ArrowRight:index+1, ArrowUp:index+1,
                    Home:0, End:rows.length-1};
    if (!Object.hasOwn(target, event.key)) return;
    event.preventDefault();
    inspect(target[event.key]);
  };
  buttons.forEach(button => button.onclick = () => draw(button));
  draw(buttons[0]);
})();
