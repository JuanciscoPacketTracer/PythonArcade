from ursina import *
from random import uniform, randint
from time import time as system_time

app = Ursina()
background = Entity(
    model='quad',
    texture='bg1.png',
    scale=(20, 8),
    position=(-2, 0, 0)
)
basket_dx = 10
score = 0
magnet_active = False
slow_active = False
magnet_end_time = 0
slow_end_time = 0
score_text = Text(text=f"Score: {score}", position=(-0.7, 0.45), origin=(0, 0), scale=2, color=color.yellow, background=True)
basket = Entity(model='quad', texture='basket0.png', position=(0, -3.5, -0.1), collider='box')

class Target(Entity):
    def __init__(self, img):
        super().__init__()
        self.model = 'quad'
        self.texture = img
        self.position = (uniform(-5, 5), uniform(4, 10), -0.1)
        self.collider = 'box'
        self.dy = uniform(-0.5, -3)
class PowerUp(Entity):
    def __init__(self, type_):
        super().__init__()
        self.model = 'quad'
        self.texture = f'{type_}.png'
        self.position = (uniform(-5, 5), uniform(4, 10), -0.1)
        self.collider = 'box'
        self.dy = uniform(-0.5, -2)
        self.type = type_
diamonds, coins, bombs, bombs2, powerups = [], [], [], [], []

for i in range(15):
    diamonds.append(Target('diamond' + str(randint(1, 7)) + '.png'))
    coins.append(Target('coin.png'))
for i in range(5):
    bombs.append(Target('b' + str(randint(3, 4)) + '.png'))
for i in range(10):
    bombs2.append(Target('b' + str(randint(1, 2)) + '.png'))
for i in range(1):
    powerups.append(PowerUp('magnet'))
    powerups.append(PowerUp('slow'))
def update():
    global score, magnet_active, slow_active, magnet_end_time, slow_end_time
    basket.x += held_keys['right arrow'] * time.dt * basket_dx
    basket.x -= held_keys['left arrow'] * time.dt * basket_dx
    basket.y += held_keys['up arrow'] * time.dt * basket_dx
    basket.y -= held_keys['down arrow'] * time.dt * basket_dx
    basket.x = clamp(basket.x, -6, 6)
    current_time = system_time()
    if magnet_active and current_time > magnet_end_time:
        magnet_active = False
    if slow_active and current_time > slow_end_time:
        slow_active = False
    for lst, points, sound_file in [(diamonds, 5, 'bell.ogg'), (coins, 1, 'bell.ogg')]:
        for item in lst:
            speed = item.dy * (0.4 if slow_active else 1)
            item.y += time.dt * speed
            if magnet_active:
                direction = (basket.position - item.position).normalized() * time.dt * 1
                item.position += direction
            if item.y < -5:
                item.position = (uniform(-5, 5), uniform(4, 10), -0.1)
            if basket.intersects(item).hit:
                Audio(sound_file)
                score += points
                item.position = (uniform(-5, 5), uniform(4, 10), -0.1)
    for bomb in bombs:
        speed = bomb.dy * (0.4 if slow_active else 1)
        bomb.y += time.dt * speed
        if bomb.y < -5:
            bomb.position = (uniform(-5, 5), uniform(4, 10), -0.1)
        if basket.intersects(bomb).hit:
            Audio('bomb1.ogg')
            score -= 10
            bomb.position = (uniform(-5, 5), uniform(4, 10), -0.1)
    for bomb2 in bombs2:
        speed = bomb2.dy * (0.4 if slow_active else 1)
        bomb2.y += time.dt * speed
        if bomb.y < -5:
            bomb2.position = (uniform(-5, 5), uniform(4, 10), -0.1)
        if basket.intersects(bomb2).hit:
            Audio('bomb2.ogg')
            score -= 50
            bomb2.position = (uniform(-5, 5), uniform(4, 10), -0.1)
    for power in powerups:
        speed = power.dy * (0.4 if slow_active else 1)
        power.y += time.dt * speed
        if power.y < -5:
            power.position = (uniform(-5, 5), uniform(4, 10), -0.1)
        if basket.intersects(power).hit:
            Audio('power.wav')
            if power.type == 'magnet':
                magnet_active = True
                magnet_end_time = current_time + 5
            elif power.type == 'slow':
                slow_active = True
                slow_end_time = current_time + 5
            power.position = (uniform(-5, 5), uniform(4, 10), -0.1)
    score_text.text = f"Score: {score}"
    if score < 0:
        Text(text='Juego Terminado', origin=(0, 0), scale=2, color=color.red, background=True)
        Audio('end.ogg')
        application.pause()
    if score > 200:
        basket.texture =  'basket1.png'
        basket.scale = (1,1)
        background.texture = 'bg2.png'
    if score > 1000:
        basket.texture =  'basket2.png'
        basket.scale = (2,2)
        background.texture = 'bg3.png'
    if score > 2000:
        basket.texture =  'basket3.png'
        basket.scale = (3,3)
        background.texture = 'bg4.png'
app.run()


