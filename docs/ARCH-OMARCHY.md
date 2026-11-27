# Omarchy / Arch

## Requisitos

```bash
sudo pacman -S python python-gobject gtk-layer-shell hyprland
```

Omarchy ya incluye normalmente todos menos quizá `gtk-layer-shell`.

## Backend recomendado

Hyprsync detecta `omarchy-hyprland-monitor-internal-mirror` y delega en él, de modo que el panel **Monitor** de Omarchy siga mostrando el estado correcto. Si notas un parpadeo por el `reload` que hace Omarchy, fuerza el motor portable:

```bash
HYPRSYNC_BACKEND=hyprctl hyprsync gui
```

o añade `export HYPRSYNC_BACKEND=hyprctl` a tu `~/.config/hypr/envs.conf` (Omarchy lo respeta).

## Keybind con Omarchy

`SUPER + P` ya viene ocupado por "Ventana pseudo" (pseudo tiling). Además, si usas el plugin `spatial-overview`, éste vuelve a tomar la tecla al cargarse, así que el rebind debe ir **después** de su bloque en `~/.config/hypr/hyprland.lua`:

```lua
-- <<< spatial-overview <<<

o.rebind("SUPER + P", "Hyprsync: duplicar pantalla", "hyprsync gui")
```

Luego:

```bash
hyprctl reload
hyprctl configerrors          # debe quedar vacío
omarchy menu keybindings --print | grep -i hyprsync
```

Si no usas `spatial-overview`, basta con añadir la misma línea `o.rebind(...)` en `~/.config/hypr/bindings.lua`. Hyprsync **nunca** escribe estos archivos por ti salvo que tú lo pidas explícitamente; `./deshaz-todo.sh` retira la línea y recarga la config.

## AUR

`packaging/PKGBUILD` está listo para subirse como `hyprsync`. El `source` apunta al tag `v0.1.0` del repo; al publicar un release con el tarball, basta con actualizar `sha256sums`.
