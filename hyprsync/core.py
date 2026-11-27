"""The display-mode engine: snapshot, mirror, extend, undo."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from typing import Any, Callable

from . import hyprctl, journal
from .backends import Backend, HyprsyncError, detect
from .models import LayoutSnapshot, MonitorState

INTERNAL_RE = re.compile(r"^(eDP|LVDS|DSI)-")


def notify(message: str, icon: str = "󰍹") -> None:
    """Best-effort desktop notification; never break a display change."""
    if os.environ.get("HYPRSYNC_NO_NOTIFY") == "1":
        return
    commands: list[list[str]] = []
    if shutil.which("omarchy-notification-send"):
        commands.append(["omarchy-notification-send", "-g", icon, message])
    if shutil.which("notify-send"):
        commands.append(["notify-send", "-a", "Hyprsync", message])
    for command in commands:
        try:
            subprocess.run(command, capture_output=True, timeout=3, check=False)
            return
        except (OSError, subprocess.TimeoutExpired):
            continue


class Hyprsync:
    def __init__(
        self,
        preference: str = "auto",
        dry_run: bool = False,
        log: Callable[[str], None] | None = None,
        no_notify: bool = False,
        restore_focus: bool = True,
    ) -> None:
        self.dry_run = dry_run
        self.log = log or print
        self.no_notify = no_notify
        self.restore_focus = restore_focus
        self.backend: Backend = detect(preference, dry_run=dry_run, log=self.log)

    # ---------------------------------------------------------------- snapshot
    def snapshot(self) -> LayoutSnapshot:
        raw_monitors = hyprctl.monitors(include_all=True)
        monitors = [MonitorState.from_json(m) for m in raw_monitors]
        workspace_map: dict[str, list[int]] = {}
        active_by_monitor: dict[str, int] = {}
        focused = ""

        for monitor in monitors:
            workspace_map.setdefault(monitor.name, [])
            if monitor.active_workspace:
                active_by_monitor[monitor.name] = monitor.active_workspace
            if monitor.focused:
                focused = monitor.name

        for raw in hyprctl.workspaces():
            name = str(raw.get("monitor", ""))
            ws_id = int(raw.get("id", 0) or 0)
            if name and ws_id:
                workspace_map.setdefault(name, []).append(ws_id)

        for ids in workspace_map.values():
            ids.sort()

        return LayoutSnapshot.now(monitors, workspace_map, active_by_monitor, focused)

    def _settle(self) -> None:
        if self.dry_run:
            return
        try:
            delay = float(os.environ.get("HYPRSYNC_SETTLE", "0.35"))
        except ValueError:
            delay = 0.35
        if delay > 0:
            time.sleep(delay)

    def _notify(self, message: str) -> None:
        if not self.no_notify and not self.dry_run:
            notify(message)

    def _record(self, snapshot: LayoutSnapshot) -> None:
        if not self.dry_run:
            journal.push(snapshot)

    # ----------------------------------------------------------------- status
    def status(self) -> dict[str, Any]:
        current = self.snapshot()
        enabled = [m for m in current.monitors if m.enabled]
        mirrored = [
            {"output": m.name, "source": m.mirror_of}
            for m in enabled
            if m.mirror_of != "none"
        ]
        return {
            "mode": current.mode,
            "backend": self.backend.name,
            "internal": next(
                (
                    {"name": m.name, "mode": m.mode, "scale": m.scale}
                    for m in enabled
                    if INTERNAL_RE.match(m.name)
                ),
                None,
            ),
            "external": [
                {"name": m.name, "mode": m.mode, "scale": m.scale}
                for m in enabled
                if not INTERNAL_RE.match(m.name)
            ],
            "mirrors": mirrored,
            "workspaces": current.workspaces,
            "journal_entries": len(journal.read()),
            "journal_path": str(journal.journal_path()),
        }

    # ------------------------------------------------------------------ mirror
    def mirror(self) -> str:
        current = self.snapshot()
        if current.mode == "mirror":
            return "Ya estás en modo Duplicar."

        self._record(current)
        self.backend.mirror(current)
        self._settle()
        self._notify("Hyprsync: pantalla duplicada (SUPER+P para volver).")
        prefix = "[simulación] " if self.dry_run else ""
        return f"{prefix}Duplicar aplicado. Tu disposición anterior quedó guardada."

    # ------------------------------------------------------------------ extend
    def extend(self) -> str:
        current = self.snapshot()
        if current.mode == "extend":
            return "Ya estás en modo Extender (workspaces por monitor)."

        entries = journal.read()
        baseline = next((e for e in reversed(entries) if e.mode == "extend"), None)
        if baseline is None:
            baseline = current.without_mirror()

        self._record(current)
        self.backend.apply(baseline)
        self._settle()
        self._restore(baseline)
        self._notify("Hyprsync: disposición normal restaurada.")
        prefix = "[simulación] " if self.dry_run else ""
        return f"{prefix}Extender aplicado; monitores y workspaces restaurados."

    # ------------------------------------------------------------------- undo
    def undo(self, all_entries: bool = False) -> str:
        messages: list[str] = []
        if self.dry_run:
            entries = journal.read()
            if not entries:
                return "No hay cambios guardados para deshacer."
            snapshot = entries[-1] if all_entries else entries[-1]
            return (
                f"[simulación] restaurar estado de {snapshot.created_at} "
                f"({snapshot.mode}); {len(entries)} entradas intactas."
            )
        limit = 30 if all_entries else 1
        for _ in range(limit):
            snapshot = journal.pop()
            if snapshot is None:
                if not messages:
                    return "No hay cambios guardados para deshacer."
                break
            self.backend.apply(snapshot)
            self._settle()
            self._restore(snapshot)
            messages.append(
                f"Restaurado estado de {snapshot.created_at} ({snapshot.mode})."
            )
        return " ".join(messages)

    # -------------------------------------------------------------- restore WS
    def _restore(self, snapshot: LayoutSnapshot) -> None:
        if self.dry_run:
            self.log("[simulación] restaurar workspaces y foco guardados")
            return

        live = self.snapshot()
        live_ws = {
            int(raw.get("id", 0)): str(raw.get("monitor", ""))
            for raw in hyprctl.workspaces()
            if int(raw.get("id", 0) or 0)
        }

        for name, ids in snapshot.workspaces.items():
            for ws_id in ids:
                if live_ws.get(ws_id) not in (None, name):
                    try:
                        self.execute_dispatch("moveworkspacetomonitor", str(ws_id), name)
                        self.log(f"Workspace {ws_id} → {name}")
                    except hyprctl.HyprctlError as exc:
                        self.log(f"Aviso: workspace {ws_id} no restaurado: {exc}")

        if not self.restore_focus:
            return

        target = snapshot.focused_monitor
        if target and target != live.focused_monitor:
            try:
                self.execute_dispatch("focusmonitor", target)
            except hyprctl.HyprctlError as exc:
                self.log(f"Aviso: no se pudo enfocar {target}: {exc}")
        ws_id = snapshot.active_by_monitor.get(target, 0)
        if target and ws_id:
            try:
                self.execute_dispatch("workspace", str(ws_id))
            except hyprctl.HyprctlError as exc:
                self.log(f"Aviso: workspace activo {ws_id} no restaurado: {exc}")

    def execute_dispatch(self, *args: str) -> str:
        return hyprctl.dispatch(*args)

    # ----------------------------------------------------------------- toggle
    def toggle(self) -> str:
        return self.mirror() if self.snapshot().mode == "extend" else self.extend()

    # ----------------------------------------------------------------- doctor
    def doctor(self) -> dict[str, Any]:
        checks: list[dict[str, str]] = []

        def add(name: str, ok: bool, detail: str) -> None:
            checks.append(
                {"check": name, "status": "ok" if ok else "aviso", "detail": detail}
            )

        version_text = hyprctl.version()
        add("hyprctl", bool(version_text), version_text)

        current = self.snapshot()
        enabled = [m for m in current.monitors if m.enabled]
        add(
            "monitores activos",
            len(enabled) >= 2,
            ", ".join(f"{m.name} ({m.mode})" for m in enabled) or "ninguno",
        )
        add(
            "detección portátil/proyector",
            any(INTERNAL_RE.match(m.name) for m in enabled),
            "interno: "
            + (next((m.name for m in enabled if INTERNAL_RE.match(m.name)), "no detectado")),
        )
        add("backend", True, self.backend.name)
        add("journal", journal.journal_path().exists(), str(journal.journal_path()))
        try:
            import gi  # noqa: F401

            gi.require_version("Gtk", "3.0")
            gi.require_version("Gdk", "3.0")
            gi.require_version("GtkLayerShell", "0.1")
            add("popup GTK", True, "Gtk 3.0 + GtkLayerShell 0.1 disponibles")
        except Exception as exc:  # pragma: no cover - depends on host packages
            add("popup GTK", False, f"instala python-gobject y gtk-layer-shell ({exc})")

        return {
            "version": version_text,
            "mode": current.mode,
            "checks": checks,
            "all_ok": all(c["status"] == "ok" for c in checks),
        }


def watch(hyprsync: Hyprsync, timeout: float | None = None) -> None:
    """React to ``monitorremoved`` by restoring the normal layout."""
    runtime = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    signature = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")
    if not signature:
        raise HyprsyncError(
            "No se encontró HYPRLAND_INSTANCE_SIGNATURE; ejecuta watch desde la sesión de Hyprland."
        )
    socket = os.path.join(runtime, "hypr", signature, ".socket2.sock")
    if not os.path.exists(socket):
        raise HyprsyncError(f"No existe el socket de eventos: {socket}")

    hyprsync.log(f"Escuchando eventos en {socket} (Ctrl+C para salir)")
    import socket as socket_module

    client = socket_module.socket(socket_module.AF_UNIX, socket_module.SOCK_STREAM)
    client.connect(socket)
    client.settimeout(1.0)
    deadline = None if timeout is None else time.monotonic() + timeout
    try:
        while deadline is None or time.monotonic() < deadline:
            try:
                data = client.recv(4096)
            except socket_module.timeout:
                continue
            if not data:
                break
            for line in data.decode("utf-8", "replace").splitlines():
                if line.startswith("monitorremoved>>"):
                    removed = line.split(">>", 1)[1]
                    hyprsync.log(f"Monitor desconectado: {removed}")
                    if hyprsync.snapshot().mode == "mirror":
                        hyprsync.extend()
    finally:
        client.close()
