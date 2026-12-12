"""Catálogo de juegos de PyRepoArcade.

Es la única fuente de verdad sobre qué juegos hay, cómo se llaman y dónde está
su código. La usan `run.py` hoy y el lanzador de la arcade (fase 2) después.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.boot import ROOT


@dataclass(frozen=True)
class GameInfo:
    id: str
    title: str
    script: str
    description: str
    #: Estado de depuración, para no prometer más de lo que hay.
    status: str = 'jugable'

    @property
    def path(self):
        return ROOT / self.script


GAMES: tuple[GameInfo, ...] = (
    GameInfo(
        id='blastoff',
        title='BlastOff',
        script='games/blastoff/game.py',
        description='Atrapa diamantes y monedas, esquiva las bombas y usa los power-ups.',
    ),
    GameInfo(
        id='escape_bosque',
        title='Escape del bosque',
        script='games/escape_bosque/game.py',
        description='Corre, salta y dispara por un bosque infinito de cubos.',
    ),
    GameInfo(
        id='disparos',
        title='Juego de disparos',
        script='games/disparos/game.py',
        description='Vista en primera persona: derriba los blancos que se mueven.',
    ),
    GameInfo(
        id='plataformas',
        title='Plataformas',
        script='games/plataformas/game.py',
        description='Sube por plataformas móviles; la altura es la puntuación.',
    ),
    GameInfo(
        id='obstaculos',
        title='Esquiva obstáculos',
        script='games/obstaculos/game.py',
        description='Muévete por una arena llena de cubos que rebotan.',
    ),
)


def get(game_id: str) -> GameInfo | None:
    """Devuelve la información del juego o None si no existe."""
    for game in GAMES:
        if game.id == game_id:
            return game
    return None


def ids() -> list[str]:
    return [game.id for game in GAMES]
