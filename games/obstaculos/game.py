"""Esquiva obstáculos — minijuego de PyRepoArcade.

Muévete por una arena con cubos que rebotan sin chocar con ellos.
Controles: WASD.
"""

import sys
from pathlib import Path

from ursina import *
from random import random, randint, uniform

# Permite ejecutar el archivo directamente: python games/obstaculos/game.py
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import boot

boot.prepare_assets('obstaculos')
app = boot.create_app('PyRepoArcade · Esquiva obstáculos')


class Obstaculo(Entity):
    def __init__(self, **kwargs):
        super().__init__(model='cube', scale=1, collider='box', **kwargs)
        self.direccion = Vec3(uniform(-1, 1), 0, uniform(-1, 1)).normalized() * 0.5
        self.cambiar_direccion()

    def cambiar_direccion(self):
        # Puede llegar aquí después de que el obstáculo haya sido destruido.
        if not self.enabled:
            return
        self.direccion = Vec3(uniform(-1, 1), 0, uniform(-1, 1)).normalized() * 0.5
        invoke(self.cambiar_direccion, delay=2)

    def mover(self):
        self.position += self.direccion * time.dt

        if abs(self.x) >= 9.5:
            self.direccion.x *= -1
        if abs(self.z) >= 9.5:
            self.direccion.z *= -1


POS_INICIAL = Vec3(0, 1, 0)
player = Entity(
    model='quad',
    texture='jugador.jpg',
    scale=1,
    position=Vec3(POS_INICIAL),
    collider='box'
)

floor_size = 20
for x in range(-floor_size//2, floor_size//2):
    for z in range(-floor_size//2, floor_size//2):
        tile = Entity(
            model='quad',
            position=(x, 0, z),
            rotation_x=90,
            scale=1,
            texture='grass.jpg',  # Usando la imagen de textura 'grass.jpg'
        )

camera.position = (0, 10, -20)
camera.rotation_x = 30

obstaculos = []

def generar_obstaculos():
    # Borrar los anteriores si existen
    for o in obstaculos:
        destroy(o)
    obstaculos.clear()

    cantidad_obstaculos = randint(12, 20)
    for _ in range(cantidad_obstaculos):
        while True:
            x = uniform(-9, 9)
            z = uniform(-9, 9)
            distancia = ((x - POS_INICIAL.x)**2 + (z - POS_INICIAL.z)**2)**0.5
            if distancia > 2:  # Evita que estén demasiado cerca del jugador
                break
        color_aleatorio = color.rgb(random(), random(), random())
        obstaculo = Obstaculo(
            color=color_aleatorio,
            position=(x, 0.5, z)
            )
        obstaculos.append(obstaculo)

generar_obstaculos()

mensaje= Text('', origin=(0,0), scale=2, color=color.red, y=0.4)

def update():
    speed = 5 * time.dt
    if held_keys['w']:
        player.z += speed
    if held_keys['s']:
        player.z -= speed
    if held_keys['a']:
        player.x -= speed
    if held_keys['d']:
        player.x += speed
    for obstaculo in obstaculos[:]:
        if player.intersects(obstaculo).hit:
            mensaje.text = 'Chocaste con un obstáculo'
            player.position = Vec3(POS_INICIAL)   # copia: si no, se movería POS_INICIAL
            generar_obstaculos()  # Genera nuevos obstáculos
            invoke(lambda: mensaje.disable(), delay=1)
            mensaje.enable()
            break   # la lista cambió: no seguir recorriéndola
    for obstaculo in obstaculos:
        obstaculo.mover()


if __name__ == '__main__':
    app.run()
