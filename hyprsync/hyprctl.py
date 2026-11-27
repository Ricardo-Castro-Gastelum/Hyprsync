"""Thin, testable wrapper around ``hyprctl``.

Every command goes through :func:`run`, so tests can point
``HYPRSYNC_HYPRCTL`` at a fake binary without touching a real compositor.
"""

from __future__ import annotations

import json
import os
import subprocess
from typing import Any

BINARY_ENV = "HYPRSYNC_HYPRCTL"


class HyprctlError(RuntimeError):
    """Raised when hyprctl is missing or returns an error."""


def binary() -> str:
    return os.environ.get(BINARY_ENV, "hyprctl")


def run(*args: str, timeout: float = 5.0) -> str:
    cmd = [binary(), *args]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise HyprctlError(f"No se encontró {binary()!r}. ¿Está Hyprland ejecutándose?") from exc
    except subprocess.TimeoutExpired as exc:
        raise HyprctlError(f"Timeout ejecutando: {' '.join(cmd)}") from exc

    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise HyprctlError(f"{' '.join(cmd)} falló: {detail or 'sin detalle'}")

    return proc.stdout.strip()


def run_json(*args: str) -> Any:
    raw = run(*args, "-j")
    if not raw:
        return []
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HyprctlError(f"JSON inválido de hyprctl {' '.join(args)}: {raw[:160]}") from exc


def monitors(include_all: bool = True) -> list[dict[str, Any]]:
    args = ("monitors", "all") if include_all else ("monitors",)
    data = run_json(*args)
    return data if isinstance(data, list) else []


def workspaces() -> list[dict[str, Any]]:
    data = run_json("workspaces")
    return data if isinstance(data, list) else []


def keyword(section: str, value: str) -> str:
    return run("keyword", section, value)


def dispatch(*args: str) -> str:
    return run("dispatch", *args)


def version() -> str:
    try:
        return run("version").splitlines()[0]
    except HyprctlError:
        return "desconocida"
