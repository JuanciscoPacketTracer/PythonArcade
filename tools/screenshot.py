"""Captura una imagen de un juego de PyRepoArcade para revisión visual.

Lanza el juego como un proceso normal (así es `__main__` y Ursina funciona igual
que al jugar), le pide por variables de entorno que se capture a sí mismo y espera
a que termine. El PNG lo guarda Panda3D desde el framebuffer, de modo que funciona
aunque la ventana esté tapada.

Uso:
    python tools/screenshot.py blastoff shots/blastoff.png
    python tools/screenshot.py blastoff shots/menu.png --menu --delay 2
    python tools/screenshot.py escape_bosque shots/escape.png --delay 6
    python tools/screenshot.py --todos shots/       # captura todos los juegos
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.boot import ROOT
from core.registry import GAMES, get


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Captura una imagen de un juego de PyRepoArcade.')
    parser.add_argument('game', nargs='?', help='id del juego (ver python run.py)')
    parser.add_argument('out', nargs='?', default='shots', help='PNG de salida o carpeta destino')
    parser.add_argument('--delay', type=float, default=5.0,
                        help='Segundos que se deja correr el juego antes de capturar (5 por defecto).')
    parser.add_argument('--menu', action='store_true',
                        help='Capturar el menú: no se arranca la partida automáticamente.')
    parser.add_argument('--todos', action='store_true', help='Captura todos los juegos en la carpeta indicada.')
    return parser.parse_args()


def capture(game_id: str, out: Path, delay: float, menu: bool) -> bool:
    info = get(game_id)
    if info is None:
        print(f'No existe el juego {game_id!r}.', file=sys.stderr)
        return False
    if not info.path.is_file():
        print(f'Falta el script del juego: {info.path}', file=sys.stderr)
        return False

    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()

    env = {
        **os.environ,
        'PYREPO_SCREENSHOT': str(out),
        'PYREPO_SHOT_DELAY': str(delay),
    }
    if not menu:
        env['PYREPO_AUTOSTART'] = '1'

    try:
        result = subprocess.run(
            [sys.executable, str(info.path)],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=delay + 90,
        )
    except subprocess.TimeoutExpired:
        print(f'{game_id}: tiempo de espera agotado', file=sys.stderr)
        return False

    if result.returncode != 0:
        print(f'{game_id}: el juego terminó con código {result.returncode}', file=sys.stderr)
        tail = '\n'.join(result.stderr.strip().splitlines()[-10:])
        if tail:
            print(tail, file=sys.stderr)
        return False

    if not out.is_file():
        print(f'{game_id}: no generó la captura', file=sys.stderr)
        tail = '\n'.join(result.stderr.strip().splitlines()[-10:])
        if tail:
            print(tail, file=sys.stderr)
        return False

    print(f'CAPTURA OK: {out}  ({out.stat().st_size // 1024} KB)')
    return True


def main() -> int:
    args = parse_args()

    if args.todos:
        target_dir = Path(args.game or args.out or 'shots')
        results = [
            capture(game.id, target_dir / f'{game.id}.png', args.delay, args.menu)
            for game in GAMES
        ]
        return 0 if all(results) else 1

    if not args.game:
        print('Indica un juego: python tools/screenshot.py <id> [salida]', file=sys.stderr)
        print(f'Disponibles: {", ".join(game.id for game in GAMES)}', file=sys.stderr)
        return 2

    out = Path(args.out)
    if out.suffix.lower() != '.png':
        out = out / f'{args.game}.png'
    return 0 if capture(args.game, out, args.delay, args.menu) else 1


if __name__ == '__main__':
    raise SystemExit(main())
