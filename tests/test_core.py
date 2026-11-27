from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from hyprsync.core import Hyprsync

ROOT = Path(__file__).resolve().parents[1]
FAKE = ROOT / "tests" / "fake_bin" / "hyprctl"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("HYPRSYNC_HYPRCTL", str(FAKE))
    monkeypatch.setenv("HYPRSYNC_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setenv("FAKE_HYPRCTL_STATE", str(tmp_path / "fake.json"))
    monkeypatch.setenv("HYPRSYNC_SETTLE", "0")
    monkeypatch.setenv("HYPRSYNC_NO_NOTIFY", "1")
    monkeypatch.setenv("HYPRSYNC_BACKEND", "hyprctl")
    return tmp_path


def rules(env):
    data = json.loads((env / "fake.json").read_text())
    return {m["name"]: m["mirrorOf"] for m in data["monitors"]}


def engine():
    from hyprsync.core import Hyprsync

    return Hyprsync(preference="hyprctl", no_notify=True)


def test_status_starts_extended(env):
    status = engine().status()
    assert status["mode"] == "extend"
    assert status["external"][0]["name"] == "HDMI-A-1"
    assert status["journal_entries"] == 0


def test_mirror_records_baseline_and_changes_mode(env):
    hyprsync = engine()
    assert "Duplicar aplicado" in hyprsync.mirror()
    assert hyprsync.status()["mode"] == "mirror"
    assert rules(env)["HDMI-A-1"] == "eDP-1"
    assert len(json.loads((env / "state/journal.json").read_text())["entries"]) == 1


def test_extend_restores_original_layout(env):
    hyprsync = engine()
    hyprsync.mirror()
    assert "Extender aplicado" in hyprsync.extend()
    assert hyprsync.status()["mode"] == "extend"
    assert rules(env) == {"eDP-1": "none", "HDMI-A-1": "none"}


def test_undo_all_returns_to_original_state(env):
    hyprsync = engine()
    hyprsync.mirror()
    hyprsync.extend()
    assert hyprsync.status()["mode"] == "extend"
    hyprsync.undo(all_entries=True)
    assert rules(env) == {"eDP-1": "none", "HDMI-A-1": "none"}
    assert hyprsync.status()["journal_entries"] == 0


def test_dry_run_does_not_touch_display_or_journal(env):
    hyprsync = Hyprsync(preference="hyprctl", dry_run=True, no_notify=True)
    hyprsync.mirror()
    assert hyprsync.status()["mode"] == "extend"
    assert not (env / "fake.json").exists()
    assert hyprsync.status()["journal_entries"] == 0


def test_toggle_roundtrip(env):
    hyprsync = engine()
    hyprsync.toggle()
    assert hyprsync.status()["mode"] == "mirror"
    hyprsync.toggle()
    assert hyprsync.status()["mode"] == "extend"
