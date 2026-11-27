"""FastAPI and WebSocket server for the Biomimetic Bird Glider Simulator."""

from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from copy import deepcopy
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, Response, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import matlab
import matlab.engine

from app.matlab_bridge import MatlabBridge, MatlabBridgeError
from app.validators import (
    RegistryValidationError,
    load_registry,
    topological_order,
    validate_expression,
    validate_value,
)


PROJECT_DIR = Path(__file__).resolve().parent.parent
SETUP_PATH = PROJECT_DIR / "variables.json"


class VariableUpdate(BaseModel):
    id: str
    value: float


class VariableModeUpdate(BaseModel):
    id: str
    mode: str
    expression: str | None = None
    pieces: list[dict[str, str]] = Field(default_factory=list)


class AddedVariable(BaseModel):
    id: str
    symbol: str
    label: str
    unit: str = ""
    default: float = 0.0
    soft_min: float = -1e6
    soft_max: float = 1e6
    mode: str = "CONSTANT"
    expression: str | None = None
    pieces: list[dict[str, str]] = Field(default_factory=list)
    action: str = "is_used_only_in_my_own_expressions"


class ImportSetup(BaseModel):
    variables: list[dict[str, Any]]


registry_lock = asyncio.Lock()
registry = load_registry(SETUP_PATH)
active_registry = deepcopy(registry)
speed_multiplier = 1.0
controller_enabled = True
simulation_status = "paused"


def variable_by_id(variable_id: str) -> dict[str, Any]:
    for variable in active_registry:
        if variable["id"] == variable_id:
            return variable
    raise KeyError(variable_id)


def matlab_number(value: Any) -> float:
    if isinstance(value, list):
        value = value[-1] if value else 0.0
    if hasattr(value, "_data"):
        value = value._data
    return float(value)


def matlab_scalar(value: Any) -> float:
    if hasattr(value, "_data"):
        return float(value._data)
    if isinstance(value, (list, tuple)):
        if not value:
            return 0.0
        return float(value[0])
    return float(value)


def add_variable_errors(entry: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    try:
        validate_expression(entry["expression"], active_registry + [entry]) if entry.get("expression") else None
    except RegistryValidationError as exc:
        errors.append(str(exc))
    if entry["id"] in {item["id"] for item in active_registry}:
        errors.append(f"Variable id '{entry['id']} already exists.")
    if entry["symbol"] in {item["symbol"] for item in active_registry}:
        errors.append(f"Variable symbol '{entry['symbol']} already exists.")
    return errors


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        MatlabBridge.start()
    except MatlabBridgeError as exc:
        app.state.matlab_error = str(exc)
    else:
        app.state.matlab_error = None
    yield
    MatlabBridge.shutdown()


app = FastAPI(
    title="Biomimetic Bird Glider Simulator",
    lifespan=lifespan,
)

app.mount(
    "/static",
    StaticFiles(directory=str(PROJECT_DIR / "static"), check_dir=True),
    name="static",
)


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(PROJECT_DIR / "static" / "index.html")


@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "matlab_error": getattr(app.state, "matlab_error", None),
        "simulation_status": simulation_status,
        "controller_enabled": controller_enabled,
        "speed": speed_multiplier,
    }


@app.get("/api/variables")
async def get_variables() -> dict[str, Any]:
    return {"variables": active_registry}


@app.post("/api/variables")
async def add_variable(payload: AddedVariable) -> dict[str, Any]:
    entry = payload.model_dump()
    required_modes = {"CONSTANT", "FUNCTION_OF_TIME", "FUNCTION_OF_STATE/OTHER_VARIABLES", "DERIVED", "DIFFERENTIAL"}
    if entry["mode"] not in required_modes:
        raise HTTPException(status_code=422, detail=f"Unsupported mode: {entry['mode']}")
    errors = add_variable_errors(entry)
    if errors:
        raise HTTPException(status_code=422, detail=errors)
    entry.setdefault("group", "User")
    entry.setdefault("override", False)
    active_registry.append(entry)
    try:
        topological_order(active_registry)
    except RegistryValidationError as exc:
        active_registry.pop()
        raise HTTPException(status_code=422, detail=str(exc))
    return {"variable": entry}


@app.get("/api/presets")
async def presets() -> dict[str, Any]:
    preset_dir = PROJECT_DIR / "presets"
    if not preset_dir.exists():
        return {"presets": ["Albatross-like", "Falcon-like", "Training glider"]}
    names = [path.stem for path in preset_dir.glob("*.json")]
    return {"presets": names}


@app.get("/api/presets/{name}")
async def get_preset(name: str) -> dict[str, Any]:
    preset_dir = PROJECT_DIR / "presets"
    preset_path = preset_dir / f"{name}.json"
    if not preset_path.exists():
        raise HTTPException(status_code=404, detail=f"Preset '{name}' was not found.")
    try:
        preset = json.loads(preset_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail=f"Preset JSON is invalid: {exc}")
    if "variables" not in preset:
        raise HTTPException(status_code=422, detail="Preset must contain a variables array.")
    return preset


@app.post("/api/export")
async def export_setup() -> JSONResponse:
    return JSONResponse(
        content={
            "controller_enabled": controller_enabled,
            "speed": speed_multiplier,
            "variables": active_registry,
        },
        headers={"Content-Disposition": 'attachment; filename="bird_glider_setup.json"'},
    )


@app.post("/api/import")
async def import_setup(payload: ImportSetup) -> dict[str, Any]:
    global active_registry
    try:
        if not isinstance(payload.variables, list):
            raise RegistryValidationError("variables must be a JSON array.")
        candidate = deepcopy(payload.variables)
        ids = {item["id"] for item in candidate}
        symbols = {item["symbol"] for item in candidate}
        if len(ids) != len(candidate) or len(symbols) != len(candidate):
            raise RegistryValidationError("Duplicate variable id or symbol.")
        for item in candidate:
            required = {"id", "symbol", "label", "unit", "default", "soft_min", "soft_max", "group", "mode"}
            missing = required - item.keys()
            if missing:
                raise RegistryValidationError(f"Missing fields: {', '.join(sorted(missing))}")
            if item["mode"] in {"FUNCTION_OF_TIME", "FUNCTION_OF_STATE/OTHER_VARIABLES", "DERIVED"}:
                validate_expression(item.get("expression", ""), candidate)
        topological_order(candidate)
        active_registry = candidate
    except (KeyError, RegistryValidationError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"variables": active_registry}


@app.post("/api/graphs")
async def graphs() -> dict[str, Any]:
    if getattr(app.state, "matlab_error", None):
        raise HTTPException(status_code=503, detail=app.state.matlab_error)
    try:
        result = MatlabBridge.call("make_graphs")
    except MatlabBridgeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MATLAB graph generation failed: {exc}")
    return {"graphs": result}


@app.websocket("/ws/simulate")
async def websocket_simulate(websocket: WebSocket) -> None:
    await websocket.accept()
    global speed_multiplier, controller_enabled, simulation_status

    state = None
    ghost_state = None
    time = 0.0
    running = False

    async def receiver() -> None:
        nonlocal state, ghost_state, time, running
        while True:
            command = await websocket.receive_json()
            action = command.get("command")
            try:
                if action == "start":
                    running = True
                    simulation_status = "running"
                    state = None
                    ghost_state = None
                    time = 0.0
                    await websocket.send_json({"event": "status", "status": simulation_status})
                elif action == "pause":
                    running = False
                    simulation_status = "paused"
                    await websocket.send_json({"event": "status", "status": simulation_status})
                elif action == "resume":
                    running = True
                    simulation_status = "running"
                    await websocket.send_json({"event": "status", "status": simulation_status})
                elif action == "reset":
                    state = None
                    ghost_state = None
                    time = 0.0
                    simulation_status = "paused"
                    running = False
                    await websocket.send_json({"event": "status", "status": simulation_status})
                elif action == "set_variable":
                    variable_id = command["id"]
                    value = float(command["value"])
                    variable = variable_by_id(variable_id)
                    errors = validate_value(variable, value)
                    if errors:
                        await websocket.send_json({"event": "error", "id": variable_id, "errors": errors})
                    else:
                        variable["default"] = value
                        await websocket.send_json({
                            "event": "variable_changed",
                            "id": variable_id,
                            "value": value,
                            "errors": [],
                            "history_marker": True,
                        })
                elif action == "set_variable_mode":
                    variable_id = command["id"]
                    variable = variable_by_id(variable_id)
                    mode = command["mode"]
                    expression = command.get("expression")
                    allowed_modes = {"CONSTANT", "FUNCTION_OF_TIME", "FUNCTION_OF_STATE/OTHER_VARIABLES", "DERIVED", "DIFFERENTIAL"}
                    if mode not in allowed_modes:
                        await websocket.send_json({"event": "error", "id": variable_id, "errors": [f"Unsupported mode: {mode}"]})
                    else:
                        if expression:
                            validate_expression(expression, active_registry)
                        variable["mode"] = mode
                        variable["expression"] = expression
                        variable["pieces"] = command.get("pieces", [])
                        await websocket.send_json({"event": "mode_changed", "id": variable_id, "mode": mode})
                elif action == "add_variable":
                    payload = AddedVariable(**command["variable"])
                    entry = payload.model_dump()
                    entry["group"] = "User"
                    errors = add_variable_errors(entry)
                    if errors:
                        await websocket.send_json({"event": "error", "id": entry["id"], "errors": errors})
                    else:
                        active_registry.append(entry)
                        await websocket.send_json({"event": "variable_added", "variable": entry})
                elif action == "speed":
                    speed_multiplier = max(0.5, min(10.0, float(command["value"])))
                    await websocket.send_json({"event": "speed", "value": speed_multiplier})
                elif action == "controller":
                    controller_enabled = bool(command["enabled"])
                    await websocket.send_json({"event": "controller", "enabled": controller_enabled})
                else:
                    await websocket.send_json({"event": "error", "errors": [f"Unknown command: {action}"]})
            except RegistryValidationError as exc:
                await websocket.send_json({"event": "error", "id": command.get("id"), "errors": [str(exc)]})

    async def telemetry() -> None:
        nonlocal state, ghost_state, time, running
        while True:
            await asyncio.sleep(0.05 / max(speed_multiplier, 0.5))
            if not running:
                continue
            if getattr(app.state, "matlab_error", None):
                await websocket.send_json({"event": "error", "errors": [app.state.matlab_error]})
                running = False
                simulation_status = "error"
                continue

            try:
                if state is None:
                    state = matlab.double([
                        variable_by_id("starting_x")["default"],
                        variable_by_id("h0")["default"],
                        variable_by_id("V0")["default"],
                        float(variable_by_id("gamma0")["default"]) * float(variable_by_id("degree_to_radian")["default"]),
                    ])
                    ghost_state = matlab.double([
                        variable_by_id("starting_x")["default"],
                        variable_by_id("h0")["default"],
                        variable_by_id("V0")["default"],
                        float(variable_by_id("gamma0")["default"]) * float(variable_by_id("degree_to_radian")["default"]),
                    ])
                    time = 0.0

                overrides = {
                    variable["id"]: variable["default"]
                    for variable in active_registry
                    if variable["mode"] == "CONSTANT"
                }
                result = MatlabBridge.call(
                    "step_simulation",
                    matlab.double(time),
                    state,
                    overrides,
                )
                time = matlab_scalar(result["time_final"])
                final_state = result["state_final"]
                if hasattr(final_state, "_data"):
                    state_values = list(final_state._data)
                else:
                    state_values = list(final_state)
                state = matlab.double([float(value) for value in state_values])
                x, h, velocity, gamma = map(float, state_values)

                ghost_overrides = dict(overrides)
                ghost_overrides["alpha"] = float(variable_by_id("alpha")["default"])
                ghost_result = MatlabBridge.call(
                    "step_simulation",
                    matlab.double(time),
                    ghost_state,
                    ghost_overrides,
                )
                ghost_final = ghost_result["state_final"]
                if hasattr(ghost_final, "_data"):
                    ghost_values = list(ghost_final._data)
                else:
                    ghost_values = list(ghost_final)
                ghost_state = matlab.double([float(value) for value in ghost_values])
                ghost_x, ghost_h, ghost_v, ghost_gamma = map(float, ghost_values)

                if h <= float(variable_by_id("ground_height")["default"]):
                    running = False
                    simulation_status = "landed"
                    await websocket.send_json({
                        "event": "landed",
                        "time": time,
                        "range": x,
                        "altitude": h,
                    })
                else:
                    await websocket.send_json({
                        "event": "telemetry",
                        "time": time,
                        "state": {
                            "x": x,
                            "h": h,
                            "V": velocity,
                            "gamma": gamma,
                        },
                        "ghost_state": {
                            "x": ghost_x,
                            "h": ghost_h,
                            "V": ghost_v,
                            "gamma": ghost_gamma,
                        },
                        "active_variables": overrides,
                        "controller": {"enabled": controller_enabled},
                        "speed": speed_multiplier,
                    })
            except MatlabBridgeError as exc:
                running = False
                simulation_status = "error"
                await websocket.send_json({"event": "error", "errors": [str(exc)]})

    receive_task = asyncio.create_task(receiver())
    telemetry_task = asyncio.create_task(telemetry())
    try:
        await asyncio.gather(receive_task, telemetry_task)
    except WebSocketDisconnect:
        receive_task.cancel()
        telemetry_task.cancel()
    except asyncio.CancelledError:
        receive_task.cancel()
        telemetry_task.cancel()
