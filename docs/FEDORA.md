# Fedora

## Requisitos

```bash
sudo dnf install python3 python3-gobject gtk-layer-shell hyprland libnotify
```

`gtk-layer-shell` trae el typelib `GtkLayerShell-0.1` que usa el popup. Comprueba el entorno con:

```bash
hyprsync doctor
```

## Instalación

```bash
git clone https://github.com/Ricardo-Castro-Gastelum/Hyprsync.git
cd Hyprsync
./install.sh
```

El instalador deja el binario en `~/.local/bin` y la librería en `~/.local/lib/hyprsync`; no toca `/etc` ni tu config de Hyprland.

## RPM / COPR

`packaging/hyprsync.spec` es `noarch` y declara las dependencias anteriores. Se puede construir con:

```bash
dnf install rpm-build
rpmbuild -ba packaging/hyprsync.spec
```

Para COPR, sube el spec y el tarball del release `v0.1.0`.

## Keybind

En tu `~/.config/hypr/hyprland.conf` (o el archivo de binds que uses):

```ini
bind = $mainMod + P, exec, hyprsync gui
```

En Fedora no existe el backend de Omarchy, así que Hyprsync usa `hyprctl` directo: no hay `reload` de configuración y los workspaces se restauran desde el journal.
