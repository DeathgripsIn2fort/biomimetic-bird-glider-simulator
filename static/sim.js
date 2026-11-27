"use strict";

const canvas = document.getElementById("gliderCanvas");
const context = canvas.getContext("2d");
const miniMap = document.getElementById("miniMap");
const miniContext = miniMap.getContext("2d");

const startButton = document.getElementById("startBtn");
const pauseButton = document.getElementById("pauseBtn");
const resetButton = document.getElementById("resetBtn");
const speedSelect = document.getElementById("speedSelect");
const errorBanner = document.getElementById("errorBanner");

let socket = null;
let controlledTrail = [];
let ghostTrail = [];
let currentState = { x: 0, h: 500, V: 14, gamma: -0.05236 };
let ghostState = { x: 0, h: 500, V: 14, gamma: -0.05236 };
let activeVariables = {};
let cameraX = 0;
let cameraH = 500;
let scalePixelsPerMeter = 1.2;

function resizeCanvases() {
  const rect = canvas.getBoundingClientRect();
  const deviceScale = window.devicePixelRatio || 1;
  canvas.width = Math.max(1, rect.width * deviceScale);
  canvas.height = Math.max(1, rect.height * deviceScale);
  context.setTransform(deviceScale, 0, 0, deviceScale, 0, 0);

  const miniRect = miniMap.getBoundingClientRect();
  miniMap.width = Math.max(1, miniRect.width * deviceScale);
  miniMap.height = Math.max(1, miniRect.height * deviceScale);
  miniContext.setTransform(deviceScale, 0, 0, deviceScale, 0, 0);
  draw();
}

function toCanvasX(worldX) {
  return canvas.clientWidth * 0.28 + (worldX - cameraX) * scalePixelsPerMeter;
}

function verticalScalePixelsPerMeter() {
  return canvas.clientHeight * 0.7 / Math.max(500, cameraH);
}

function toCanvasY(worldH) {
  return canvas.clientHeight * 0.82 - worldH * verticalScalePixelsPerMeter();
}

function drawArrow(x, y, dx, dy, color, label) {
  const length = Math.hypot(dx, dy);
  if (length < 0.001) return;
  const angle = Math.atan2(dy, dx);
  context.save();
  context.strokeStyle = color;
  context.fillStyle = color;
  context.lineWidth = 2;
  context.beginPath();
  context.moveTo(x, y);
  context.lineTo(x + dx, y + dy);
  context.stroke();
  context.beginPath();
  context.moveTo(x + dx, y + dy);
  context.lineTo(x + dx - 9 * Math.cos(angle - 0.45), y + dy - 9 * Math.sin(angle - 0.45));
  context.lineTo(x + dx - 9 * Math.cos(angle + 0.45), y + dy - 9 * Math.sin(angle + 0.45));
  context.closePath();
  context.fill();
  context.font = "12px Segoe UI";
  context.fillText(label, x + dx + 5, y + dy - 5);
  context.restore();
}

function drawGrid() {
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  context.clearRect(0, 0, width, height);
  context.fillStyle = "#edf4f8";
  context.fillRect(0, 0, width, height);

  const targetMeterWidth = 100;
  const gridWorld = scalePixelsPerMeter > 0.8 ? 100 : 500;
  context.strokeStyle = "#c2d1df";
  context.lineWidth = 1;
  context.font = "11px Tahoma";
  context.fillStyle = "#60758a";

  const leftWorld = cameraX - width * 0.28 / scalePixelsPerMeter;
  const rightWorld = cameraX + width * 0.72 / scalePixelsPerMeter;
  for (let x = Math.floor(leftWorld / gridWorld) * gridWorld; x <= rightWorld; x += gridWorld) {
    const px = toCanvasX(x);
    context.beginPath();
    context.moveTo(px, 0);
    context.lineTo(px, height);
    context.stroke();
    context.fillText(`${Math.round(x)} m`, px + 3, height - 18);
  }

  const groundY = toCanvasY(0);
  const verticalScale = verticalScalePixelsPerMeter();
  const maxVisibleAltitude = canvas.clientHeight * 0.82 / verticalScale;
  for (let h = 0; h <= maxVisibleAltitude; h += 100) {
    const py = toCanvasY(h);
    if (py < 0 || py > height) continue;
    context.beginPath();
    context.moveTo(0, py);
    context.lineTo(width, py);
    context.stroke();
    context.fillText(`${h} m`, 8, py - 4);
  }

  context.fillStyle = "#9db79f";
  context.fillRect(0, groundY, width, height - groundY);
  context.strokeStyle = "#557c60";
  context.lineWidth = 2;
  context.beginPath();
  context.moveTo(0, groundY);
  context.lineTo(width, groundY);
  context.stroke();

  drawScaleBar();
}

function drawScaleBar() {
  const worldLength = 100;
  const pixelLength = worldLength * scalePixelsPerMeter;
  const y = canvas.clientHeight - 38;
  const x = canvas.clientWidth - pixelLength - 20;
  context.strokeStyle = "#263d50";
  context.fillStyle = "#263d50";
  context.lineWidth = 2;
  context.beginPath();
  context.moveTo(x, y);
  context.lineTo(x + pixelLength, y);
  context.stroke();
  context.beginPath();
  context.moveTo(x, y - 5);
  context.lineTo(x, y + 5);
  context.moveTo(x + pixelLength, y - 5);
  context.lineTo(x + pixelLength, y + 5);
  context.stroke();
  context.font = "12px Tahoma";
  context.fillText(`${worldLength} m`, x + pixelLength * 0.5 - 18, y - 8);
}

function drawWindField() {
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const wx = Number(activeVariables.Wx || 0);
  const wh = Number(activeVariables.Wh || 0);
  context.lineWidth = 1;
  context.fillStyle = "#6f91aa";
  context.strokeStyle = "rgba(111,145,170,0.55)";
  for (let px = 40; px < width; px += 90) {
    for (let py = 40; py < height - 90; py += 75) {
      const dx = wx * 2.2;
      const dy = -wh * 2.2;
      drawArrow(px, py, dx, dy, "rgba(111,145,170,0.55)", "");
    }
  }

  const thermalX = 700;
  const screenThermalX = toCanvasX(thermalX);
  const topY = toCanvasY(700);
  const groundY = toCanvasY(0);
  const gradient = context.createLinearGradient(0, groundY, 0, topY);
  gradient.addColorStop(0, "rgba(196,139,75,0)");
  gradient.addColorStop(0.5, "rgba(196,139,75,0.16)");
  gradient.addColorStop(1, "rgba(196,139,75,0.02)");
  context.fillStyle = gradient;
  context.beginPath();
  context.moveTo(screenThermalX - 35, groundY);
  context.lineTo(screenThermalX - 18, topY);
  context.lineTo(screenThermalX + 18, topY);
  context.lineTo(screenThermalX + 35, groundY);
  context.closePath();
  context.fill();
}

function drawTrail(trail, color, width) {
  if (trail.length < 2) return;
  context.strokeStyle = color;
  context.lineWidth = width;
  context.beginPath();
  for (let i = 0; i < trail.length; i += 1) {
    const px = toCanvasX(trail[i].x);
    const py = toCanvasY(trail[i].h);
    if (i === 0) context.moveTo(px, py);
    else context.lineTo(px, py);
  }
  context.stroke();
}

function drawBird(state, ghost) {
  const px = toCanvasX(state.x);
  const py = toCanvasY(state.h);
  const alpha = Number(activeVariables.alpha || 5) * Math.PI / 180;
  context.save();
  context.translate(px, py);
  context.rotate(-state.gamma);
  context.globalAlpha = ghost ? 0.45 : 1;
  context.strokeStyle = ghost ? "#a86c31" : "#316da5";
  context.fillStyle = ghost ? "rgba(168,108,49,0.18)" : "rgba(49,109,165,0.18)";
  context.lineWidth = ghost ? 2 : 3;
  context.beginPath();
  context.moveTo(-24, 0);
  context.lineTo(-8, -5);
  context.lineTo(22, 0);
  context.lineTo(-8, 5);
  context.closePath();
  context.fill();
  context.stroke();

  if (!ghost) {
    context.save();
    context.rotate(-alpha);
    context.beginPath();
    context.moveTo(-5, 0);
    context.lineTo(-42, -13);
    context.lineTo(-4, 3);
    context.closePath();
    context.fillStyle = "rgba(49,109,165,0.38)";
    context.fill();
    context.stroke();
    context.restore();
  }
  context.restore();
}

function drawForces() {
  const px = toCanvasX(currentState.x);
  const py = toCanvasY(currentState.h);
  drawArrow(px, py, 0, -42, "#397c55", "Lift");
  drawArrow(px, py, -34, 14, "#9d3c3c", "Drag");
  drawArrow(px, py, 0, 38, "#77713b", "Weight");
  const windX = Number(activeVariables.Wx || 0) * 2;
  const windY = -Number(activeVariables.Wh || 0) * 2;
  drawArrow(px, py, windX, windY, "#6f91aa", "Wind");
}

function drawFlightOverlay() {
  const width = 228;
  const x = canvas.clientWidth - width - 12;
  const y = 12;
  const height = 68;
  context.fillStyle = "rgba(255,255,255,0.92)";
  context.fillRect(x, y, width, height);
  context.strokeStyle = "#7f9db8";
  context.lineWidth = 1;
  context.strokeRect(x + 0.5, y + 0.5, width - 1, height - 1);
  context.fillStyle = "#164a7b";
  context.font = "bold 12px Tahoma";
  context.fillText("FLIGHT DISPLAY", x + 8, y + 16);
  context.fillStyle = "#263d50";
  context.font = "11px Tahoma";
  context.fillText(
    `Range ${currentState.x.toFixed(1)} m   Alt ${currentState.h.toFixed(1)} m`,
    x + 8,
    y + 34,
  );
  context.fillText(`Airspeed ${currentState.V.toFixed(2)} m/s`, x + 8, y + 50);
  context.strokeStyle = "#316da5";
  context.lineWidth = 3;
  context.beginPath();
  context.moveTo(x + 8, y + 60);
  context.lineTo(x + 26, y + 60);
  context.stroke();
  context.fillStyle = "#263d50";
  context.font = "10px Tahoma";
  context.fillText("Flight path", x + 30, y + 63);
  context.strokeStyle = "#a86c31";
  context.lineWidth = 2;
  context.beginPath();
  context.moveTo(x + 105, y + 60);
  context.lineTo(x + 123, y + 60);
  context.stroke();
  context.fillText("Reference", x + 127, y + 63);
}

function drawMiniMap() {
  const width = miniMap.clientWidth;
  const height = miniMap.clientHeight;
  miniContext.clearRect(0, 0, width, height);
  miniContext.fillStyle = "#edf4f8";
  miniContext.fillRect(0, 0, width, height);

  const all = controlledTrail.concat(ghostTrail);
  if (all.length === 0) return;
  const xs = all.map(point => point.x);
  const hs = all.map(point => point.h);
  const minX = Math.min(0, ...xs);
  const maxX = Math.max(100, ...xs);
  const minH = Math.min(0, ...hs);
  const maxH = Math.max(500, ...hs);
  const plot = (point) => ({
    x: 8 + (point.x - minX) / Math.max(1, maxX - minX) * (width - 16),
    y: height - 8 - (point.h - minH) / Math.max(1, maxH - minH) * (height - 16),
  });

  const drawMiniTrail = (trail, color) => {
    if (trail.length < 2) return;
    miniContext.strokeStyle = color;
    miniContext.lineWidth = 2;
    miniContext.beginPath();
    trail.forEach((point, index) => {
      const p = plot(point);
      if (index === 0) miniContext.moveTo(p.x, p.y);
      else miniContext.lineTo(p.x, p.y);
    });
    miniContext.stroke();
  };

  drawMiniTrail(controlledTrail, "#316da5");
  drawMiniTrail(ghostTrail, "#a86c31");
  miniContext.fillStyle = "#557c60";
  miniContext.fillRect(0, height - 7, width, 7);
}

function draw() {
  drawGrid();
  drawWindField();
  drawTrail(controlledTrail, "#316da5", 3);
  drawTrail(ghostTrail, "#a86c31", 2);
  drawBird(currentState, false);
  drawBird(ghostState, true);
  drawForces();
  drawFlightOverlay();
  drawMiniMap();
}

function connect() {
  const protocol = location.protocol === "https:" ? "wss:" : "ws:";
  socket = new WebSocket(`${protocol}//${location.host}/ws/simulate`);

  socket.addEventListener("open", () => {
    document.getElementById("connectionDot").className = "online";
    document.getElementById("connectionText").textContent = "Connected";
  });

  socket.addEventListener("close", () => {
    document.getElementById("connectionDot").className = "error";
    document.getElementById("connectionText").textContent = "Disconnected";
  });

  socket.addEventListener("message", event => {
    const message = JSON.parse(event.data);
    if (message.event === "telemetry") {
      currentState = message.state;
      activeVariables = message.active_variables || activeVariables;
      if (controlledTrail.length === 0) {
        cameraX = currentState.x;
      }
      cameraX = Math.max(cameraX, currentState.x - 100);
      cameraH = currentState.h;
      controlledTrail.push({ x: currentState.x, h: currentState.h });
      if (controlledTrail.length > 2000) controlledTrail.shift();

      if (message.ghost_state) {
        ghostState = message.ghost_state;
        ghostTrail.push({ x: ghostState.x, h: ghostState.h });
        if (ghostTrail.length > 2000) ghostTrail.shift();
      }
      updateTelemetry(message);
      window.dispatchEvent(new CustomEvent("gliderTelemetry", { detail: message }));
      draw();
    } else if (message.event === "landed") {
      document.getElementById("stateValue").textContent = "Landed";
    } else if (message.event === "error") {
      errorBanner.hidden = false;
      errorBanner.textContent = message.errors.join(" ");
    } else if (message.event === "status") {
      document.getElementById("stateValue").textContent =
        message.status.charAt(0).toUpperCase() + message.status.slice(1);
    }
  });
}

function updateTelemetry(message) {
  document.getElementById("altitudeValue").textContent =
    `${message.state.h.toFixed(1)} m`;
  document.getElementById("speedValue").textContent =
    `${message.state.V.toFixed(2)} m/s`;
  document.getElementById("gammaValue").textContent =
    `${(message.state.gamma * 180 / Math.PI).toFixed(2)} deg`;
  document.getElementById("rangeValue").textContent =
    `${message.state.x.toFixed(1)} m`;
  document.getElementById("timeValue").textContent =
    `${message.time.toFixed(2)} s`;
}

function sendCommand(command) {
  if (socket && socket.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify(command));
  }
}

startButton.addEventListener("click", () => {
  controlledTrail = [];
  ghostTrail = [];
  sendCommand({ command: "start" });
});
pauseButton.addEventListener("click", () => sendCommand({ command: "pause" }));
resetButton.addEventListener("click", () => {
  controlledTrail = [];
  ghostTrail = [];
  sendCommand({ command: "reset" });
});
speedSelect.addEventListener("change", () =>
  sendCommand({ command: "speed", value: Number(speedSelect.value) })
);

window.addEventListener("resize", resizeCanvases);
resizeCanvases();
connect();
