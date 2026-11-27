"""A small panel anchored like Omarchy's WiFi/Bluetooth/notifications popups.

Uses GTK3 + gtk-layer-shell so the same code works on Omarchy/Arch and Fedora.
``SUPER + P`` calls :func:`toggle`: if the popup is already open, it closes it.
"""

from __future__ import annotations

import os
import signal
import subprocess
import threading
from pathlib import Path
from typing import Any

from ..core import Hyprsync, notify


def _color(key: str, fallback: str) -> str:
    try:
        proc = subprocess.run(
            ["omarchy-theme-color", key],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        value = proc.stdout.strip()
        if proc.returncode == 0 and value.startswith("#"):
            return value
    except (OSError, subprocess.TimeoutExpired):
        pass
    return fallback


def _theme_colors() -> tuple[str, str, str]:
    accent = _color("accent", "#BB9AF7")
    background = _color("background", "#15131C")
    foreground = _color("foreground", "#ECE3F7")
    return accent, background, foreground


def _darken(hex_color: str, factor: float = 0.55) -> str:
    value = hex_color.lstrip("#")
    if len(value) != 6:
        return "#0D0B12"
    try:
        channels = [int(value[i : i + 2], 16) for i in (0, 2, 4)]
    except ValueError:
        return "#0D0B12"
    return "#" + "".join(f"{max(0, min(255, int(c * factor))):02x}" for c in channels)


def _config_margin() -> int:
    path = os.path.expanduser("~/.config/hyprsync/config")
    try:
        for line in open(path, encoding="utf-8"):
            if line.strip().startswith("bar_margin"):
                return max(0, int(line.split("=", 1)[1].strip()))
    except (OSError, ValueError):
        pass
    try:
        return int(os.environ.get("HYPRSYNC_BAR_MARGIN", "46"))
    except ValueError:
        return 46


def _pid_path() -> Path:
    state = Path(os.environ.get("HYPRSYNC_STATE_DIR", Path.home() / ".local/state/hyprsync"))
    return state / "gui.pid"


def _running_pid() -> int | None:
    path = _pid_path()
    try:
        pid = int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None
    try:
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(
            "utf-8", "replace"
        )
    except OSError:
        path.unlink(missing_ok=True)
        return None
    if "hyprsync" in cmdline and " gui" in f" {cmdline}":
        return pid
    path.unlink(missing_ok=True)
    return None


def toggle(hyprsync: Hyprsync) -> None:
    """Open the popup, or close it if a popup is already running."""
    pid = _running_pid()
    if pid is not None:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            _pid_path().unlink(missing_ok=True)
        return
    show(hyprsync)


def show(hyprsync: Hyprsync) -> None:
    try:
        import gi

        gi.require_version("Gtk", "3.0")
        gi.require_version("Gdk", "3.0")
        gi.require_version("GtkLayerShell", "0.1")
        from gi.repository import GLib, Gtk, GtkLayerShell
        from gi.repository import Gdk  # noqa: F401 - required through Gdk 3.0
    except Exception as exc:  # pragma: no cover - host packages required
        raise RuntimeError(
            "Para el popup instala python-gobject y gtk-layer-shell "
            "(Arch: python-gobject gtk-layer-shell / Fedora: python3-gobject gtk-layer-shell)."
        ) from exc

    accent, background, foreground = _theme_colors()
    current_bg = _darken(background, 0.55)
    css = f"""
    .hyprsync-window {{
        background-color: {background};
        border: 2px solid {accent};
        border-radius: 18px;
    }}
    .hyprsync-title {{ font-weight: bold; font-size: 15px; color: {foreground}; }}
    .hyprsync-sub {{ opacity: 0.68; font-size: 11px; color: {foreground}; }}
    .hyprsync-state {{ font-size: 12px; opacity: 0.88; color: {foreground}; }}
    .hyprsync-button {{
        border-radius: 12px;
        padding: 10px;
    }}
    .hyprsync-fill {{
        background-color: {accent};
        border: 1px solid {accent};
    }}
    .hyprsync-fill .hyprsync-title,
    .hyprsync-fill .hyprsync-sub {{ color: {background}; opacity: 0.92; }}
    .hyprsync-current {{
        background-color: {current_bg};
        border: 2px solid {accent};
    }}
    .hyprsync-current .hyprsync-title {{ color: {accent}; }}
    .hyprsync-current .hyprsync-sub {{ color: {accent}; opacity: 0.78; }}
    .hyprsync-button:disabled {{ opacity: 1; }}
    """

    win = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    win.set_title("Hyprsync")
    win.set_default_size(340, -1)
    win.set_decorated(False)
    win.set_resizable(False)
    win.get_style_context().add_class("hyprsync-window")

    provider = Gtk.CssProvider()
    provider.load_from_data(css.encode("utf-8"))
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )

    GtkLayerShell.init_for_window(win)
    GtkLayerShell.set_layer(win, GtkLayerShell.Layer.TOP)
    for anchor in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.RIGHT):
        GtkLayerShell.set_anchor(win, anchor, True)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.TOP, _config_margin())
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.RIGHT, 16)
    GtkLayerShell.set_exclusive_zone(win, 0)
    GtkLayerShell.set_keyboard_interactivity(win, True)

    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    box.set_border_width(18)
    win.add(box)

    header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    title = Gtk.Label(label="Hyprsync", xalign=0)
    title.get_style_context().add_class("hyprsync-title")
    subtitle = Gtk.Label(label="Modo de pantalla · SUPER+P cierra", xalign=0)
    subtitle.get_style_context().add_class("hyprsync-sub")
    title_box.pack_start(title, False, False, 0)
    title_box.pack_start(subtitle, False, False, 0)
    header.pack_start(title_box, True, True, 0)

    close = Gtk.Button(label="✕")
    close.set_relief(Gtk.ReliefStyle.NONE)
    close.connect("clicked", lambda *_: win.destroy())
    header.pack_end(close, False, False, 0)
    box.pack_start(header, False, False, 0)

    state = Gtk.Label(label="Consultando…", xalign=0)
    state.set_line_wrap(True)
    state.get_style_context().add_class("hyprsync-state")
    box.pack_start(state, False, False, 0)

    def button(label: str, detail: str, action: Any) -> Gtk.Button:
        btn = Gtk.Button()
        btn.get_style_context().add_class("hyprsync-button")
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        inner.set_border_width(9)
        top = Gtk.Label(label=label, xalign=0)
        top.get_style_context().add_class("hyprsync-title")
        bottom = Gtk.Label(label=detail, xalign=0)
        bottom.get_style_context().add_class("hyprsync-sub")
        inner.pack_start(top, False, False, 0)
        inner.pack_start(bottom, False, False, 0)
        btn.add(inner)
        btn.connect("clicked", action)
        return btn

    def refresh_status() -> dict[str, Any]:
        try:
            return hyprsync.status()
        except Exception as exc:  # pragma: no cover - compositor dependent
            return {"mode": "error", "external": [], "mirrors": [], "error": str(exc)}

    def paint_status(status: dict[str, Any]) -> None:
        mode = status.get("mode")
        external = status.get("external") or []
        mirrors = status.get("mirrors") or []
        targets = ", ".join(m["name"] for m in external) or "sin proyector"
        if mode == "mirror":
            source = mirrors[0]["source"] if mirrors else "portátil"
            state.set_label(f"Duplicando {source} → {targets}")
        elif mode == "extend":
            state.set_label(f"Workspaces por monitor · {targets}")
        else:
            state.set_label(f"Error: {status.get('error', mode)}")

        def style(btn: Gtk.Button, current: bool) -> None:
            context = btn.get_style_context()
            context.remove_class("hyprsync-fill")
            context.remove_class("hyprsync-current")
            context.add_class("hyprsync-current" if current else "hyprsync-fill")

        style(mirror_btn, mode == "mirror")
        style(extend_btn, mode == "extend")
        mirror_btn.set_sensitive(mode == "extend" and bool(external))
        extend_btn.set_sensitive(mode == "mirror")

    def run_action(action: Any) -> Any:
        def worker() -> None:
            try:
                message = action()
                GLib.idle_add(state.set_label, message)
                GLib.idle_add(notify, message)
            except Exception as exc:
                GLib.idle_add(state.set_label, f"Error: {exc}")
            GLib.idle_add(paint_status, refresh_status())
            GLib.timeout_add(700, win.destroy)

        threading.Thread(target=worker, daemon=True).start()

    mirror_btn = button(
        "Duplicar pantalla",
        "Todo lo que ves, también en el proyector",
        lambda *_: run_action(hyprsync.mirror),
    )
    extend_btn = button(
        "Extender (normal)",
        "Un workspace por monitor",
        lambda *_: run_action(hyprsync.extend),
    )
    box.pack_start(mirror_btn, False, False, 0)
    box.pack_start(extend_btn, False, False, 0)

    paint_status(refresh_status())

    def on_key(_widget: Any, event: Any) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            win.destroy()
            return True
        return False

    win.connect("key-press-event", on_key)
    win.connect("focus-out-event", lambda *_: GLib.timeout_add(150, win.destroy))

    pid_path = _pid_path()
    pid_path.parent.mkdir(parents=True, exist_ok=True)
    pid_path.write_text(str(os.getpid()), encoding="utf-8")

    def on_term(*_args: Any) -> bool:
        pid_path.unlink(missing_ok=True)
        Gtk.main_quit()
        return False

    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, on_term)
    win.show_all()
    try:
        Gtk.main()
    finally:
        pid_path.unlink(missing_ok=True)
