"""Plataformas — minijuego de PyRepoArcade.

Sube por plataformas móviles; la puntuación es la altura alcanzada.
Controles: flechas / A-D para moverse, espacio para saltar.
"""

import sys
from pathlib import Path

from ursina import *
from ursina.prefabs.platformer_controller_2d import PlatformerController2d
from random import random, randint, uniform
from math import sin

# Permite ejecutar el archivo directamente: python games/plataformas/game.py
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import boot

boot.prepare_assets('plataformas')
app = boot.create_app('PyRepoArcade · Plataformas')

# Jugador
player = PlatformerController2d(y=1, scale_y=1, color=color.white, texture='jugador.jpg', collider='box')
player.jump_height = 4
player.jump_duration = 0.5

# Cámara
camera.orthographic = True
camera.fov = 10
camera.add_script(SmoothFollow(target=player, offset=[0,1,-30], speed=8))

# Piso y paredes
ground = Entity(model='quad', y=-2, scale_x=30, scale_y=3, collider='box', color=color.white)
wall = Entity(model='quad', color=color.azure, scale=(1,100), x=-11.5, collider='box')
wall = Entity(model='quad', color=color.azure, scale=(1,100), x=11.5, collider='box')

# Listado de plataformas en movimiento
moving_platforms = []
next_platform_y = 15

# Clase que mueve las plataformas
class MoverPlatform(Entity):
    def __init__(self, x, y):
        super().__init__(
            model='quad',
            
            color=color.rgb(random(), random(), random()),
            scale=(5, 0.5),
            position=(x, y),
            collider='box'
        )
        self.base_x = x
        self.timer = random() * 3  # aleatorio para movimiento más variado

    def update(self):
        self.timer += time.dt
        self.x = self.base_x + sin(self.timer) * 2  # Movimiento oscilante

# Función para crear plataformas
last_x = None  # para llevar seguimiento del último valor X usado

def crear_platform(x, y):
    p = MoverPlatform(x, y)
    moving_platforms.append(p)

def generar_x_separado(min_dist=2):  # Espacio mínimo entre plataformas
    global last_x
    intentos = 0
    while True:
        new_x = uniform(-4, 4)  # Genera una posición X aleatoria
        if last_x is None or abs(new_x - last_x) >= min_dist:  # Asegura que no se repitan demasiado
            last_x = new_x
            return new_x
        intentos += 1
        if intentos > 10:  # Evita un bucle infinito
            return new_x  # Si no se logra en 10 intentos, regresa el valor

# Inicializar plataformas
for i in range(5):
    crear_platform(x=generar_x_separado(), y=i * 4)

# Texto de score
score_text = Text(
    text='Score: 0',
    position=(-0.4, 0.4),
    origin=(0, 0),
    scale=2,
    color=color.white
)

# Actualizar juego
_score_mostrado = None

def update():
    global next_platform_y, _score_mostrado

    # Aumentar el score según la altura (en el eje Y)
    score = int(player.y)  # El score es la posición Y del jugador, redondeado
    if score != _score_mostrado:
        _score_mostrado = score
        score_text.text = f'Score: {score}'

    # Generar plataformas si el jugador está cerca de la parte superior
    if player.y > next_platform_y - 10:
        for i in range(5):
            crear_platform(x=generar_x_separado(), y=next_platform_y)
            next_platform_y += 4  # Incrementar la altura para las siguientes plataformas

    # Las plataformas se mueven solas: Ursina ya llama a su update() cada frame.
    # (Llamarlo también aquí duplicaba su velocidad.)


if __name__ == '__main__':
    app.run()


