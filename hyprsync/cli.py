"""Command line entry point for Hyprsync."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

from . import __version__
from .core import Hyprsync, HyprsyncError, watch
from .journal import journal_path


def _text_status(status: dict[str, Any]) -> str:
    mode = "DUPLICAR" if status["mode"] == "mirror" else "EXTENDER (normal)"
    lines = [f"Modo actual: {mode}", f"Backend: {status['backend']}"]
    if status["internal"]:
        lines.append(f"Portátil: {status['internal']['name']} {status['internal']['mode']}")
    for ext in status["external"]:
        lines.append(f"Externo:  {ext['name']} {ext['mode']}")
    for mirror in status["mirrors"]:
        lines.append(f"Espejo:   {mirror['output']} ← {mirror['source']}")
    lines.append(f"Historial: {status['journal_entries']} estados guardados ({journal_path()})")
    return "\n".join(lines)


def _text_doctor(report: dict[str, Any]) -> str:
    lines = [f"Hyprland: {report['version']}", f"Modo: {report['mode']}"]
    lines += [f"  [{c['status']}] {c['check']}: {c['detail']}" for c in report["checks"]]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hyprsync",
        description="Win+P para Hyprland: duplica o extiende sin tocar tu config.",
    )
    parser.add_argument("--version", action="version", version=f"hyprsync {__version__}")
    parser.add_argument(
        "--dry-run", action="store_true", help="Muestra qué haría, sin cambiar nada."
    )
    parser.add_argument(
        "--backend",
        choices=("auto", "hyprctl", "omarchy"),
        default="auto",
        help="auto detecta Omarchy; hyprctl es el motor portable.",
    )
    parser.add_argument(
        "--no-notify", action="store_true", help="No envía notificaciones de escritorio."
    )
    parser.add_argument(
        "--no-focus", action="store_true", help="No restaura el foco al deshacer."
    )
    parser.add_argument(
        "--json", action="store_true", help="Salida en JSON (status y doctor)."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("status", help="Muestra el modo y los monitores.")
    commands.add_parser("mirror", help="Duplica el portátil en el proyector.")
    commands.add_parser("extend", help="Vuelve a workspaces por monitor.")
    commands.add_parser("toggle", help="Alterna entre duplicar y extender.")
    undo = commands.add_parser("undo", help="Restaura el estado anterior.")
    undo.add_argument("--all", action="store_true", help="Deshace toda la historia.")
    commands.add_parser("gui", help="Abre el popup anclado a la barra.")
    commands.add_parser("doctor", help="Diagnóstico de instalación.")
    watch_cmd = commands.add_parser("watch", help="Vuelve a extender si desconectan el HDMI.")
    watch_cmd.add_argument(
        "--seconds", type=float, default=None, help="Duración máxima (para pruebas)."
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.no_notify:
        os.environ["HYPRSYNC_NO_NOTIFY"] = "1"

    engine = Hyprsync(
        preference=args.backend,
        dry_run=args.dry_run,
        no_notify=args.no_notify,
        restore_focus=not args.no_focus,
    )

    try:
        if args.command == "status":
            status = engine.status()
            print(json.dumps(status, ensure_ascii=False, indent=2) if args.json else _text_status(status))
        elif args.command == "mirror":
            print(engine.mirror())
        elif args.command == "extend":
            print(engine.extend())
        elif args.command == "toggle":
            print(engine.toggle())
        elif args.command == "undo":
            print(engine.undo(all_entries=args.all))
        elif args.command == "gui":
            from .ui.popup import toggle

            toggle(engine)
        elif args.command == "doctor":
            report = engine.doctor()
            print(
                json.dumps(report, ensure_ascii=False, indent=2)
                if args.json
                else _text_doctor(report)
            )
            return 0 if report["all_ok"] else 1
        elif args.command == "watch":
            watch(engine, timeout=args.seconds)
        else:  # pragma: no cover
            build_parser().print_help()
            return 2
    except HyprsyncError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nCancelado.")
        return 130
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
