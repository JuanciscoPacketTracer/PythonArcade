"""BlastOff — minijuego de PyRepoArcade.

Atrapa diamantes y monedas, esquiva bombas y aprovéchate de los power-ups.
Cada bomba cuesta vidas; la partida termina cuando se acaban.

Controles:
    flechas         mover al personaje
    ENTER / ESPACIO empezar
    ESC             pausa (y salir desde el menú)
    R               reiniciar
"""

from __future__ import annotations

import sys
from pathlib import Path
from random import randint, uniform

# Permite ejecutar el archivo directamente: python games/blastoff/game.py
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import boot

from ursina import (
    Audio,
    Entity,
    Text,
    application,
    camera,
    clamp,
    color,
    held_keys,
    window,
)
from ursina import time as utime

# --- Configuración ---------------------------------------------------------

GAME_TITLE = 'PyRepoArcade · BlastOff'
GAME_VERSION = '0.2.0'

PLAY_X = (-6.5, 6.5)
PLAY_Y = (-3.9, 3.9)
MOVE_SPEED = 9.0
SPAWN_X = (-5.6, 5.6)
SPAWN_Y = (4.2, 7.8)
DESPAWN_Y = -6.0

#: Altura visible del mundo en unidades (la cámara es ortográfica).
VIEW_HEIGHT = 14.0
#: Sobrecaptura del fondo para recortar los bordes duros de la ilustración.
BACKGROUND_OVERFILL = 1.18

MAGNET_DURATION = 5.0
SLOW_DURATION = 5.0
MAGNET_RADIUS = 12.0
MAGNET_PULL = 8.0
SLOW_FACTOR = 0.4

STARTING_LIVES = 3
INVULNERABLE_TIME = 1.2

MAX_MULTIPLIER = 5
CATCHES_PER_MULTIPLIER = 8

STAGE_THRESHOLDS = (0, 200, 1000, 2000)
STAGE_PLAYER = ('basket0.png', 'basket1.png', 'basket2.png', 'basket3.png')
STAGE_BACKGROUNDS = ('bg1.png', 'blastoff_bg2.png', 'blastoff_bg3.png', 'blastoff_bg4.png')

# (tipo, puntos, vidas que quita, rango de velocidad de caída)
DIAMONDS = ('diamond', 5, 0, (0.9, 2.5))
COINS = ('coin', 1, 0, (0.7, 2.2))
LIGHT_BOMBS = ('bomb_light', 0, 1, (0.8, 2.4))
HEAVY_BOMBS = ('bomb_heavy', 0, 2, (0.6, 2.0))

MENU, PLAYING, PAUSED, GAMEOVER = 'menu', 'playing', 'paused', 'gameover'


def clamp_to_playfield(entity: Entity) -> None:
    entity.x = clamp(entity.x, *PLAY_X)
    entity.y = clamp(entity.y, *PLAY_Y)


def overlaps(a: Entity, b: Entity) -> bool:
    """Solapamiento de cajas alineadas en 2D.

    Mucho más barato que `Entity.intersects`, que hace un recorrido de colisiones
    completo por cada objeto y por cada frame.
    """
    return (
        abs(a.x - b.x) * 2 < (a.scale_x + b.scale_x)
        and abs(a.y - b.y) * 2 < (a.scale_y + b.scale_y)
    )


class Falling(Entity):
    """Objeto que cae: diamante, moneda, bomba o power-up."""

    def __init__(self, texture: str, kind: str, points: int, lives_cost: int, speed_range: tuple):
        super().__init__(model='quad', texture=texture, z=-0.1)
        self.kind = kind
        self.points = points
        self.lives_cost = lives_cost
        self.speed_range = speed_range
        self.fall_speed = uniform(*speed_range)
        self.respawn()

    def respawn(self) -> None:
        """Coloca el objeto arriba, en una columna aleatoria.

        No se evita la columna del jugador a propósito: si las bombas nunca
        cayeran sobre él, quedarse quieto sería la estrategia óptima. La altura
        de aparición (4.2 a 7.8) da tiempo de sobra para reaccionar.
        """
        self.x = uniform(*SPAWN_X)
        self.y = uniform(*SPAWN_Y)
        self.fall_speed = uniform(*self.speed_range)


class BlastOffGame:
    def __init__(self) -> None:
        self.state = MENU
        self.score = 0
        self.best = 0
        self.catches = 0
        self.lives = STARTING_LIVES
        self.invulnerable = 0.0
        self.magnet_timer = 0.0
        self.slow_timer = 0.0
        self.stage = 0

        self.background = Entity(
            model='quad', texture=STAGE_BACKGROUNDS[0], position=(0, 0, 2)
        )
        self.fit_background()
        self.player = Entity(
            model='quad',
            texture=STAGE_PLAYER[0],
            position=(0, -3.4, -0.2),
            scale=(1.5, 1.5),
        )

        self.items: list[Falling] = []
        for _ in range(12):
            self.items.append(Falling(f'diamond{randint(1, 7)}.png', *DIAMONDS))
        for _ in range(12):
            self.items.append(Falling('coin.png', *COINS))
        for _ in range(4):
            self.items.append(Falling(f'b{randint(3, 4)}.png', *LIGHT_BOMBS))
        for _ in range(8):
            self.items.append(Falling(f'b{randint(1, 2)}.png', *HEAVY_BOMBS))
        self.powerups = [
            Falling('magnet.png', 'magnet', 0, 0, (0.6, 1.8)),
            Falling('slow.png', 'slow', 0, 0, (0.6, 1.8)),
        ]

        # --- sonidos (precargados: nunca se instancian en el bucle) ---
        self.sounds = {
            'coin': Audio('bell.ogg', autoplay=False),
            'bomb_light': Audio('bomb1.ogg', autoplay=False),
            'bomb_heavy': Audio('bomb2.ogg', autoplay=False),
            'power': Audio('power.wav', autoplay=False),
            'over': Audio('end.ogg', autoplay=False),
        }

        # --- HUD ---
        self.score_text = Text('', position=(-0.85, 0.45), scale=1.6, color=color.yellow,
                               background=True, parent=camera.ui)
        self.best_text = Text('', position=(-0.85, 0.37), scale=1.1, color=color.rgb(215, 215, 215),
                              background=True, parent=camera.ui)
        self.lives_text = Text('', position=(-0.85, 0.29), scale=1.1, color=color.rgb(255, 120, 120),
                               background=True, parent=camera.ui)
        self.combo_text = Text('', position=(-0.85, 0.21), scale=1.1, color=color.orange,
                               background=True, parent=camera.ui)
        self.power_text = Text('', position=(-0.85, 0.13), scale=1.1, color=color.cyan,
                               background=True, parent=camera.ui)
        self._hud_cache: dict[str, str] = {}

        self.title_text = Text(
            'BLASTOFF', origin=(0, 0), scale=3, color=color.white,
            position=(0, 0.25), background=True,
        )
        self.hint_text = Text(
            'ENTER para empezar\n'
            'Atrapa diamantes y monedas, esquiva las bombas\n'
            'Flechas para mover  ·  ESC pausa',
            origin=(0, 0), scale=1.2, color=color.white, position=(0, -0.15), background=True,
        )
        self.pause_text = Text('PAUSA', origin=(0, 0), scale=2, color=color.white,
                               position=(0, 0.1), background=True, enabled=False)

        self.update_hud()

    def fit_background(self) -> None:
        """Ajusta el fondo al área visible exacta (la cámara es ortográfica)."""
        height = VIEW_HEIGHT * BACKGROUND_OVERFILL
        self.background.scale = (height * window.aspect_ratio, height)

    # --- ciclo de partida -------------------------------------------------

    def start(self) -> None:
        self.state = PLAYING
        self.score = 0
        self.catches = 0
        self.lives = STARTING_LIVES
        self.invulnerable = 0.0
        self.magnet_timer = 0.0
        self.slow_timer = 0.0
        self.stage = -1
        self.apply_stage()
        self.player.texture = STAGE_PLAYER[0]
        self.player.position = (0, -3.4, -0.2)
        self.player.visible = True
        for item in self.items + self.powerups:
            item.enabled = True
            item.respawn()
        self.title_text.enabled = False
        self.hint_text.enabled = False
        self.pause_text.enabled = False
        self.update_hud()

    def end_run(self) -> None:
        self.state = GAMEOVER
        self.best = max(self.best, self.score)
        self.sounds['over'].play()
        self.title_text.text = 'FIN DE LA PARTIDA'
        self.title_text.enabled = True
        self.hint_text.text = (
            f'Puntuación: {self.score}   ·   Récord: {self.best}\n'
            'ENTER o R para volver a jugar  ·  ESC para salir'
        )
        self.hint_text.enabled = True
        self.update_hud()

    def toggle_pause(self) -> None:
        if self.state == PLAYING:
            self.state = PAUSED
            self.pause_text.text = 'PAUSA\nESC para continuar'
            self.pause_text.enabled = True
        elif self.state == PAUSED:
            self.state = PLAYING
            self.pause_text.enabled = False

    def on_key(self, key: str) -> None:
        if key == 'escape':
            if self.state in (MENU, GAMEOVER):
                application.quit()
            else:
                self.toggle_pause()
        elif key in ('enter', 'space'):
            if self.state in (MENU, GAMEOVER):
                self.start()
        elif key == 'r' and self.state != MENU:
            self.start()

    # --- progresión -------------------------------------------------------

    def difficulty(self) -> float:
        """De 0 a 1 según lo lejos que esté la puntuación del último umbral."""
        return min(1.0, max(0.0, self.score) / 1500.0)

    def stage_for_score(self) -> int:
        stage = 0
        for index, threshold in enumerate(STAGE_THRESHOLDS):
            if self.score >= threshold:
                stage = index
        return stage

    def apply_stage(self) -> None:
        stage = self.stage_for_score()
        if stage == self.stage:
            return
        self.stage = stage
        self.player.texture = STAGE_PLAYER[stage]
        self.background.texture = STAGE_BACKGROUNDS[stage]

    def power_duration(self, base: float) -> float:
        """Los power-ups duran un poco menos a medida que sube la dificultad."""
        return max(3.0, base - self.difficulty() * 2.0)

    # --- bucle ------------------------------------------------------------

    def move_player(self, dt: float) -> None:
        self.player.x += (held_keys['right arrow'] - held_keys['left arrow']) * dt * MOVE_SPEED
        self.player.y += (held_keys['up arrow'] - held_keys['down arrow']) * dt * MOVE_SPEED
        clamp_to_playfield(self.player)

    def fall_factor(self) -> float:
        scale = 1.0 + self.difficulty() * 1.5
        if self.slow_timer > 0:
            scale *= SLOW_FACTOR
        return scale

    def update_items(self, dt: float) -> None:
        factor = self.fall_factor()
        for item in self.items:
            item.y -= item.fall_speed * factor * dt

            if self.magnet_timer > 0 and item.kind in ('diamond', 'coin'):
                offset = self.player.position - item.position
                if offset.length() < MAGNET_RADIUS:
                    item.position += offset.normalized() * MAGNET_PULL * dt

            if item.y < DESPAWN_Y:
                item.respawn()
                continue

            if not overlaps(self.player, item):
                continue

            if item.lives_cost:
                self.hit_bomb(item)
            else:
                self.collect(item)

    def update_powerups(self, dt: float) -> None:
        factor = self.fall_factor()
        for power in self.powerups:
            if not power.enabled:
                continue
            power.y -= power.fall_speed * factor * dt
            if power.y < DESPAWN_Y:
                power.respawn()
                continue
            if overlaps(self.player, power):
                self.collect_powerup(power)
                power.respawn()

    # --- eventos ----------------------------------------------------------

    def collect(self, item: Falling) -> None:
        self.catches += 1
        points = item.points * self.multiplier()
        self.score += points
        self.sounds['coin'].play()
        self.flash_score()
        item.respawn()

    def hit_bomb(self, item: Falling) -> None:
        item.respawn()
        if self.invulnerable > 0:
            return
        self.lives -= item.lives_cost
        self.catches = 0
        self.sounds[item.kind].play()
        camera.shake(duration=0.2, magnitude=0.15)
        self.invulnerable = INVULNERABLE_TIME
        if self.lives <= 0:
            self.lives = 0
            self.end_run()

    def collect_powerup(self, power: Falling) -> None:
        self.sounds['power'].play()
        duration = self.power_duration(
            MAGNET_DURATION if power.kind == 'magnet' else SLOW_DURATION
        )
        if power.kind == 'magnet':
            self.magnet_timer = duration
        else:
            self.slow_timer = duration

    def multiplier(self) -> int:
        return min(MAX_MULTIPLIER, 1 + self.catches // CATCHES_PER_MULTIPLIER)

    def flash_score(self) -> None:
        self.score_text.color = color.white
        self.score_text.animate_color(color.yellow, duration=0.25)

    def update_hud(self) -> None:
        self.set_text('score', self.score_text, f'Puntos: {self.score}')
        self.set_text('best', self.best_text, f'Récord: {self.best}')
        self.set_text('lives', self.lives_text, f'Vidas: {self.lives}')
        multiplier = self.multiplier()
        self.set_text('combo', self.combo_text, f'Combo x{multiplier}' if multiplier > 1 else '')
        powers = []
        if self.magnet_timer > 0:
            powers.append(f'Imán {self.magnet_timer:.0f}s')
        if self.slow_timer > 0:
            powers.append(f'Lento {self.slow_timer:.0f}s')
        self.set_text('power', self.power_text, '  ·  '.join(powers))

    def set_text(self, key: str, widget: Text, value: str) -> None:
        """Reescribir un Text es caro: sólo se hace cuando el valor cambia."""
        if self._hud_cache.get(key) != value:
            self._hud_cache[key] = value
            widget.text = value

    def update(self, dt: float) -> None:
        if self.state == MENU:
            if boot.AUTOSTART:
                self.start()
            return
        if self.state != PLAYING:
            return

        self.move_player(dt)
        self.update_items(dt)
        self.update_powerups(dt)
        self.magnet_timer = max(0.0, self.magnet_timer - dt)
        self.slow_timer = max(0.0, self.slow_timer - dt)
        self.invulnerable = max(0.0, self.invulnerable - dt)
        # Parpadeo mientras dura la invulnerabilidad.
        visible = not (self.invulnerable > 0 and int(self.invulnerable * 12) % 2 == 0)
        if self.player.visible != visible:
            self.player.visible = visible
        self.apply_stage()
        self.update_hud()


GAME: BlastOffGame | None = None


def update() -> None:
    if GAME is not None:
        GAME.update(utime.dt)


def input(key: str) -> None:  # noqa: A001 - nombre requerido por Ursina
    if GAME is not None:
        GAME.on_key(key)


def main() -> None:
    global GAME
    boot.prepare_assets('blastoff')
    app = boot.create_app(GAME_TITLE)
    window.color = color.rgb(12, 14, 24)
    camera.orthographic = True
    camera.fov = VIEW_HEIGHT
    GAME = BlastOffGame()
    app.run()


if __name__ == '__main__':
    main()
