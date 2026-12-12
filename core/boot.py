"""Arranque común de los juegos de PyRepoArcade.

Cada juego llama a `prepare_assets(<id>)` y después a `create_app(<título>)`,
antes de crear cualquier entidad.

Los recursos se resuelven **por nombre** desde ``assets/``, que se organiza así::

    assets/shared/         recursos usados por varios juegos (una sola copia)
    assets/<id>/           recursos propios de cada juego

Ursina busca texturas y modelos de forma recursiva dentro de
``application.asset_folder``, así que apuntarla a ``assets/`` basta para que
``texture='bg1.png'`` o ``load_model('coin.bam')`` encuentren el archivo sin que
el código sepa en qué subcarpeta está. El audio, en cambio, se resuelve por el
*model path* de Panda3D, por eso también se añaden esas carpetas ahí.

Requisito: los nombres de archivo no pueden repetirse entre juegos (por eso los
fondos de cada juego llevan prefijo, p. ej. ``blastoff_bg2.png``).
"""

from __future__ import annotations

import os
from pathlib import Path

from panda3d.core import Filename, get_model_path

#: Raíz del repositorio (la carpeta que contiene core/, games/ y assets/).
ROOT = Path(__file__).resolve().parent.parent
GAMES_DIR = ROOT / 'games'
ASSETS_ROOT = ROOT / 'assets'
SHARED_ASSETS = ASSETS_ROOT / 'shared'

#: Modo depuración: muestra los contadores de Ursina (FPS, entidades).
DEBUG = os.environ.get('PYREPO_DEBUG') == '1'
#: Arranca la partida sin pasar por el menú (pruebas automáticas).
AUTOSTART = os.environ.get('PYREPO_AUTOSTART') == '1'
#: Si está definida, el juego guarda una captura y se cierra (tools/screenshot.py).
SCREENSHOT_PATH = os.environ.get('PYREPO_SCREENSHOT')
SCREENSHOT_DELAY = float(os.environ.get('PYREPO_SHOT_DELAY', '4'))


def add_asset_dir(path: Path) -> bool:
    """Añade una carpeta a la búsqueda de recursos de Panda3D."""
    if not path.is_dir():
        return False
    get_model_path().append_directory(Filename.from_os_specific(str(path)))
    return True


def prepare_assets(game_id: str) -> list[Path]:
    """Registra los assets del juego y los compartidos. Devuelve las carpetas añadidas."""
    candidates = (ASSETS_ROOT / game_id, SHARED_ASSETS)
    return [path for path in candidates if add_asset_dir(path)]


def create_app(title: str, *, size: tuple[int, int] = (1280, 720), fullscreen: bool = False):
    """Crea la ventana de Ursina con la configuración común de la arcade."""
    from ursina import Ursina, application

    app = Ursina(
        title=title,
        borderless=False,
        fullscreen=fullscreen,
        size=size,
        vsync=True,
        development_mode=DEBUG,   # sin el overlay de editor de Ursina
    )
    # Búsqueda recursiva de texturas y modelos: assets/<juego> y assets/shared.
    application.asset_folder = ASSETS_ROOT
    install_screenshot_hook()
    return app


def install_screenshot_hook() -> None:
    """Herramienta de desarrollo: guarda el framebuffer y cierra el juego.

    La usa ``tools/screenshot.py``; sólo se activa con PYREPO_SCREENSHOT.
    """
    if not SCREENSHOT_PATH:
        return

    from panda3d.core import Filename as PandaFilename
    from ursina import application, invoke

    def capture() -> None:
        try:
            application.base.win.saveScreenshot(
                PandaFilename.from_os_specific(SCREENSHOT_PATH)
            )
            print(f'CAPTURA: {SCREENSHOT_PATH}', flush=True)
        finally:
            application.quit()

    invoke(capture, delay=SCREENSHOT_DELAY)
