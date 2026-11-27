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

 Omarchy regenera `bindings.conf` en algunas actualizaciones. En lugar de editarlo a mano, puedes poner tu snippet en un archivo propio e incluirlo:

```ini
# en hyprland.conf
source = ~/.config/hypr/hyprsync.bindings.conf
```

```ini
# ~/.config/hypr/hyprsync.bindings.conf
bind = $mainMod + P, exec, hyprsync gui
```

Hyprsync **nunca** escribe estos archivos por ti.

## AUR

`packaging/PKGBUILD` está listo para subirse como `hyprsync`. El `source` apunta al tag `v0.1.0` del repo; al publicar un release con el tarball, basta con actualizar `sha256sums`.
