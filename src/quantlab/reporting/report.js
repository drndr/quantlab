// Sort only the table rows. The period charts keep their original order.
for (const th of document.querySelectorAll("th[data-sort]")) {
  const table = th.closest("table");
  const button = document.createElement("button");
  button.textContent = th.textContent;
  th.replaceChildren(button);
  button.onclick = () => {
    const asc = th.getAttribute("aria-sort") === "descending";
    table.querySelector("th[aria-sort]")?.removeAttribute("aria-sort");
    th.setAttribute("aria-sort", asc ? "ascending" : "descending");
    const body = table.tBodies[0];
    const cell = row => row.cells[th.cellIndex].textContent;
    const number = row => parseFloat(row.cells[th.cellIndex].dataset.value ?? cell(row).replaceAll(",", ""));
    const rows = Array.from(body.rows).sort((a, b) => {
      if (th.dataset.sort === "text") return cell(a).localeCompare(cell(b)) * (asc ? 1 : -1);
      const x = number(a), y = number(b);
      if (isNaN(x) || isNaN(y)) return Number(isNaN(x)) - Number(isNaN(y));
      return asc ? x - y : y - x;
    });
    body.append(...rows);
  };
}
