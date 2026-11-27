<p align="center">
  <img src="assets/hyprsync.png" alt="Hyprsync" width="320">
</p>

# Hyprsync

[![CI](https://github.com/Ricardo-Castro-Gastelum/Hyprsync/actions/workflows/ci.yml/badge.svg)](https://github.com/Ricardo-Castro-Gastelum/Hyprsync/actions/workflows/ci.yml)
[![Versión](https://img.shields.io/badge/version-0.1.0-blue)](https://github.com/Ricardo-Castro-Gastelum/Hyprsync/releases)
[![Licencia](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Hyprland](https://img.shields.io/badge/Hyprland-0.56%2B-purple)](https://hypr.land/)

[English](README.md) · Español

> El `Win + P` de Hyprland: **duplica** tu pantalla para una exposición y **vuelve** a tu disposición normal de workspaces por monitor cuando termines. Igual en **Omarchy/Arch** que en **Fedora**.

Hyprland trata cada monitor como un workspace independiente (justo lo que quieres en el día a día). Pero al conectar un proyector para una presentación, a veces necesitas que **todo se vea en las dos pantallas**. Hyprsync hace eso con un comando o un popup anclado a la barra, sin editar tu `hyprland.conf` y sin reiniciar el compositor.

## Lo que promete

- ✅ Tu config diaria **no se toca**: nada cambia hasta que tú ejecutas Hyprsync.
- ✅ Cada cambio guarda un **snapshot exacto** (monitores, posiciones, escala, workspaces y foco) en `~/.local/state/hyprsync/journal.json`.
- ✅ `hyprsync undo` deshace el último cambio; `hyprsync undo --all` vuelve al estado original.
- ✅ `./deshaz-todo.sh` restaura la pantalla y desinstala todo lo que este proyecto puso en tu sistema.

## Instalación

### Omarchy / Arch

```bash
# Desde el repo (sin AUR):
git clone https://github.com/Ricardo-Castro-Gastelum/Hyprsync.git
cd Hyprsync
./install.sh

# O empaquetado:
makepkg -si --pkgver 0.1.0 -p packaging/PKGBUILD   # desde un release tarball
```

Omarchy ya trae un toggle de espejo en su panel de Monitor. Hyprsync lo **detecta y delega** en él para que el panel no se desincronice (backend `omarchy`).

### Fedora

```bash
sudo dnf install python3-gobject gtk-layer-shell hyprland
git clone https://github.com/Ricardo-Castro-Gastelum/Hyprsync.git
cd Hyprsync
./install.sh

# Alternativa RPM (COPR / spec incluido):
rpmbuild -ba packaging/hyprsync.spec
```

### Keybind recomendado

Añade esto a tu config (Hyprsync **no lo escribe por ti**, así sobrevive a los upgrades de Omarchy):

En **Omarchy**, `SUPER+P` ya está usado por "Ventana pseudo" y el plugin `spatial-overview` lo retoma al cargarse, así que pon el rebind en `~/.config/hypr/hyprland.lua`, justo después del bloque `spatial-overview`:

```lua
o.rebind("SUPER + P", "Hyprsync: duplicar pantalla", "hyprsync gui")
-- o, sin ventana: o.rebind("SUPER + P", "Hyprsync", "hyprsync toggle")
```

En una config clásica de Hyprland (Fedora) sería:

```ini
bind = $mainMod + P, exec, hyprsync gui
```

Después: `hyprctl reload` y `hyprctl configerrors` (debe quedar vacío). **Estas líneas van en el archivo de configuración, no en la terminal.** Pulsar `SUPER+P` de nuevo cierra el popup.

También puedes poner un botón en waybar:

```json
"custom/hyprsync": {
  "format": "󰍹",
  "tooltip-format": "Hyprsync: duplicar pantalla",
  "on-click": "hyprsync gui"
}
```

## Uso

| Comando | Qué hace |
| --- | --- |
| `hyprsync gui` | Popup estilo panel (**Duplicar** / **Extender**); pulsa `SUPER+P` de nuevo para cerrarlo. |
| `hyprsync toggle` | Alterna directamente entre duplicar y extender (ideal para `SUPER+P`). |
| `hyprsync mirror` | Fuerza el modo duplicado. |
| `hyprsync extend` | Vuelve a workspaces por monitor y restaura los tuyos. |
| `hyprsync status` | Estado actual (`--json` para scripts). |
| `hyprsync undo` | Deshace el último cambio. |
| `hyprsync undo --all` | Vuelve al estado exacto anterior a la primera vez que usaste Hyprsync. |
| `hyprsync doctor` | Comprueba dependencias, monitores y backend. |
| `hyprsync watch` | Si desconectan el HDMI mientras duplicas, vuelve a extenderse solo. |
| `hyprsync --dry-run mirror` | Muestra los comandos sin ejecutarlos. |

### Detalles del popup

Es una ventana `gtk-layer-shell` anclada arriba-derecha, debajo de la barra, con esquinas redondeadas y los colores del tema de Omarchy (`omarchy-theme-color`); en Fedora usa un tema GTK oscuro equivalente. El modo activo se distingue con un botón de fondo oscuro y borde del color del tema. `Esc` la cierra y no roba el foco de tu trabajo. Si tu barra tiene otro alto:

```bash
mkdir -p ~/.config/hyprsync
echo 'bar_margin = 58' > ~/.config/hyprsync/config
```

## Cómo funciona

1. `hyprctl monitors all -j` + `hyprctl workspaces -j` → snapshot completo.
2. Modo **duplicar**: `hyprctl keyword monitor HDMI-A-1,...,mirror,eDP-1` (en vivo, sin `reload`).
3. Modo **extender**: reaplica las reglas guardadas y devuelve cada workspace a su monitor con `moveworkspacetomonitor`.
4. Todo cambio se escribe en el journal **antes** de aplicarse, con lock y escritura atómica.

**Backends** (`--backend auto|hyprctl|omarchy`): `auto` usa el CLI de Omarchy si existe y si no usa `hyprctl` puro. Puedes forzar `hyprctl` con `HYPRSYNC_BACKEND=hyprctl` si prefieres cero recargas de config en Omarchy.

## Deshacerlo todo

- Desde terminal: `hyprsync undo --all`.
- Para llevar el sistema a como estaba **antes de instalar**:

```bash
./deshaz-todo.sh            # restaura pantalla + desinstala, conserva el repo
./deshaz-todo.sh --purge    # además borra la carpeta local
./deshaz-todo.sh --remote   # además borra el repo de GitHub
```

Si le dices **"Deshaz todo"** al agente que hizo la instalación, tiene que ejecutar `./deshaz-todo.sh --remote --yes` (pantalla, archivos y repo remoto vueltos a su estado original).

## Desarrollo

```bash
python3 -m pytest -q       # usa un hyprctl falso: no toca tu sesión
python3 -m hyprsync doctor # solo lectura
```

Ver más en [`docs/ARCH-OMARCHY.md`](docs/ARCH-OMARCHY.md), [`docs/FEDORA.md`](docs/FEDORA.md) y [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md).

## Licencia

MIT — Ricardo Castro, 2026.
