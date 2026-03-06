async function fetchJson(url, opts = {}) {
  const res = await fetch(url, opts);
  if (!res.ok) {
    throw new Error(`Request failed: ${res.status}`);
  }
  return await res.json();
}

let chart;

function renderChart(rows) {
  const labels = rows.map((r) => r.date);
  const roas = rows.map((r) => r.roas);
  const spend = rows.map((r) => r.spend);

  const ctx = document.getElementById("perfChart");
  if (chart) chart.destroy();
  chart = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [
        { label: "ROAS", data: roas, borderColor: "#0f766e", yAxisID: "y" },
        { label: "Spend", data: spend, borderColor: "#c2410c", yAxisID: "y1" },
      ],
    },
    options: {
      responsive: true,
      interaction: { mode: "index", intersect: false },
      scales: {
        y: { type: "linear", position: "left" },
        y1: { type: "linear", position: "right", grid: { drawOnChartArea: false } },
      },
    },
  });
}

function renderAnnotations(batches) {
  const root = document.getElementById("annotations");
  if (!batches.length) {
    root.innerHTML = "<p>No significant annotation batches yet.</p>";
    return;
  }

  root.innerHTML = batches
    .map((b) => {
      const recs = b.recommendations.map((r) => `<li>${r}</li>`).join("");
      const changes = b.grouped_changes.map((c) => `${c.change_type} (${c.count})`).join(", ");
      return `
        <article class="annotation">
          <div class="meta">${b.start_date} to ${b.end_date} | Confidence ${(b.confidence * 100).toFixed(1)}%</div>
          <p>${b.summary}</p>
          <p><strong>Grouped changes:</strong> ${changes}</p>
          <ul>${recs}</ul>
        </article>
      `;
    })
    .join("");
}

async function refresh() {
  const [timeseries, annotations] = await Promise.all([
    fetchJson("/api/timeseries"),
    fetchJson("/api/annotations"),
  ]);
  renderChart(timeseries);
  renderAnnotations(annotations);
}

document.getElementById("syncBtn").addEventListener("click", async () => {
  await fetchJson("/api/sync/run", { method: "POST" });
  await refresh();
});

refresh().catch((err) => {
  console.error(err);
  document.getElementById("annotations").innerHTML = "<p>Could not load dashboard data.</p>";
});
