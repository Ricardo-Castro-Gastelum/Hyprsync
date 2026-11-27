<p align="center">
  <img src="assets/hyprsync.png" alt="Hyprsync" width="320">
</p>

# Hyprsync

[![CI](https://github.com/Ricardo-Castro-Gastelum/Hyprsync/actions/workflows/ci.yml/badge.svg)](https://github.com/Ricardo-Castro-Gastelum/Hyprsync/actions/workflows/ci.yml)
[![Version](https://img.shields.io/badge/version-0.1.0-blue)](https://github.com/Ricardo-Castro-Gastelum/Hyprsync/releases)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Hyprland](https://img.shields.io/badge/Hyprland-0.56%2B-purple)](https://hypr.land/)

English · [Español](README.es.md)

> Hyprland's `Win + P`: **duplicate** your screen for a presentation and **go back** to your normal per-monitor workspace layout when you're done. Works the same on **Omarchy/Arch** and **Fedora**.

Hyprland treats every monitor as an independent workspace—exactly what you want day to day. But when you plug in a projector, sometimes you need **everything on both screens**. Hyprsync does that with one command or a small popup anchored below your bar, without editing `hyprland.conf` and without restarting the compositor.

## Why you can trust it

- ✅ Your daily config is **never touched**: nothing changes until you run Hyprsync.
- ✅ Every change stores an **exact snapshot** (monitors, positions, scale, workspaces and focus) in `~/.local/state/hyprsync/journal.json`.
- ✅ `hyprsync undo` reverts the last change; `hyprsync undo --all` returns to the original state.
- ✅ `./deshaz-todo.sh` ("undo everything") restores the screen and removes everything this project installed.

## Installation

### Omarchy / Arch

```bash
# From the repo (no AUR needed):
git clone https://github.com/Ricardo-Castro-Gastelum/Hyprsync.git
cd Hyprsync
./install.sh

# Or packaged:
makepkg -si --pkgver 0.1.0 -p packaging/PKGBUILD   # from a release tarball
```

Omarchy already ships a mirror toggle in its Monitor panel. Hyprsync **detects and delegates** to it so the panel never goes out of sync (`omarchy` backend).

### Fedora

```bash
sudo dnf install python3-gobject gtk-layer-shell hyprland
git clone https://github.com/Ricardo-Castro-Gastelum/Hyprsync.git
cd Hyprsync
./install.sh

# RPM alternative (COPR / spec included):
rpmbuild -ba packaging/hyprsync.spec
```

### Recommended keybind

Add this to your config (Hyprsync **does not write it for you**, so it survives Omarchy upgrades):

In **Omarchy**, `SUPER+P` is already used by "Pseudo window" and the `spatial-overview` plugin grabs it again when it loads. Put the rebind in `~/.config/hypr/hyprland.lua`, right after the `spatial-overview` block:

```lua
o.rebind("SUPER + P", "Hyprsync: duplicate screen", "hyprsync gui")
-- or, without a window: o.rebind("SUPER + P", "Hyprsync", "hyprsync toggle")
```

In a classic Hyprland config (Fedora):

```ini
bind = $mainMod + P, exec, hyprsync gui
```

Then run `hyprctl reload` and `hyprctl configerrors` (must be empty). **These lines go in the config file, not the terminal.** Pressing `SUPER+P` again closes the popup.

You can also add a waybar button:

```json
"custom/hyprsync": {
  "format": "󰍹",
  "tooltip-format": "Hyprsync: duplicate screen",
  "on-click": "hyprsync gui"
}
```

## Usage

| Command | What it does |
| --- | --- |
| `hyprsync gui` | Panel-style popup (**Duplicate** / **Extend**); press `SUPER+P` again to close it. |
| `hyprsync toggle` | Switch directly between duplicate and extend (ideal for `SUPER+P`). |
| `hyprsync mirror` | Force duplicate mode. |
| `hyprsync extend` | Return to per-monitor workspaces and restore yours. |
| `hyprsync status` | Current state (`--json` for scripts). |
| `hyprsync undo` | Undo the last change. |
| `hyprsync undo --all` | Return to the exact state before you first used Hyprsync. |
| `hyprsync doctor` | Check dependencies, monitors and backend. |
| `hyprsync watch` | Automatically extend again if HDMI is unplugged while mirroring. |
| `hyprsync --dry-run mirror` | Show the commands without running them. |

### Popup details

It's a `gtk-layer-shell` window anchored top-right below the bar, with rounded corners and colors read from the Omarchy theme (`omarchy-theme-color`); on Fedora it uses an equivalent dark GTK theme. The active mode is highlighted with a dark button and an accent-colored border. `Esc` closes it and it never steals focus. If your bar has a different height:

```bash
mkdir -p ~/.config/hyprsync
echo 'bar_margin = 58' > ~/.config/hyprsync/config
```

## How it works

1. `hyprctl monitors all -j` + `hyprctl workspaces -j` → full snapshot.
2. **Duplicate** mode: `hyprctl keyword monitor HDMI-A-1,...,mirror,eDP-1` (live, no `reload`).
3. **Extend** mode: re-applies the saved rules and moves every workspace back with `moveworkspacetomonitor`.
4. Every change is written to the journal **before** it is applied, with locking and atomic writes.

**Backends** (`--backend auto|hyprctl|omarchy`): `auto` uses Omarchy's CLI when available, otherwise plain `hyprctl`. Force `hyprctl` with `HYPRSYNC_BACKEND=hyprctl` if you prefer zero config reloads on Omarchy.

## Undoing everything

- From the terminal: `hyprsync undo --all`.
- To return the system to **before installation**:

```bash
./deshaz-todo.sh            # restore screen + uninstall, keep the repo
./deshaz-todo.sh --purge    # also delete the local folder
./deshaz-todo.sh --remote   # also delete the GitHub repo
```

If you tell the agent that installed it **"Deshaz todo"**, it will run `./deshaz-todo.sh --remote --yes` (screen, files and remote repo back to their original state).

## Development

```bash
python3 -m pytest -q       # uses a fake hyprctl: never touches your session
python3 -m hyprsync doctor # read-only
```

More info in [`docs/ARCH-OMARCHY.md`](docs/ARCH-OMARCHY.md), [`docs/FEDORA.md`](docs/FEDORA.md) and [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md).

## License

MIT — Ricardo Castro, 2026.
