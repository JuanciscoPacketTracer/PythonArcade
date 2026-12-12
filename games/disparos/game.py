"""Juego de disparos — minijuego de PyRepoArcade.

Vista en primera persona con WASD; clic izquierdo para disparar a los blancos.
"""

import sys
from pathlib import Path

from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random
from random import randint

# Permite ejecutar el archivo directamente: python games/disparos/game.py
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import boot

boot.prepare_assets('disparos')
app = boot.create_app('PyRepoArcade · Juego de disparos')
Sky()
ground = Entity(model='plane', scale=(100,1,100), color=color.white.tint(-.20), texture='grass', texture_scale=(100,100), collider='box')
barrier = Entity(model='cube', scale=(20,2,0.5), color=color.orange, collider='box', x=0, z=2,  texture='brick')
wall1 = Entity(model='cube', scale=(20,12,1), color=color.white50, collider='box', x=0, z=-2,  texture='brick')
wall2 = Entity(model='cube', scale=(20,12,1), color=color.white50, collider='box', x=0, z=22,  texture='brick')
wall3 = Entity(model='cube', scale=(24,12,1), color=color.white50, collider='box', x=-10, z=10, rotation_y=90,  texture='brick')
wall4 = Entity(model='cube', scale=(24,12,1), color=color.white50, collider='box', x=10, z=10, rotation_y=90,  texture='brick')

bullets = []
moving_targets = []

for i in range(6):
    x = random.randrange(-9, 9, 2)
    y = random.randrange(1, 6, 1)
    z = random.randrange(3, 21, 2)
    moving_target = Entity(model='sphere', color=color.white, texture='t' + str(randint(1, 4)) + '.png', scale=(1,1,1), dx=0.05, position=(x,y,z), collider='box')
    moving_targets.append(moving_target)

gun = Entity(parent=camera, model='cube', color=color.gray, origin_y=-0.5, scale=(0.3,0.3,2), position=(0.3,-0.5,1.5), collider=None)
player = FirstPersonController(model='cube', y=0, origin_y=-5)
player.gun = gun

score = 0
score_text = Text(text=f'Score: {score}', position=(-0.85,0.45), scale=1.5, color=color.black, background=True)

shoot_sound = Audio('shoot.wav', autoplay=False)
hit_sound = Audio('hit.ogg', autoplay=False)

def input(key):
    global bullets
    if key == 'left mouse down' and player.gun:
        bullet = Entity(parent=gun, model='sphere', scale=.5, position=(0,0,1), speed=1, color=color.white, collider='box', texture='bullet.png')
        bullets.append(bullet)
        gun.blink(color.white)
        bullet.world_parent = scene
        shoot_sound.play()

def update():
    global score
    for m in moving_targets:
        m.x += m.dx
        if m.x > 9:
            m.x = 9
            m.dx = -abs(m.dx)
        if m.x < -9:
            m.x = -9
            m.dx = abs(m.dx)
    global bullets
    for b in bullets[:]:
        b.position += b.forward * 56 * time.dt
        hit_info = b.intersects()
        if hit_info.hit:
            if hit_info.entity in moving_targets:
                hit_info.entity.x = random.randrange(-9, 9, 2)
                hit_info.entity.y = random.randrange(1, 6, 1)
                hit_info.entity.z = random.randrange(3, 21, 2)
                score += 1
                score_text.text = f'Score: {score}'
                hit_sound.play()
                destroy(b)
                bullets.remove(b)
            else:
                destroy(b)
                bullets.remove(b)
        elif abs(b.x) > 50 or abs(b.y) > 50 or abs(b.z) > 50:
            destroy(b)
            bullets.remove(b)


if __name__ == '__main__':
    app.run()