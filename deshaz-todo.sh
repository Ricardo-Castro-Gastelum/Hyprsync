#!/usr/bin/env bash
# "Deshaz todo": pantalla exacta como estaba + desinstalación + borrado opcional.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PURGE=0
REMOTE=0
YES=0

for arg in "$@"; do
  case "$arg" in
    --purge) PURGE=1 ;;
    --remote) REMOTE=1; PURGE=1 ;;
    --yes) YES=1 ;;
    -h | --help)
      echo "Uso: $0 [--purge] [--remote] [--yes]"
      echo "  (sin opciones) restaura pantalla y desinstala, conserva el repo"
      echo "  --purge        borra también esta carpeta"
      echo "  --remote       borra también el repo de GitHub (requiere --purge)"
      exit 0
      ;;
    *) echo "Opción desconocida: $arg" >&2; exit 2 ;;
  esac
done

if [[ $YES -eq 0 && $PURGE -eq 1 ]]; then
  echo "Esto borrará Hyprsync localmente$( [[ $REMOTE -eq 1 ]] && echo ' y en GitHub' ). ¿Continuar? [s/N]"
  read -r answer
  [[ ${answer,,} == s* ]] || { echo "Cancelado."; exit 1; }
fi

echo "1/3 Restaurando monitores y workspaces…"
if [[ -f $ROOT/bin/hyprsync ]]; then
  HYPRSYNC_NO_NOTIFY=1 python3 "$ROOT/bin/hyprsync" undo --all || echo "Aviso: no había nada que deshacer."
elif command -v hyprsync >/dev/null 2>&1; then
  HYPRSYNC_NO_NOTIFY=1 hyprsync undo --all || true
fi

echo "2/3 Desinstalando archivos…"

# Quitar el rebind que Hyprsync añadió a hyprland.lua (si sigue ahí).
python3 - <<'PY' >/dev/null 2>&1 || true
from pathlib import Path

path = Path.home() / ".config/hypr/hyprland.lua"
if path.exists():
    text = path.read_text(encoding="utf-8")
    marker = "-- Hyprsync (SUPER+P)"
    start = text.find(marker)
    if start != -1:
        end = text.find("\n\n-- Centro de notificaciones", start)
        if end == -1:
            end = text.find("\n\n", start + len(marker))
        if end != -1:
            path.write_text(text[:start] + text[end + 2 :], encoding="utf-8")
PY
rm -f "$HOME"/.config/hypr/*.bak.*-hyprsync
command -v hyprctl >/dev/null 2>&1 && hyprctl reload >/dev/null 2>&1 || true

[[ -f $ROOT/install.sh ]] && "$ROOT/install.sh" --uninstall

echo "3/3 Limpieza final…"
if [[ $REMOTE -eq 1 ]] && command -v gh >/dev/null 2>&1; then
  gh repo delete Ricardo-Castro-Gastelum/Hyprsync --yes >/dev/null 2>&1 \
    && echo "Repo de GitHub eliminado." \
    || echo "Aviso: no se pudo eliminar el repo remoto (bórralo a mano si quieres)."
fi

if [[ $PURGE -eq 1 ]]; then
  (cd /tmp && rm -rf "$ROOT")
  echo "Carpeta $ROOT eliminada. El sistema quedó como antes de Hyprsync."
else
  echo "Listo. La carpeta $ROOT se conserva para que puedas revisarla."
fi
