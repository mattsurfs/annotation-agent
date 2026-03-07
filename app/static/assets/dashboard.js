async function fetchJson(url, opts = {}) {
  const res = await fetch(url, opts);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`Request failed (${res.status}): ${text}`);
  }
  return await res.json();
}

let perfChart;
let impactChart;

function fmtCurrency(v) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(v || 0);
}

function fmtPct(v) {
  return `${(v * 100).toFixed(1)}%`;
}

function statusLine(message) {
  document.getElementById("statusLine").textContent = message;
}

function renderKpis(timeseries, annotations) {
  const latest = timeseries[timeseries.length - 1];
  document.getElementById("kpiRoas").textContent = latest ? latest.roas.toFixed(2) : "-";
  document.getElementById("kpiSpend").textContent = latest ? fmtCurrency(latest.spend) : "-";
  document.getElementById("kpiConv").textContent = latest ? fmtPct(latest.conv_rate) : "-";
  document.getElementById("kpiAnn").textContent = String(annotations.length);
}

function renderTimeline(timeseries, annotations) {
  const labels = timeseries.map((r) => r.date);
  const roas = timeseries.map((r) => r.roas);
  const spend = timeseries.map((r) => r.spend);

  const annotationStarts = new Set(annotations.map((a) => a.start_date));
  const markerPoints = labels.map((d, idx) => (annotationStarts.has(d) ? roas[idx] : null));

  const ctx = document.getElementById("perfChart");
  if (perfChart) perfChart.destroy();
  perfChart = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "ROAS",
          data: roas,
          borderColor: "#007a6e",
          backgroundColor: "rgba(0,122,110,0.18)",
          tension: 0.25,
          yAxisID: "y",
        },
        {
          label: "Spend",
          data: spend,
          borderColor: "#c1581d",
          backgroundColor: "rgba(193,88,29,0.15)",
          tension: 0.25,
          yAxisID: "y1",
        },
        {
          label: "Annotation Start",
          type: "scatter",
          data: markerPoints,
          pointBackgroundColor: "#1e2b23",
          pointRadius: 4,
          yAxisID: "y",
          showLine: false,
        },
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

  document.getElementById("timelineMeta").textContent = `${timeseries.length} daily points | ${annotations.length} annotation windows`;
}

function renderImpact(annotations) {
  const ctx = document.getElementById("impactChart");
  if (impactChart) impactChart.destroy();

  if (!annotations.length) {
    impactChart = new Chart(ctx, {
      type: "bar",
      data: { labels: ["No impacts"], datasets: [{ label: "Delta %", data: [0] }] },
    });
    return;
  }

  const latest = annotations[0];
  const metrics = latest.impacts.slice(0, 6);
  impactChart = new Chart(ctx, {
    type: "bar",
    data: {
      labels: metrics.map((m) => m.metric_name),
      datasets: [
        {
          label: "Delta %",
          data: metrics.map((m) => m.delta_pct),
          backgroundColor: metrics.map((m) => (m.delta_pct >= 0 ? "#177d44" : "#b03026")),
        },
      ],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
    },
  });
}

function renderSyncHealth(runs, checkpoints) {
  const root = document.getElementById("syncHealth");
  if (!runs.length) {
    root.innerHTML = "<p>No syncs yet.</p>";
    return;
  }

  const runItems = runs.slice(0, 4).map((r) => {
    const cls = r.status === "success" ? "impact-pos" : "impact-neg";
    return `<div class="sync-item"><strong class="${cls}">${r.status.toUpperCase()}</strong> · ${r.source} · ${new Date(r.started_at).toLocaleString()} · rows ${r.rows_ingested}</div>`;
  });

  const cp = checkpoints.map((c) => `${c.source}: ${c.cursor || "-"}`).join("<br>");
  root.innerHTML = `${runItems.join("")}<div class="sync-item"><strong>Checkpoints</strong><br>${cp || "None"}</div>`;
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
      const roasImpact = b.impacts.find((i) => i.metric_name === "roas");
      const cls = roasImpact && roasImpact.delta_pct >= 0 ? "impact-pos" : "impact-neg";
      return `
        <article class="annotation">
          <div class="meta">${b.start_date} to ${b.end_date} | Confidence ${(b.confidence * 100).toFixed(1)}%</div>
          <p>${b.summary}</p>
          <p><strong>Grouped changes:</strong> ${changes}</p>
          <p class="${cls}"><strong>ROAS delta:</strong> ${roasImpact ? roasImpact.delta_pct.toFixed(1) : "0.0"}%</p>
          <ul>${recs}</ul>
        </article>
      `;
    })
    .join("");
}

function renderScopeSummary(rows) {
  const root = document.getElementById("scopeSummary");
  if (!rows.length) {
    root.innerHTML = "<p>No rows for this scope yet.</p>";
    return;
  }
  const body = rows
    .slice(0, 12)
    .map(
      (r) =>
        `<div class="row"><span>${r.scope_id}</span><span>${r.roas.toFixed(2)}</span><span>${fmtCurrency(
          r.spend
        )}</span><span>${fmtPct(r.conv_rate)}</span></div>`
    )
    .join("");
  root.innerHTML = `<div class="table"><div class="row"><span>ID</span><span>ROAS</span><span>Spend</span><span>Conv Rate</span></div>${body}</div>`;
}

function renderRecentChanges(rows) {
  const root = document.getElementById("recentChanges");
  if (!rows.length) {
    root.innerHTML = "<p>No recent changes for this scope.</p>";
    return;
  }
  const items = rows
    .slice(0, 12)
    .map(
      (r) =>
        `<div class="sync-item"><strong>${r.change_type}</strong><br><span class="meta">${new Date(
          r.timestamp
        ).toLocaleString()} · ${r.scope_id}</span></div>`
    )
    .join("");
  root.innerHTML = items;
}

async function refreshDrilldown() {
  const level = document.getElementById("scopeLevelSelect").value;
  const [scopes, changes] = await Promise.all([
    fetchJson(`/api/scopes/summary?scope_level=${encodeURIComponent(level)}`),
    fetchJson(`/api/changes/recent?scope_level=${encodeURIComponent(level)}`),
  ]);
  renderScopeSummary(scopes);
  renderRecentChanges(changes);
}

async function refresh() {
  const [timeseries, annotations, runs, checkpoints] = await Promise.all([
    fetchJson("/api/timeseries"),
    fetchJson("/api/annotations"),
    fetchJson("/api/sync-runs"),
    fetchJson("/api/sync-checkpoints"),
  ]);

  renderKpis(timeseries, annotations);
  renderTimeline(timeseries, annotations);
  renderImpact(annotations);
  renderSyncHealth(runs, checkpoints);
  renderAnnotations(annotations);
  await refreshDrilldown();
}

document.getElementById("syncBtn").addEventListener("click", async () => {
  const source = document.getElementById("sourceSelect").value;
  statusLine(`Running ${source} sync...`);
  try {
    const result = await fetchJson(`/api/sync/run?source=${encodeURIComponent(source)}`, { method: "POST" });
    await refresh();
    statusLine(`Sync finished: ${result.rows_ingested} rows, ${result.annotations_created} annotations.`);
  } catch (err) {
    statusLine(`Sync failed: ${err.message}`);
  }
});

document.getElementById("scopeLevelSelect").addEventListener("change", () => {
  refreshDrilldown().catch((err) => statusLine(`Drill-down refresh failed: ${err.message}`));
});

refresh()
  .then(() => statusLine("Ready."))
  .catch((err) => {
    console.error(err);
    statusLine(`Could not load dashboard data: ${err.message}`);
  });
