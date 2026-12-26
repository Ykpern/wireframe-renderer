const byId = id => document.getElementById(id);
let template = null;
let currentReport = null;

function summarize(report) {
  return Object.entries(report).slice(0, 12).map(([key, value]) => {
    let display;
    if (Array.isArray(value)) display = value.length + " items";
    else if (value && typeof value === "object") display = Object.keys(value).length + " fields";
    else if (typeof value === "boolean") display = value ? "Yes" : "No";
    else if (value === null) display = "N/A";
    else if (typeof value === "string" && value.length > 50) display = value.length + " characters";
    else display = String(value);
    return {label: key.replaceAll("_", " "), value: display};
  });
}

function renderReport(report) {
  currentReport = report;
  const metrics = byId("metrics");
  metrics.replaceChildren();
  for (const item of summarize(report)) {
    const card = document.createElement("div");
    card.className = "metric";
    const label = document.createElement("span");
    label.textContent = item.label;
    const value = document.createElement("strong");
    value.textContent = item.value;
    card.append(label, value);
    metrics.append(card);
  }
  byId("report").textContent = JSON.stringify(report, null, 2);
  byId("download").disabled = false;
}

async function requestJson(path, options) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}

async function initialize() {
  try {
    const [info, sample] = await Promise.all([requestJson("/api/info"), requestJson("/api/scenario")]);
    byId("project-title").textContent = info.title;
    document.title = info.title + " — Scenario workbench";
    template = sample;
    byId("scenario-editor").value = JSON.stringify(sample, null, 2);
    byId("connection-state").textContent = "Local service ready";
  } catch (error) {
    byId("connection-state").textContent = "Connection unavailable";
    byId("run-status").textContent = error.message;
  }
}

async function runScenario() {
  const button = byId("run");
  button.disabled = true;
  byId("run-status").textContent = "Running…";
  try {
    const data = JSON.parse(byId("scenario-editor").value);
    const result = await requestJson("/api/run", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(data)
    });
    renderReport(result.report);
    byId("run-status").textContent = "Completed";
  } catch (error) {
    byId("run-status").textContent = error.message;
  } finally {
    button.disabled = false;
  }
}

byId("run").addEventListener("click", runScenario);
byId("reset").addEventListener("click", () => {
  if (template) byId("scenario-editor").value = JSON.stringify(template, null, 2);
});
byId("download").addEventListener("click", () => {
  if (!currentReport) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(currentReport, null, 2)], {type: "application/json"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "scenario-report.json";
  link.click();
  URL.revokeObjectURL(url);
});
initialize();
