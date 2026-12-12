"""Lanzador de línea de comandos de PyRepoArcade.

    python run.py              Lista los juegos disponibles
    python run.py blastoff     Ejecuta un juego

Cada juego se ejecuta en un proceso aparte a propósito: Ursina busca las
funciones `update` e `input` en el módulo ``__main__``, así que el juego tiene
que correr como ``__main__`` y no importado. Es además el mismo mecanismo que
usará el lanzador de la arcade.
"""

from __future__ import annotations

import argparse
import subprocess
import sys

from core import boot
from core.registry import GAMES, get

# La consola de Windows no siempre es UTF-8: evita que los acentos revienten.
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding='utf-8', errors='replace')
    except (AttributeError, OSError):
        pass


def list_games() -> None:
    print('Juegos en PyRepoArcade:\n')
    width_id = max(len(game.id) for game in GAMES)
    width_title = max(len(game.title) for game in GAMES)
    for game in GAMES:
        print(f'  {game.id:<{width_id}}  {game.title:<{width_title}}  {game.description}')
    print('\nUso: python run.py <id>')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog='run.py',
        description='Ejecuta un juego de PyRepoArcade.',
    )
    parser.add_argument('game', nargs='?', help='id del juego a ejecutar')
    args = parser.parse_args(argv)

    if not args.game:
        list_games()
        return 0

    info = get(args.game)
    if info is None:
        print(f'No existe el juego {args.game!r}.', file=sys.stderr)
        print(f'Disponibles: {", ".join(game.id for game in GAMES)}', file=sys.stderr)
        return 2

    script = info.path
    if not script.is_file():
        print(f'Falta el script del juego: {script}', file=sys.stderr)
        return 2

    return subprocess.run(
        [sys.executable, str(script)],
        cwd=str(boot.ROOT),
        check=False,
    ).returncode


if __name__ == '__main__':
    raise SystemExit(main())
