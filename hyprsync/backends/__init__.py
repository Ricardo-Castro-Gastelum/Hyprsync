"""Display backends: Omarchy's own CLI when present, plain hyprctl otherwise."""

from __future__ import annotations

import os
import shutil
import subprocess
from typing import Callable

from .. import hyprctl
from ..models import LayoutSnapshot, MonitorState, fmt_num

OMARCHY_MIRROR_CMD = "omarchy-hyprland-monitor-internal-mirror"


class HyprsyncError(RuntimeError):
    """User-facing error with a clear message."""


class Backend:
    name = "base"

    def __init__(self, dry_run: bool = False, log: Callable[[str], None] | None = None):
        self.dry_run = dry_run
        self.log = log or (lambda _message: None)

    def execute(self, *args: str) -> str:
        if self.dry_run:
            self.log(f"[simulación] {' '.join(args)}")
            return ""
        return hyprctl.run(*args)

    def apply(self, snapshot: LayoutSnapshot) -> None:
        raise NotImplementedError

    def mirror(self, snapshot: LayoutSnapshot) -> None:
        raise NotImplementedError


class HyprctlBackend(Backend):
    """Portable backend: applies monitor rules live, no config reload."""

    name = "hyprctl"

    def apply(self, snapshot: LayoutSnapshot) -> None:
        for monitor in snapshot.monitors:
            try:
                self.execute("keyword", "monitor", monitor.rule())
            except HyprsyncError as exc:
                # A disconnected connector may reject a rule; keep going.
                self.log(f"Aviso: no se pudo aplicar {monitor.name}: {exc}")

    def mirror(self, snapshot: LayoutSnapshot) -> None:
        enabled = [m for m in snapshot.monitors if m.enabled]
        import re

        source = next((m for m in enabled if re.match(r"^(eDP|LVDS|DSI)-", m.name)), None)
        if source is None and enabled:
            source = enabled[0]
        if source is None:
            raise HyprsyncError("No hay monitores activos para duplicar.")
        targets = [m for m in enabled if m.name != source.name]
        if not targets:
            raise HyprsyncError(
                "Solo hay un monitor activo. Conecta el proyector o HDMI antes de duplicar."
            )

        for target in targets:
            rule = ",".join(
                [
                    target.name,
                    source.mode,
                    f"{source.x}x{source.y}",
                    fmt_num(source.scale),
                    "mirror",
                    source.name,
                ]
            )
            self.execute("keyword", "monitor", rule)
            prefix = "[simulación] " if self.dry_run else ""
            self.log(f"{prefix}Duplicando {source.name} → {target.name} ({source.mode})")


class OmarchyBackend(Backend):
    """Delegates to Omarchy's toggle so its Monitor panel stays in sync."""

    name = "omarchy"

    def _call(self, action: str) -> None:
        if self.dry_run:
            self.log(f"[simulación] {OMARCHY_MIRROR_CMD} {action}")
            return
        try:
            proc = subprocess.run(
                [OMARCHY_MIRROR_CMD, action],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise HyprsyncError(f"No se pudo ejecutar {OMARCHY_MIRROR_CMD}: {exc}") from exc
        if proc.returncode != 0:
            raise HyprsyncError(
                f"{OMARCHY_MIRROR_CMD} {action} falló: "
                f"{(proc.stderr or proc.stdout).strip() or 'sin detalle'}"
            )

    def apply(self, snapshot: LayoutSnapshot) -> None:
        action = "on" if snapshot.mode == "mirror" else "off"
        self._call(action)
        prefix = "[simulación] " if self.dry_run else ""
        self.log(f"{prefix}Omarchy: modo {action} aplicado")

    def mirror(self, snapshot: LayoutSnapshot) -> None:
        self._call("on")
        prefix = "[simulación] " if self.dry_run else ""
        self.log(f"{prefix}Omarchy: duplicado activado")


def detect(preference: str = "auto", dry_run: bool = False, log=None) -> Backend:
    choice = os.environ.get("HYPRSYNC_BACKEND", preference).lower()
    if choice == "hyprctl":
        return HyprctlBackend(dry_run=dry_run, log=log)
    if choice == "omarchy":
        return OmarchyBackend(dry_run=dry_run, log=log)
    if shutil.which(OMARCHY_MIRROR_CMD):
        return OmarchyBackend(dry_run=dry_run, log=log)
    return HyprctlBackend(dry_run=dry_run, log=log)
