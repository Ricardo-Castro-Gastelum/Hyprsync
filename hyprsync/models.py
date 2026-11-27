"""Small data models describing a monitor layout at a point in time."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

INTERNAL_RE = r"^(eDP|LVDS|DSI)-"


def fmt_num(value: float | int) -> str:
    """Format numbers the way hyprlang expects (1, not 1.0)."""
    number = float(value)
    if number.is_integer():
        return str(int(number))
    return f"{number:g}"


@dataclass
class MonitorState:
    name: str
    description: str = ""
    width: int = 0
    height: int = 0
    refresh: float = 0
    x: int = 0
    y: int = 0
    scale: float = 1
    transform: int = 0
    enabled: bool = True
    mirror_of: str = "none"
    focused: bool = False
    active_workspace: int = 0

    @classmethod
    def from_json(cls, raw: dict[str, Any]) -> "MonitorState":
        active = raw.get("activeWorkspace") or {}
        return cls(
            name=str(raw.get("name", "")),
            description=str(raw.get("description", "")),
            width=int(raw.get("width", 0) or 0),
            height=int(raw.get("height", 0) or 0),
            refresh=float(raw.get("refreshRate", 0) or 0),
            x=int(raw.get("x", 0) or 0),
            y=int(raw.get("y", 0) or 0),
            scale=float(raw.get("scale", 1) or 1),
            transform=int(raw.get("transform", 0) or 0),
            enabled=not bool(raw.get("disabled", False)),
            mirror_of=str(raw.get("mirrorOf", "none") or "none"),
            focused=bool(raw.get("focused", False)),
            active_workspace=int(active.get("id", 0) or 0),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "MonitorState":
        return cls(**raw)

    @property
    def mode(self) -> str:
        size = f"{self.width}x{self.height}"
        return f"{size}@{fmt_num(self.refresh)}" if self.refresh else size

    def rule(self) -> str:
        """A full ``monitor=...`` value, ready for ``hyprctl keyword monitor``."""
        if not self.enabled:
            return f"{self.name},disable"
        extras: list[str] = []
        if self.transform:
            extras += ["transform", str(self.transform)]
        if self.mirror_of != "none":
            extras += ["mirror", self.mirror_of]
        return ",".join(
            [
                self.name,
                self.mode,
                f"{self.x}x{self.y}",
                fmt_num(self.scale),
                *extras,
            ]
        )

    def as_dict(self) -> dict[str, Any]:
        return self.to_dict()


@dataclass
class LayoutSnapshot:
    """Everything needed to put the compositor back where it was."""

    created_at: str
    mode: str
    monitors: list[MonitorState] = field(default_factory=list)
    workspaces: dict[str, list[int]] = field(default_factory=dict)
    active_by_monitor: dict[str, int] = field(default_factory=dict)
    focused_monitor: str = ""

    @classmethod
    def now(
        cls,
        monitors: list[MonitorState],
        workspaces: dict[str, list[int]],
        active_by_monitor: dict[str, int],
        focused_monitor: str,
    ) -> "LayoutSnapshot":
        mirrored = any(m.enabled and m.mirror_of != "none" for m in monitors)
        return cls(
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            mode="mirror" if mirrored else "extend",
            monitors=monitors,
            workspaces=workspaces,
            active_by_monitor=active_by_monitor,
            focused_monitor=focused_monitor,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "created_at": self.created_at,
            "mode": self.mode,
            "monitors": [m.to_dict() for m in self.monitors],
            "workspaces": self.workspaces,
            "active_by_monitor": self.active_by_monitor,
            "focused_monitor": self.focused_monitor,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "LayoutSnapshot":
        return cls(
            created_at=str(raw.get("created_at", "")),
            mode=str(raw.get("mode", "extend")),
            monitors=[MonitorState.from_dict(m) for m in raw.get("monitors", [])],
            workspaces={k: list(v) for k, v in raw.get("workspaces", {}).items()},
            active_by_monitor=dict(raw.get("active_by_monitor", {})),
            focused_monitor=str(raw.get("focused_monitor", "")),
        )

    def without_mirror(self) -> "LayoutSnapshot":
        copy = LayoutSnapshot.from_dict(self.to_dict())
        copy.mode = "extend"
        for monitor in copy.monitors:
            monitor.mirror_of = "none"
        return copy

    def monitor(self, name: str) -> MonitorState | None:
        return next((m for m in self.monitors if m.name == name), None)
