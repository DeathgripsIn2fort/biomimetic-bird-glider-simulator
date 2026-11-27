"""Small client test for the FastAPI WebSocket and REST health endpoint."""

import asyncio
import json
import subprocess
import sys
import urllib.request

import websockets


BASE_URL = "http://127.0.0.1:8000"
WEBSOCKET_URL = "ws://127.0.0.1:8000/ws/simulate"


def wait_for_health(timeout_seconds: float = 30.0) -> dict:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_seconds
    while loop.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE_URL}/api/health", timeout=1.0) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception:
            pass
        asyncio.run_coroutine_threadsafe(asyncio.sleep(0.25), loop).result(timeout=1.0)
    raise RuntimeError("FastAPI server did not become healthy within the timeout.")


async def run_client() -> None:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + 30.0
    health = None
    while loop.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE_URL}/api/health", timeout=1.0) as response:
                health = json.loads(response.read().decode("utf-8"))
                break
        except Exception:
            await asyncio.sleep(0.25)
    if health is None:
        raise RuntimeError("FastAPI server did not become healthy within the timeout.")

    print("Health:", json.dumps(health, sort_keys=True))

    async with websockets.connect(WEBSOCKET_URL) as websocket:
        await websocket.send(json.dumps({"command": "start"}))
        status_message = json.loads(await asyncio.wait_for(websocket.recv(), timeout=10.0))
        print("Streamed JSON:", json.dumps(status_message, sort_keys=True))

        await websocket.send(json.dumps({
            "command": "set_variable",
            "id": "alpha",
            "value": 6.0,
        }))
        variable_message = json.loads(await asyncio.wait_for(websocket.recv(), timeout=10.0))
        print("Streamed JSON:", json.dumps(variable_message, sort_keys=True))

        await websocket.send(json.dumps({"command": "speed", "value": 2.0}))
        speed_message = json.loads(await asyncio.wait_for(websocket.recv(), timeout=10.0))
        print("Streamed JSON:", json.dumps(speed_message, sort_keys=True))

        messages = []
        for _ in range(3):
            message = json.loads(await asyncio.wait_for(websocket.recv(), timeout=10.0))
            messages.append(message)
            print("Streamed JSON:", json.dumps(message, sort_keys=True))

        await websocket.send(json.dumps({"command": "pause"}))
        pause_message = json.loads(await asyncio.wait_for(websocket.recv(), timeout=5.0))
        print("Streamed JSON:", json.dumps(pause_message, sort_keys=True))


async def main() -> None:
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        await run_client()
    finally:
        server.terminate()
        server.wait(timeout=10)
        output = server.stdout.read() if server.stdout else ""
        print("Server output tail:")
        print(output[-3000:])


if __name__ == "__main__":
    asyncio.run(main())
