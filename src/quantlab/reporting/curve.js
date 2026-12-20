function gridLine(plot, bottom, text, zero = false) {
  const line = document.createElement("div");
  line.className = zero ? "grid zero" : "grid";
  line.style.bottom = bottom + "%";
  const tick = document.createElement("span");
  tick.textContent = text;
  line.append(tick);
  plot.append(line);
}

function showCurve(chart, points, label, holdout, second, drawdown = false) {
  if (!points?.length) {
    chart.innerHTML = '<p class="empty">No saved curve for this period. A performance run will create one.</p>';
    return;
  }
  const plot = document.createElement("div");
  plot.className = holdout ? "plot curve holdout" : "plot curve";
  chart.append(plot);
  const series = second ? [points, second] : [points];
  const valueOf = p => p[drawdown ? 2 : 1];
  const values = series.flatMap(line => line.map(valueOf));
  const min = Math.min(...values), max = Math.max(...values);
  const step = tickStep(max - min || 1);
  const low = Math.floor(min / step) * step - (max === min ? step : 0);
  const high = Math.ceil(max / step) * step;
  const y = value => 100 * (high - value) / (high - low);
  for (let i = Math.round(low / step); i <= Math.round(high / step); i++) {
    const n = +(i * step).toFixed(3);
    gridLine(plot, 100 - y(n), drawdown ? n + "%" : "$" + n.toLocaleString("en-US"), n === 0);
  }
  const start = points[0][0], span = points.at(-1)[0] - start || 1;
  const x = t => 100 * (t - start) / span;
  for (let i = 0; i <= 4; i++) {
    const label = document.createElement("span");
    label.className = "date";
    label.style.left = (i * 25) + "%";
    label.style.transform = "translateX(" + (i === 0 ? 0 : i === 4 ? -100 : -50) + "%)";
    const date = new Date((start + span * i / 4) * 1000);
    label.textContent = date.toLocaleDateString("en-US", {timeZone:"UTC", month:"short"}) +
      " ’" + date.toISOString().slice(2, 4);
    plot.append(label);
  }
  const wash = "wash-" + chart.id;
  const paths = series.map(line => line.map(p => x(p[0]).toFixed(3) + "," + y(valueOf(p)).toFixed(3)).join(" "));
  plot.insertAdjacentHTML("beforeend", `
    <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
      <defs><linearGradient id="${wash}" x1="0" x2="0" y1="0" y2="1">
        <stop stop-color="currentColor" stop-opacity=".29"/><stop offset="1" stop-color="currentColor" stop-opacity=".025"/>
      </linearGradient></defs>
      ${second || drawdown ? "" : `<polygon fill="url(#${wash})" stroke="none" points="0,100 ${paths[0]} 100,100"/>`}
      ${paths.map(path => `<polyline vector-effect="non-scaling-stroke" points="${path}"/>`).join("")}
    </svg>
    ${'<div class="guide" hidden><i></i></div>'.repeat(series.length)}<div class="tip" hidden></div>`);

  const guides = plot.querySelectorAll(".guide"), tip = plot.querySelector(".tip");
  function nearest(line, t) {
    const i = line.findIndex(point => point[0] >= t);
    if (i < 0) return line.length - 1;
    return i > 0 && t - line[i-1][0] < line[i][0] - t ? i-1 : i;
  }
  // Each line was sampled independently. Inspect real observations on a shared time axis.
  const timeline = second ? [...points, ...second].sort((a,b) => a[0]-b[0])
    .filter((p,i,all) => !i || p[0] !== all[i-1][0]) : points;
  let index = timeline.length - 1;
  function inspect(i) {
    index = i;
    const t = timeline[i][0];
    tip.hidden = false;
    tip.replaceChildren();
    series.forEach((line, j) => {
      const point = line[second ? nearest(line, t) : i];
      const [time, equity, dd, dollars] = point;
      const date = new Date(time * 1000).toISOString().slice(0, 16).replace("T", " ");
      const sample = document.createElement("div");
      sample.textContent = date + " UTC\n$" + equity.toLocaleString("en-US", {minimumFractionDigits:2}) +
        "\nDD " + dd.toFixed(2) + "%" +
        (dollars == null ? "" : " (" + dollars.toLocaleString("en-US", {style:"currency", currency:"USD"}) + ")");
      tip.append(sample);
      guides[j].hidden = false;
      guides[j].style.left = x(time) + "%";
      guides[j].firstElementChild.style.top = y(valueOf(point)) + "%";
    });
    const left = plot.clientWidth * x(t) / 100 - tip.offsetWidth / 2;
    tip.style.left = Math.min(plot.clientWidth - tip.offsetWidth, Math.max(0, left)) + "px";
    tip.style.top = y(valueOf(timeline[i])) < 40 ? plot.clientHeight - tip.offsetHeight + "px" : "4%";
    plot.setAttribute("aria-valuenow", i);
    plot.setAttribute("aria-valuetext", tip.innerText);
  }
  plot.tabIndex = 0;
  plot.setAttribute("role", "slider");
  plot.setAttribute("aria-label", (drawdown ? "Drawdown curve " : "Equity curve ") + label);
  plot.setAttribute("aria-valuemin", 0);
  plot.setAttribute("aria-valuemax", index);
  plot.setAttribute("aria-valuenow", index);
  plot.onpointerdown = plot.onpointermove = event => {
    const rect = plot.getBoundingClientRect();
    const t = start + (event.clientX - rect.left) / rect.width * span;
    inspect(nearest(timeline, t));
  };
  plot.onfocus = () => inspect(index);
  plot.onblur = () => { for (const guide of guides) guide.hidden = true; tip.hidden = true; };
  plot.onpointerleave = event => { if (event.pointerType !== "touch") plot.onblur(); };
  plot.onkeydown = event => {
    const keys = {ArrowLeft:index-1, ArrowRight:index+1, ArrowDown:index-1, ArrowUp:index+1,
                  Home:0, End:timeline.length-1};
    if (!Object.hasOwn(keys, event.key)) return;
    event.preventDefault();
    inspect(Math.max(0, Math.min(timeline.length - 1, keys[event.key])));
  };
}

function tickStep(range) {
  const unit = 10 ** Math.floor(Math.log10(range / 4));
  return [1, 2, 2.5, 5, 10].find(n => n * unit >= range / 4) * unit;
}
