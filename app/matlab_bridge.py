"""Persistent MATLAB Engine connection for the FastAPI application."""

from pathlib import Path
from threading import Lock
from typing import Any


class MatlabBridgeError(RuntimeError):
    """Raised when the MATLAB Engine cannot be started or used."""


class MatlabBridge:
    """Start one MATLAB Engine and reuse it for all MATLAB calls."""

    _engine: Any | None = None
    _lock = Lock()

    @classmethod
    def start(cls) -> Any:
        if cls._engine is not None:
            return cls._engine

        with cls._lock:
            if cls._engine is not None:
                return cls._engine

            try:
                import matlab.engine
            except ModuleNotFoundError as exc:
                raise MatlabBridgeError(
                    "MATLAB Engine for Python is not installed. "
                    "Install it from the matching MATLAB release, for example "
                    '"python -m pip install "C:\\Program Files\\MATLAB\\R2026a\\extern\\engines\\python"".'
                ) from exc

            try:
                cls._engine = matlab.engine.start_matlab()
                matlab_dir = Path(__file__).resolve().parent.parent / "matlab"
                cls._engine.addpath(str(matlab_dir), nargout=0)
            except Exception as exc:
                cls._engine = None
                raise MatlabBridgeError(
                    "MATLAB could not start. Check that MATLAB R2026a is installed "
                    "and that this Python environment is supported."
                ) from exc

        return cls._engine

    @classmethod
    def call(cls, function_name: str, *arguments: Any) -> Any:
        engine = cls.start()
        try:
            function = getattr(engine, function_name)
            return function(*arguments, nargout=1)
        except Exception as exc:
            raise MatlabBridgeError(
                f"MATLAB function '{function_name}' failed: {exc}"
            ) from exc

    @classmethod
    def shutdown(cls) -> None:
        with cls._lock:
            if cls._engine is not None:
                cls._engine.quit()
                cls._engine = None


def get_matlab() -> Any:
    """Return the shared MATLAB Engine, starting it on first use."""
    return MatlabBridge.start()


def shutdown_matlab() -> None:
    """Shut down the shared MATLAB Engine."""
    MatlabBridge.shutdown()
