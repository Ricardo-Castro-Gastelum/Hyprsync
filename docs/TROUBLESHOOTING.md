# Solución de problemas

## "No hay monitores activos para duplicar"

Conecta el HDMI y comprueba:

```bash
hyprctl monitors all
hyprsync doctor
```

Si el proyector aparece como `disabled`, Hyprsync no lo fuerza: habilítalo primero desde tu config o desde el panel de monitor.

## El proyector tiene otra resolución

Hyprsync usa el modo del monitor de origen para que la duplicación sea exacta. Si el proyector no soporta ese modo, Hyprland elegirá el más cercano. Puedes fijar un modo común en tu config y volver a ejecutar `hyprsync mirror`.

## Los workspaces no volvieron a su monitor

Algunas reglas `workspace=...,monitor:...` pueden reposicionarlos después de la restauración. Comprueba:

```bash
hyprctl workspaces -j
hyprsync undo --all
```

El journal está en `~/.local/state/hyprsync/journal.json`; si lo borras, Hyprsync perderá la memoria del layout original.

## El popup no abre

```bash
hyprsync doctor | grep 'popup GTK'
```

En Arch: `sudo pacman -S python-gobject gtk-layer-shell`.
En Fedora: `sudo dnf install python3-gobject gtk-layer-shell`.

Si usas GTK4 en tu sesión, el popup sigue siendo GTK3 (gtk-layer-shell está construido sobre GTK3), convive sin problema.

## El popup aparece mal colocado

Ajusta el margen superior al alto de tu barra:

```bash
mkdir -p ~/.config/hyprsync
echo 'bar_margin = 58' > ~/.config/hyprsync/config
```

## Quiero volver exactamente a como estaba

```bash
hyprsync undo --all
./deshaz-todo.sh            # y desinstalar
./deshaz-todo.sh --remote   # y borrar también el repo de GitHub
```
