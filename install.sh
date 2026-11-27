#!/usr/bin/env bash
# Instala Hyprsync en ~/.local sin tocar la configuración de Hyprland/Omarchy.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN="$HOME/.local/bin/hyprsync"
LIB="$HOME/.local/lib/hyprsync"
DESKTOP="$HOME/.local/share/applications/hyprsync.desktop"
STATE_DIR="$HOME/.local/state/hyprsync"
MANIFEST="$STATE_DIR/installed.json"

if [[ ${1:-} == "--uninstall" ]]; then
  if [[ -f $BIN ]]; then
    echo "Restaurando la pantalla antes de desinstalar…"
    HYPRSYNC_NO_NOTIFY=1 python3 "$BIN" undo --all >/dev/null 2>&1 || true
  fi
  rm -f "$BIN" "$DESKTOP" "$MANIFEST"
  rm -rf "$LIB"
  echo "Hyprsync desinstalado. Tu config de Hyprland no se modificó."
  exit 0
fi

mkdir -p "$(dirname "$BIN")" "$(dirname "$DESKTOP")" "$(dirname "$LIB")" "$STATE_DIR"
install -Dm755 "$SRC/bin/hyprsync" "$BIN"
rm -rf "$LIB"
cp -R "$SRC/hyprsync" "$LIB"
find "$LIB" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

cat >"$DESKTOP" <<'EOF'
[Desktop Entry]
Name=Hyprsync
Comment=Duplicar o extender la pantalla en Hyprland
Exec=hyprsync gui
Type=Application
Categories=System;Settings;
NoDisplay=true
EOF

cat >"$MANIFEST" <<EOF
{
  "installed_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "files": ["$BIN", "$DESKTOP", "$LIB"]
}
EOF

echo "✓ Instalado: $BIN"
echo
echo "Añade esto a tu config de Hyprland (no lo hacemos automáticamente):"
echo "  bind = \$mainMod + P, exec, hyprsync gui"
echo
echo "Comprobación rápida: hyprsync doctor"
