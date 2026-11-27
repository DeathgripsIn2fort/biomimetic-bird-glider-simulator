# Biomimetic Bird Glider Simulator

A FastAPI and MATLAB web application that simulates a point-mass bird-inspired
glider in the vertical plane. FastAPI serves the frontend and WebSocket data,
while numerical simulation and graphs run through the MATLAB Engine for Python.

## Requirements

- Windows
- MATLAB R2026a or another matching MATLAB release
- Python 3.13 is recommended for MATLAB Engine compatibility
- The matching `matlabengine` package for the installed MATLAB release

The current environment has been tested with MATLAB R2026a and Python 3.14,
which produces supported-version warnings because the MATLAB Engine officially
supports Python 3.9 through 3.13.

## Install

From the project directory:

```powershell
python -m pip install -r requirements.txt
```

For a different MATLAB release, install the package from that release:

```powershell
python -m pip install "C:\Program Files\MATLAB\<release>\extern\engines\python"
```

Use `-V:3.13` or another supported Python runtime if MATLAB Engine installation
reports that the active Python version is unsupported.

## Run

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Open:

- http://127.0.0.1:8001
- API health: http://127.0.0.1:8001/api/health
- WebSocket: `ws://127.0.0.1:8001/ws/simulate`

## Tests

Registry validation:

```powershell
python -m unittest discover -s tests -v
```

Python-to-MATLAB bridge:

```powershell
python test_bridge.py
```

Default physics, energy balance, and optimal glide:

```powershell
python test_physics.py
```

Cognitive controller:

```powershell
python test_controller.py
```

FastAPI WebSocket client:

```powershell
python test_websocket.py
```

Final flight scenarios:

```powershell
python test_scenarios.py
```

## Features

- Live 2D side-view canvas with camera following, grid, scale, mini-map,
  controlled and ghost trajectories, force arrows, wind arrows, and thermals
- Variable registry loaded from `variables.json`
- Sliders and number inputs for all variables
- Constant, time-function, state-function, derived, and differential modes
- Whitelisted expressions and circular dependency detection
- Named presets, JSON setup export/import, and live variable history markers
- Live Chart.js altitude, speed, glide-ratio, energy, and alpha charts
- MATLAB-generated PNG gallery for trajectory, L/D, energy, phase portrait,
  Hessian contour, and wind field
- Theory tab describing derivative, integral, ODE, optimization, Hessian,
  vector-field, and PID calculus

## MATLAB Troubleshooting

If MATLAB Engine import fails:

1. Confirm MATLAB is installed and can run from:
   `C:\Program Files\MATLAB\R2026a\bin\matlab.exe`
2. Install the Engine package from the matching MATLAB release.
3. Use a supported Python 3.9-3.13 runtime for fully supported operation.
4. Re-run `python test_bridge.py`.

Do not install a second numerical solver: the application expects MATLAB Engine
for every simulation and graph operation.

## Current limitations

- The controller convergence test reaches an absolute error of `0.3125 deg`
  and remains unresolved while anti-windup is active. It is reported by
  `test_controller.py` and has not been hidden or relaxed.
- Expression mode changes are validated by the backend, but not every
  state/function expression is yet evaluated dynamically in the live ODE.
- Named preset files contain overrides for selected variables; the client
  applies those values immediately through the WebSocket.
