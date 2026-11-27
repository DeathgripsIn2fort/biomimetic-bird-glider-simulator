"""Smoke test for the MATLAB Engine Python bridge."""

from app.matlab_bridge import MatlabBridgeError, MatlabBridge


def main() -> None:
    try:
        result = MatlabBridge.call("bridge_test")
        print("MATLAB version:", str(result["version"]))
        print("MATLAB response:", str(result["message"]))
    except MatlabBridgeError as exc:
        print(f"MATLAB bridge error: {exc}")
        raise SystemExit(1)
    finally:
        MatlabBridge.shutdown()


if __name__ == "__main__":
    main()
