"use strict";

const variableGroups = document.getElementById("variableGroups");
const variableErrorSummary = document.getElementById("variableErrorSummary");
const presetSelect = document.getElementById("presetSelect");
let registry = [];

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function loadVariables() {
  const response = await fetch("/api/variables");
  if (!response.ok) throw new Error(`Could not load variables: ${response.status}`);
  const payload = await response.json();
  registry = payload.variables;
  renderVariables();
}

function renderVariables() {
  const groups = {};
  registry.forEach(variable => {
    const group = variable.group || "User";
    if (!groups[group]) groups[group] = [];
    groups[group].push(variable);
  });

  variableGroups.innerHTML = "";
  Object.entries(groups).forEach(([groupName, variables]) => {
    const section = document.createElement("section");
    section.className = "variable-group";
    section.innerHTML = `<h3>${escapeHtml(groupName)}</h3>`;
    variables.forEach(variable => section.appendChild(createVariableRow(variable)));
    variableGroups.appendChild(section);
  });
}

function createVariableRow(variable) {
  const row = document.createElement("div");
  row.className = "variable-row";
  row.dataset.variableId = variable.id;
  const value = Number(variable.default);
  const isDerived = variable.mode === "DERIVED";
  row.innerHTML =
    `<div class="variable-name">
       <strong>${escapeHtml(variable.label)}</strong>
       <small>${escapeHtml(variable.symbol)} · ${escapeHtml(variable.unit || "")}</small>
     </div>
     <input class="variable-number" type="number" value="${value}"
       step="any" ${isDerived && !variable.override ? "disabled" : ""}>
     <input class="variable-range" type="range"
       min="${variable.soft_min}" max="${variable.soft_max}" value="${value}" step="any"
       ${isDerived && !variable.override ? "disabled" : ""}>
     <button class="reset-variable" type="button">Reset</button>
     <div class="variable-mode-row">
       <select class="variable-mode">
         ${["CONSTANT","FUNCTION_OF_TIME","FUNCTION_OF_STATE/OTHER_VARIABLES","DERIVED","DIFFERENTIAL"].map(mode =>
           `<option value="${mode}" ${mode === variable.mode ? "selected" : ""}>${mode.replaceAll("_"," ")}</option>`
         ).join("")}
       </select>
       <input class="variable-expression" type="text"
         placeholder="Expression, for example 5*sin(t)"
         value="${escapeHtml(variable.expression || "")}"
         ${variable.mode === "CONSTANT" ? "hidden" : ""}>
       ${isDerived ? `<label><input class="derived-override" type="checkbox" ${variable.override ? "checked" : ""}> Override</label>` : ""}
     </div>
     <div class="variable-error"></div>`;

  const numberInput = row.querySelector(".variable-number");
  const rangeInput = row.querySelector(".variable-range");
  const resetButton = row.querySelector(".reset-variable");
  const modeSelect = row.querySelector(".variable-mode");
  const expressionInput = row.querySelector(".variable-expression");
  const overrideInput = row.querySelector(".derived-override");

  rangeInput.addEventListener("input", () => {
    numberInput.value = rangeInput.value;
    setVariableValue(variable, Number(rangeInput.value));
  });
  numberInput.addEventListener("change", () => {
    rangeInput.value = numberInput.value;
    setVariableValue(variable, Number(numberInput.value));
  });
  resetButton.addEventListener("click", () => {
    numberInput.value = variable.default;
    rangeInput.value = variable.default;
    setVariableValue(variable, Number(variable.default));
  });
  modeSelect.addEventListener("change", () => {
    const mode = modeSelect.value;
    expressionInput.hidden = mode === "CONSTANT";
    setVariableMode(variable, mode, expressionInput.value);
  });
  expressionInput.addEventListener("change", () =>
    setVariableMode(variable, modeSelect.value, expressionInput.value)
  );
  if (overrideInput) {
    overrideInput.addEventListener("change", () => {
      variable.override = overrideInput.checked;
      numberInput.disabled = !(overrideInput.checked);
      rangeInput.disabled = !(overrideInput.checked);
    });
  }
  return row;
}

async function setVariableValue(variable, value) {
  const currentSocket = window.gliderSocket;
  if (currentSocket && currentSocket.readyState === WebSocket.OPEN) {
    currentSocket.send(JSON.stringify({
      command: "set_variable",
      id: variable.id,
      value,
    }));
  } else {
    showVariableError(variable.id, ["Simulation WebSocket is not connected."]);
  }
}

async function setVariableMode(variable, mode, expression) {
  const currentSocket = window.gliderSocket;
  if (currentSocket && currentSocket.readyState === WebSocket.OPEN) {
    currentSocket.send(JSON.stringify({
      command: "set_variable_mode",
      id: variable.id,
      mode,
      expression,
      pieces: variable.pieces || [],
    }));
  }
}

function showVariableError(id, errors) {
  const row = document.querySelector(`[data-variable-id="${CSS.escape(id)}"]`);
  if (row) row.querySelector(".variable-error").textContent = errors.join(" ");
  variableErrorSummary.hidden = false;
  variableErrorSummary.textContent = `${id}: ${errors.join(" ")}`;
}

async function loadPresets() {
  const response = await fetch("/api/presets");
  if (!response.ok) return;
  const payload = await response.json();
  payload.presets.forEach(name => {
    const option = document.createElement("option");
    option.value = name;
    option.textContent = name;
    presetSelect.appendChild(option);
  });
}

presetSelect.addEventListener("change", async () => {
  if (!presetSelect.value) return;
  const response = await fetch(`/api/presets/${encodeURIComponent(presetSelect.value)}`);
  if (!response.ok) {
    const payload = await response.json();
    showVariableError("preset", [payload.detail || "Preset could not be loaded."]);
    return;
  }
  const preset = await response.json();
  preset.variables.forEach(update => {
    const variable = registry.find(item => item.id === update.id);
    if (!variable) return;
    variable.default = update.default;
  });
  renderVariables();
  preset.variables.forEach(update => setVariableValue(
    registry.find(item => item.id === update.id),
    update.default
  ));
});

document.getElementById("exportSetup").addEventListener("click", async () => {
  const response = await fetch("/api/export", { method: "POST" });
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "bird_glider_setup.json";
  anchor.click();
  URL.revokeObjectURL(url);
});

document.getElementById("importSetup").addEventListener("change", async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    const setup = JSON.parse(await file.text());
    const response = await fetch("/api/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ variables: setup.variables }),
    });
    const payload = await response.json();
    if (!response.ok) {
      showVariableError("import", Array.isArray(payload.detail) ? payload.detail : [payload.detail || "Import failed."]);
      return;
    }
    registry = payload.variables;
    renderVariables();
  } catch (error) {
    showVariableError("import", [error.message]);
  }
});

document.getElementById("addVariable").addEventListener("click", async () => {
  const name = window.prompt("Variable name:");
  if (!name) return;
  const symbol = window.prompt("Variable symbol:", name);
  if (!symbol) return;
  const id = name.trim().toLowerCase().replace(/[^a-z0-9]+/g, "_");
  const entry = {
    id,
    symbol,
    label: name,
    unit: "",
    default: 0,
    soft_min: -100,
    soft_max: 100,
    mode: "FUNCTION_OF_TIME",
    expression: "0",
    pieces: [],
    action: "is_used_only_in_my_own_expressions",
  };
  const socket = window.gliderSocket;
  if (socket && socket.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify({ command: "add_variable", variable: entry }));
  } else {
    showVariableError(id, ["Simulation WebSocket is not connected."]);
  }
});

document.querySelectorAll(".tab").forEach(tab => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach(item => item.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach(item => item.classList.remove("active"));
    tab.classList.add("active");
    document.getElementById(tab.dataset.tab).classList.add("active");
  });
});

const chartHistory = {
  labels: [],
  altitude: [],
  speed: [],
  glide: [],
  energy: [],
  alpha: [],
};
const chartInstances = {};

function createChart(canvasId, label, color) {
  const canvas = document.getElementById(canvasId);
  if (window.Chart) {
    chartInstances[canvasId] = new Chart(canvas, {
      type: "line",
      data: {
        labels: chartHistory.labels,
        datasets: [{ label, data: [], borderColor: color, backgroundColor: color + "22", pointRadius: 0, tension: 0.2 }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        scales: {
          x: { ticks: { color: "#596777" }, grid: { color: "#d5dee7" } },
          y: { ticks: { color: "#596777" }, grid: { color: "#d5dee7" } },
        },
        plugins: { legend: { labels: { color: "#1f1f1f" } } },
      },
    });
  }
}

function updateChart(canvasId, values) {
  const chart = chartInstances[canvasId];
  if (!chart) return;
  chart.data.labels = chartHistory.labels.slice();
  chart.data.datasets[0].data = values.slice();
  chart.update("none");
}

function createTelemetryOverviewChart() {
  const canvas = document.getElementById("telemetryOverviewChart");
  if (!window.Chart) return;
  chartInstances.telemetryOverview = new Chart(canvas, {
    type: "line",
    data: {
      labels: chartHistory.labels,
      datasets: [
        {
          label: "Altitude (m)",
          data: chartHistory.altitude,
          borderColor: "#316da5",
          backgroundColor: "#316da522",
          pointRadius: 0,
          borderWidth: 2,
          tension: 0.15,
          yAxisID: "y",
        },
        {
          label: "Airspeed (m/s)",
          data: chartHistory.speed,
          borderColor: "#397c55",
          backgroundColor: "#397c5522",
          pointRadius: 0,
          borderWidth: 2,
          tension: 0.15,
          yAxisID: "y1",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { intersect: false, mode: "index" },
      scales: {
        x: {
          ticks: { color: "#596777", maxTicksLimit: 5 },
          grid: { color: "#d5dee7" },
        },
        y: {
          position: "left",
          ticks: { color: "#316da5", maxTicksLimit: 4 },
          grid: { color: "#d5dee7" },
        },
        y1: {
          position: "right",
          ticks: { color: "#397c55", maxTicksLimit: 4 },
          grid: { drawOnChartArea: false },
        },
      },
      plugins: {
        legend: {
          position: "bottom",
          labels: { color: "#1f1f1f", boxWidth: 12, padding: 8, font: { size: 10 } },
        },
      },
    },
  });
}

createTelemetryOverviewChart();

createChart("altitudeChart", "Altitude (m)", "#316da5");
createChart("speedChart", "Airspeed (m/s)", "#397c55");
createChart("glideChart", "Glide ratio", "#a86c31");
createChart("energyChart", "Energy (J)", "#74568a");
createChart("alphaChart", "Alpha (deg)", "#77713b");

window.addEventListener("gliderTelemetry", event => {
  const message = event.detail;
  chartHistory.labels.push(message.time.toFixed(2));
  chartHistory.altitude.push(message.state.h);
  chartHistory.speed.push(message.state.V);
  const sink = Math.abs(message.state.gamma) > 0
    ? -message.state.V * Math.sin(message.state.gamma)
    : 0;
  chartHistory.glide.push(sink === 0 ? 0 : message.state.V * Math.cos(message.state.gamma) / sink);
  const mass = Number(message.active_variables.mass || 4);
  const gravity = Number(message.active_variables.gravity || 9.81);
  chartHistory.energy.push(mass * gravity * message.state.h + 0.5 * mass * message.state.V ** 2);
  chartHistory.alpha.push(Number(message.active_variables.alpha || 5));
  if (chartHistory.labels.length > 300) {
    Object.keys(chartHistory).forEach(key => {
      if (Array.isArray(chartHistory[key])) chartHistory[key].shift();
    });
  }
  updateChart("altitudeChart", chartHistory.altitude);
  updateChart("speedChart", chartHistory.speed);
  updateChart("glideChart", chartHistory.glide);
  updateChart("energyChart", chartHistory.energy);
  updateChart("alphaChart", chartHistory.alpha);
  const overviewChart = chartInstances.telemetryOverview;
  if (overviewChart) {
    overviewChart.data.labels = chartHistory.labels.slice();
    overviewChart.data.datasets[0].data = chartHistory.altitude.slice();
    overviewChart.data.datasets[1].data = chartHistory.speed.slice();
    overviewChart.update("none");
  }
});

document.getElementById("generateGraphs").addEventListener("click", async () => {
  const status = document.getElementById("graphStatus");
  const gallery = document.getElementById("graphGallery");
  status.textContent = "Generating with MATLAB...";
  try {
    const response = await fetch("/api/graphs", { method: "POST" });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || "Graph generation failed.");
    gallery.innerHTML = "";
    Object.entries(payload.graphs || {}).forEach(([name, base64]) => {
      const card = document.createElement("article");
      const label = name.replace(/[_-]+/g, " ");
      card.innerHTML =
        `<h3>${escapeHtml(label)}</h3>
         <img src="data:image/png;base64,${base64}" alt="${escapeHtml(label)}">
         <button type="button" class="download-graph">Export PNG</button>`;
      card.querySelector(".download-graph").addEventListener("click", () => {
        const anchor = document.createElement("a");
        anchor.href = `data:image/png;base64,${base64}`;
        anchor.download = `${name}.png`;
        anchor.click();
      });
      gallery.appendChild(card);
    });
    status.textContent = "MATLAB graphs ready.";
  } catch (error) {
    status.textContent = "";
    showVariableError("graphs", [error.message]);
  }
});

loadVariables().catch(error => showVariableError("variables", [error.message]));
loadPresets();
