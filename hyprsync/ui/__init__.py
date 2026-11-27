"""Optional GTK layer-shell popup UI."""

from __future__ import annotations


def available() -> bool:
    try:
        import gi

        gi.require_version("Gtk", "3.0")
        gi.require_version("GtkLayerShell", "0.1")
        return True
    except Exception:
        return False
