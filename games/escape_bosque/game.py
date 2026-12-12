import sys
from pathlib import Path

from ursina import *
from ursina.lights import AmbientLight, DirectionalLight
from random import choice, randint, random
from perlin_noise import PerlinNoise
from math import radians, sin, cos

# Permite ejecutar el archivo directamente: python games/escape_bosque/game.py
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import boot

# === CONFIGURACIÓN GENERAL ===
WINDOW_TITLE = "PyRepoArcade · Escape del bosque"

# Los recursos se buscan por nombre en games/escape_bosque/assets y shared/assets.
boot.prepare_assets('escape_bosque')
app = boot.create_app(WINDOW_TITLE, size=(1280, 720))
AREA_WIDTH = 10
GROUND_TEXTURES = [f'g{i}.png' for i in range(1, 13)]
INITIAL_SPEED = 6
SPEED_INCREMENT = 0.4
SPEED_INCREASE_INT = 10
PLAYER_MOVE_SPEED = 6
JUMP_FORCE = 8
GRAVITY = 19
BASE_SPAWN_OBS = 1.6
BASE_SPAWN_COIN = 1.8
BASE_SPAWN_POWER = 0.8
FIREBALL_SPEED = 18
STAGE_DAMAGES = [1, 2, 3, 4]

# === DURACIONES DE PODERES ===
MAGNET_DURATION = 5
SHIELD_DURATION = 10
SLOWMO_DURATION = 5
INVINCIBLE_TIME = 2
SODA_DURATION = 4

# === TERRENO ===
NOISE_SCALE = 0.3
HEIGHT_AMPLITUDE = 1.6
noise_gen = PerlinNoise(octaves=2)

# === COLORES Y MODELOS ===
PLAYER_COLOR = color.orange
GROUND_COLOR = color.white
OBSTACLE_COLOR = color.red
MOVING_OBS_COLOR = color.orange
COIN_COLOR = color.yellow
MAGNET_COLOR = color.gray
SHIELD_COLOR = color.white
SLOWMO_COLOR = color.yellow
WATER_COLOR = color.rgb(140, 190, 255)

# Modelos comprimidos .bam: mismo contenido que los .obj pero cargan mucho más rápido.
# Los .obj originales quedan en assets/models_src/ por si hay que regenerarlos.
coin_model = load_model('coin.bam')
magnet_model = load_model('magnet.bam')
soda_model = load_model('soda.bam')

player_stages = [
    {'model': load_model('c1.bam'), 'color': color.orange, 'scale': 0.5, 'score': 0},
    {'model': load_model('c2.bam'), 'color': color.red,    'scale': 0.6, 'score': 250},
    {'model': load_model('c3.bam'), 'color': color.orange, 'scale': 0.5, 'score': 650},
    {'model': load_model('c4.bam'), 'color': color.black,  'scale': 0.6, 'score': 1000}
]

stages = [
    {'score': 0,    'player': player_stages[0], 'bg': 'bg1.png', 'music': 'm1.mp3'},
    {'score': 300,  'player': player_stages[1], 'bg': 'escape_bg2.png', 'music': 'm2.ogg'},
    {'score': 750,  'player': player_stages[2], 'bg': 'escape_bg3.png', 'music': 'm3.mp3'},
    {'score': 1500, 'player': player_stages[3], 'bg': 'escape_bg4.png', 'music': 'm4.mp3'}
]

STATE_MENU, STATE_PLAYING, STATE_PAUSED, STATE_GAMEOVER = 0, 1, 2, 3
state = STATE_MENU

SLOWMO_FACTOR = 0.5
SODA_FACTOR = 1.6
WATER_FACTOR = 0.7


class SpeedController:
    """Velocidad de avance calculada a partir de una base y varios modificadores.

    Antes se multiplicaba y dividía el valor vigente (`speed *= 0.5` / `*= 2`),
    de modo que encadenar power-ups corrompía la velocidad para siempre. Aquí el
    valor siempre se recalcula desde `base`, así que activar y desactivar es
    idempotente y los modificadores no se pisan entre sí.
    """

    def __init__(self, base: float) -> None:
        self.base = base          # la dificultad progresiva escribe aquí
        self.time_bonus = 0.0
        self.slowmo = False
        self.soda = False
        self.water = False

    @property
    def value(self) -> float:
        factor = 1.0
        if self.slowmo:
            factor *= SLOWMO_FACTOR
        if self.soda:
            factor *= SODA_FACTOR
        if self.water:
            factor *= WATER_FACTOR
        return (self.base + self.time_bonus) * factor


speed = SpeedController(INITIAL_SPEED)

score = best_score = speed_timer = 0
combo = combo_timer = 0
COMBO_DURATION = 3
invincible = False
invincible_timer = 0
is_jumping = False
magnet_active = False
magnet_timer = 0
shield_active = False
shield_timer = 0
slowmo_active = False
slowmo_timer = 0
jump_count = 0
space_was_held = False
soda_active = False
soda_timer = 0
double_jump_enabled = False
current_stage = 0
stage_music = None
muted = False
on_water = False

ground_blocks, obstacles, coins, powerups, fireballs = [], [], [], [], []
ground_columns: dict[int, list] = {}

# === SONIDOS ===
E1_sound = Audio('E1.ogg', autoplay=False)
E2_sound = Audio('E2.ogg', autoplay=False)
E3_sound = Audio('E3.ogg', autoplay=False)
jump_sound     = Audio('jump.wav', autoplay=False)
coin_sound     = Audio('bell.ogg', autoplay=False)
gameover_sound = Audio('end.ogg', autoplay=False)
magnet_sound   = Audio('magnet.ogg', autoplay=False)
shield_sound   = Audio('shield.ogg', autoplay=False)
slowmo_sound   = Audio('slowmo.wav', autoplay=False)
crash_sound    = Audio('crash.ogg', autoplay=False)
fireball_sound = Audio('fire.ogg', autoplay=False)
soda_sound     = Audio('soda.mp3', autoplay=False)
WATER_TEXTURE  = 'water.png'
SPLASH_SOUND   = Audio('splash.ogg', autoplay=False)


def play_sfx(sound: Audio) -> None:
    """Reproduce un efecto de sonido salvo que el juego esté silenciado."""
    if not muted:
        sound.play()


def stop_music() -> None:
    global stage_music
    if stage_music:
        stage_music.stop()
        stage_music = None


window.title = WINDOW_TITLE
window.borderless = False
EditorCamera.enabled = False

AmbientLight(color=color.rgba(255, 255, 255, 0.5))
DirectionalLight().look_at(Vec3(1, -1, -1))

def get_terrain_height(x, z):
    return noise_gen([x * NOISE_SCALE, z * NOISE_SCALE]) * HEIGHT_AMPLITUDE + 0.5

def play_stage_music(stage_idx):
    global stage_music
    stop_music()
    if muted:
        return
    stage_music = Audio(stages[stage_idx]['music'], loop=True, autoplay=True, volume=0.5)

def get_stage_index(score):
    for i in reversed(range(len(stages))):
        if score >= stages[i]['score']:
            return i
    return 0

player = Entity(
    model=stages[0]['player']['model'],
    color=stages[0]['player']['color'],
    scale=stages[0]['player']['scale'],
    position=(0, get_terrain_height(0, 3) + 0.5, 3),
    collider='box'
)
player.y_speed = 0

wall_bg = Entity(
    model='quad',
    scale=(AREA_WIDTH * 8, 50, 1),
    position=(0, -5, 45),
    texture=stages[0]['bg'],
    collider=None,
    double_sided=True
)
play_stage_music(0)

def create_texts():
    return {
        'title':    Text('ESCAPE DEL BOSQUE', origin=(0,0), scale=3, color=color.white, background=True),
        'prompt':   Text('Presiona ENTER para comenzar', origin=(0,0), scale=1.5, color=color.white, y=-0.2, background=True),
        'controls': Text('A / D mover  ·  ESPACIO saltar  ·  CLIC disparar\nM silenciar  ·  ESC pausa',
                         origin=(0,0), scale=1.0, color=color.rgb(230,230,230), y=-0.34, background=True),
        'score':    Text('', position=(-.85, .45), scale=1.5, color=color.white, background=True, parent=camera.ui),
        'best':     Text('', position=(-.85, .33), scale=1.2, color=color.rgb(205,205,205), background=True, parent=camera.ui),
        'combo':    Text('', position=(-.85, .23), scale=1.2, color=color.rgb(255,150,0), background=True, parent=camera.ui),
        'magnet':   Text('', position=(-.85, .15), scale=1.2, color=color.rgb(200,200,200), background=True, parent=camera.ui),
        'shield':   Text('', position=(-.85, .05), scale=1.2, color=color.white, background=True, parent=camera.ui),
        'slowmo':   Text('', position=(-.85, -.05), scale=1.2, color=color.yellow, background=True, parent=camera.ui),
        'soda':     Text('', position=(-.85, -.15), scale=1.2, color=color.rgb(255,140,140), background=True, parent=camera.ui),
        'pause':    Text('', origin=(0,0), scale=2, color=color.white, background=True),
        'gameover': Text('', origin=(0,0), scale=2, color=color.rgb(255,90,90), background=True, y=.08),
        'restart':  Text('', position=(0,-.12), origin=(0,0), scale=1.2, color=color.white, background=True)
    }
texts = create_texts()

def create_ground_segment(z_pos):
    for x in range(-AREA_WIDTH, AREA_WIDTH + 1):
        height = get_terrain_height(x, z_pos)
        is_water = random() < 0.01
        block = Entity(
            model='cube',
            color=WATER_COLOR if is_water else color.white,
            scale=(1, height, 1),
            position=(x, height / 2, z_pos),
            texture=WATER_TEXTURE if is_water else choice(GROUND_TEXTURES),
        )
        # Sin collider: el suelo nunca se consulta por colisión (se usa la altura
        # del ruido) y 525 colliders encarecían cada `intersects` del jugador.
        block.is_water = is_water
        ground_blocks.append(block)
        ground_columns.setdefault(x, []).append(block)

for i in range(25):
    create_ground_segment(i)

def recycle_ground_block(e, rz):
    e.z -= time.dt * speed.value
    if e.z < -5:
        e.z += rz
        new_h = get_terrain_height(e.x, e.z)
        e.scale_y = new_h
        e.y = new_h / 2
        e.is_water = random() < 0.01
        e.texture = WATER_TEXTURE if e.is_water else choice(GROUND_TEXTURES)
        e.color = WATER_COLOR if e.is_water else color.white

def occupied_cells(z_pos, margin=1.0):
    """Columnas (x) ya ocupadas cerca de `z_pos`, mirando enemigos, monedas y power-ups."""
    taken = set()
    for group in (obstacles, coins, powerups):
        for entity in group:
            if abs(entity.z - z_pos) < margin:
                taken.add(int(round(entity.x)))
    return taken

def spawn_obstacle(z_pos):
    free_x = [x for x in range(-AREA_WIDTH, AREA_WIDTH + 1) if x not in occupied_cells(z_pos)]
    if not free_x: return
    x_pos = choice(free_x)
    y_pos = get_terrain_height(x_pos, z_pos) + 0.8
    r = random()
    if r < 0.2:
        ob = Entity(
            model='E2.bam',
            color=color.violet,
            scale=0.4,
            position=(x_pos, y_pos, z_pos),
            texture='brick',
            collider='box'
        )
        ob.ob_type = 'E2'
        ob.jump_timer = 0
        ob.jump_speed = 0
        ob.is_jumping = False
        ob.type = 'jumper'
    else:
        is_moving = r < 0.5
        model_name = 'E1.bam' if is_moving else 'E3.bam'
        ob = Entity(
            model=model_name,
            color=MOVING_OBS_COLOR if is_moving else OBSTACLE_COLOR,
            scale=0.009 if is_moving else 0.055,
            position=(x_pos, y_pos, z_pos),
            texture='brick',
            collider='box'
        )
        ob.ob_type = 'E1' if is_moving else 'E3'
        if is_moving: ob.oscillate_dir = 1
        ob.type = 'normal'
    ob.max_hp = 5 + randint(1, 3)
    ob.hp = ob.max_hp
    ob.hp_bar_bg = Entity(parent=ob, model='cube', color=color.gray, scale=(0.7,0.07,0.07), y=0.6, z=0)
    ob.hp_bar = Entity(parent=ob, model='cube', color=color.lime, scale=(0.7,0.05,0.05), y=0.6, z=0.01)
    obstacles.append(ob)

def shoot_fireball():
    stage_idx = get_stage_index(score)
    fireball_sizes = [0.4, 0.6, 0.9, 1.1]
    fireball_colors = [color.orange, color.red, color.red, color.azure]
    balls_per_stage = [1, 2, 3, 5, 5]
    num_balls = balls_per_stage[min(stage_idx, len(balls_per_stage)-1)]
    spread_angle = 15
    for i in range(num_balls):
        if num_balls == 1:
            angle = 0
        else:
            angle = -spread_angle/2 + (spread_angle/(num_balls-1))*i
        rad = radians(angle)
        direction = Vec3(sin(rad), 0, cos(rad))
        fb = Entity(
            model='sphere',
            color=fireball_colors[stage_idx],
            scale=fireball_sizes[stage_idx],
            position=player.position + Vec3(0,0.3,0),
            collider='sphere'
        )
        fb.direction = direction
        fb.life_timer = 3  # segundos de vida máxima
        fireballs.append(fb)
    play_sfx(fireball_sound)

def spawn_coin(z_pos):
    free_x = [x for x in range(-AREA_WIDTH, AREA_WIDTH + 1) if x not in occupied_cells(z_pos)]
    if not free_x: return
    x_pos = choice(free_x)
    y_pos = get_terrain_height(x_pos, z_pos) + 0.9
    g = Entity(
        model=coin_model,
        color=COIN_COLOR,
        scale=0.04,
        position=(x_pos, y_pos, z_pos),
        collider='sphere'
    )
    coins.append(g)

def spawn_powerup(z_pos):
    pu_type = choice(['magnet', 'shield', 'slowmo', 'soda'])
    free_x = [x for x in range(-AREA_WIDTH, AREA_WIDTH + 1) if x not in occupied_cells(z_pos)]
    if not free_x: return
    x_pos = choice(free_x)
    y_pos = get_terrain_height(x_pos, z_pos) + 0.8
    if pu_type == 'magnet':
        pu = Entity(model=magnet_model, color=MAGNET_COLOR, scale=0.035, position=(x_pos, y_pos, z_pos), collider='mesh')
    elif pu_type == 'shield':
        pu = Entity(model='sphere', color=SHIELD_COLOR, scale=0.8, position=(x_pos, y_pos, z_pos), collider='sphere')
    elif pu_type == 'soda':
        pu = Entity(model=soda_model, color=color.red, scale=0.09, position=(x_pos, y_pos, z_pos), collider='box')
    else:
        pu = Entity(model='bannana.bam', color=SLOWMO_COLOR, scale=0.1, position=(x_pos, y_pos, z_pos), collider='mesh')
    pu.pu_type = pu_type
    shine = Entity(
        parent=pu,
        model='sphere',
        scale=pu.scale[0]*2.5 if isinstance(pu.scale, tuple) else pu.scale*2.5,
        color=color.rgba(255,255,200,80),
        position=(0,0,0),
        collider=None,
        render_queue=1,
        rotation=Vec3(0,0,0)
    )
    shine.animate_rotation_y(360, duration=2, curve=curve.linear, loop=True)
    powerups.append(pu)

def spawn_entities(dt):
    difficulty = min(2.0, score / 900)
    if random() < (BASE_SPAWN_OBS + difficulty * 0.08) * dt:
        spawn_obstacle(25)
    if random() < (BASE_SPAWN_COIN + difficulty * 0.05) * dt:
        spawn_coin(25)
    if random() < (BASE_SPAWN_POWER + difficulty * 0.01) * dt:
        spawn_powerup(25)

def show_collect_effect(pos, color=color.white):
    # Sin luces: antes se creaban 16 PointLight por recogida y el rendimiento caía.
    for i in range(10):
        offset = Vec3(randint(-10,10), randint(-10,10), randint(-10,10)) * 0.05
        p = Entity(model='sphere', color=color, position=pos, scale=0.2, render_queue=1)
        p.animate_position(pos + offset, duration=0.3, curve=curve.out_expo)
        p.animate('color', Color(color.h, color.s, color.v, 0), duration=0.3)
        destroy(p, delay=0.35)

def move_entities(dt):
    for b in ground_blocks: recycle_ground_block(b, 25)
    for ob in obstacles[:]:
        ob.z -= dt * speed.value
        if hasattr(ob, 'oscillate_dir'):
            ob.x += ob.oscillate_dir * dt * 2
            if abs(ob.x) >= AREA_WIDTH: ob.oscillate_dir *= -1
        if hasattr(ob, 'type') and ob.type == 'jumper':
            ob.jump_timer += dt
            if not ob.is_jumping and ob.jump_timer > 1.5:
                ob.jump_speed = 8
                ob.is_jumping = True
                ob.jump_timer = 0
            if ob.is_jumping:
                ob.y += ob.jump_speed * dt
                ob.jump_speed -= GRAVITY * dt
                ground_y = get_terrain_height(ob.x, ob.z) + 0.8
                if ob.y <= ground_y:
                    ob.y = ground_y
                    ob.is_jumping = False
        # Sin giro: la barra de vida es hija del enemigo y giraba con él,
        # lo que la hacía ilegible.
        if ob.z < -5:
            ob.disable()
            obstacles.remove(ob)
    for g in coins[:]:
        g.z -= dt * speed.value
        g.rotation_y += 180 * dt
        if g.z < -5:
            g.disable()
            coins.remove(g)
    for pu in powerups[:]:
        pu.z -= dt * speed.value
        pu.rotation_y += 120 * dt
        if pu.z < -5:
            pu.disable()
            powerups.remove(pu)
    for fb in fireballs[:]:
        fb.position += fb.direction * FIREBALL_SPEED * dt
        fb.life_timer -= dt
        for ob in obstacles:
            if fb.intersects(ob).hit:
                stage_idx = get_stage_index(score)
                damage = STAGE_DAMAGES[stage_idx]
                ob.hp -= damage
                ob.hp_bar.scale_x = max(0, (ob.hp/ob.max_hp)*0.7)
                ob.hp_bar.x = -(0.7-ob.hp_bar.scale_x)/2
                if ob.hp <= 0:
                    show_collect_effect(ob.position, color=ob.color)
                    # Drop a coin
                    coin_drop = Entity(
                        model=coin_model,
                        color=COIN_COLOR,
                        scale=0.04,
                        position=(ob.x, ob.y + 0.5, ob.z),
                        collider='sphere'
                    )
                    coins.append(coin_drop)
                    # Play sound for enemy type
                    if hasattr(ob, 'ob_type'):
                        if ob.ob_type == 'E2':
                            play_sfx(E2_sound)
                        elif ob.ob_type == 'E3':
                            play_sfx(E3_sound)
                        else:
                            play_sfx(E1_sound)
                    else:
                        play_sfx(E1_sound)
                    ob.hp_bar_bg.disable()
                    ob.hp_bar.disable()
                    ob.disable()
                    obstacles.remove(ob)
                destroy(fb)
                fireballs.remove(fb)
                break
        else:
            if fb.z > player.z + 30 or fb.life_timer <= 0:
                destroy(fb)
                fireballs.remove(fb)

def handle_collisions():
    global score, state, combo, combo_timer, invincible, invincible_timer
    global magnet_active, magnet_timer, shield_active, shield_timer, slowmo_active, slowmo_timer
    global soda_active, soda_timer

    for ob in obstacles[:]:
        if player.intersects(ob).hit:
            if invincible or shield_active:
                play_sfx(crash_sound)
                if shield_active: deactivate_shield()
                show_collect_effect(ob.position, color=OBSTACLE_COLOR)
                ob.disable()
                obstacles.remove(ob)
            else:
                play_sfx(crash_sound)
                camera.shake(duration=0.3, magnitude=0.3)
                end_run()
                return

    for g in coins[:]:
        if player.intersects(g).hit:
            play_sfx(coin_sound)
            show_collect_effect(g.position, COIN_COLOR)
            score += 10
            combo += 1
            combo_timer = COMBO_DURATION
            g.disable()
            coins.remove(g)
            if combo >= 5 and not invincible:
                invincible = True
                invincible_timer = INVINCIBLE_TIME

    for pu in powerups[:]:
        if player.intersects(pu).hit:
            show_collect_effect(pu.position, pu.color)
            pu_type = pu.pu_type
            pu.disable()
            powerups.remove(pu)
            if pu_type == 'magnet':   activate_magnet()
            elif pu_type == 'shield': activate_shield()
            elif pu_type == 'slowmo': activate_slowmo()
            elif pu_type == 'soda':   activate_soda()

    if magnet_active:
        magnet_timer -= time.dt
        if magnet_timer <= 0:
            deactivate_magnet()
        else:
            for g in coins:
                if distance(player.position, g.position) < 10:
                    g.position = lerp(g.position, player.position, time.dt * 16)

    if shield_active:
        shield_timer -= time.dt
        if shield_timer <= 0: deactivate_shield()

    if slowmo_active:
        slowmo_timer -= time.dt
        if slowmo_timer <= 0: deactivate_slowmo()

    if soda_active:
        soda_timer -= time.dt
        if soda_timer <= 0: deactivate_soda()

    if combo > 0:
        combo_timer -= time.dt
        if combo_timer <= 0: combo = 0

    if invincible:
        invincible_timer -= time.dt
        if invincible_timer <= 0: invincible = False

def activate_magnet():
    global magnet_active, magnet_timer
    magnet_active = True
    magnet_timer = MAGNET_DURATION
    play_sfx(magnet_sound)

def deactivate_magnet():
    global magnet_active
    magnet_active = False
    texts['magnet'].text = ""

def activate_shield():
    global shield_active, shield_timer
    shield_active = True
    shield_timer = SHIELD_DURATION
    play_sfx(shield_sound)

def deactivate_shield():
    global shield_active
    shield_active = False
    texts['shield'].text = ""

def activate_slowmo():
    global slowmo_active, slowmo_timer
    slowmo_active = True
    slowmo_timer = SLOWMO_DURATION
    speed.slowmo = True
    play_sfx(slowmo_sound)

def deactivate_slowmo():
    global slowmo_active
    slowmo_active = False
    speed.slowmo = False
    texts['slowmo'].text = ""

def activate_soda():
    global soda_active, soda_timer
    soda_active = True
    soda_timer = SODA_DURATION
    speed.soda = True
    play_sfx(soda_sound)

def deactivate_soda():
    global soda_active
    soda_active = False
    speed.soda = False
    texts['soda'].text = ""

def handle_input():
    global is_jumping, jump_count, space_was_held
    if held_keys['a'] and player.x > -AREA_WIDTH - 0.5:
        player.x -= time.dt * PLAYER_MOVE_SPEED
    if held_keys['d'] and player.x < AREA_WIDTH + 0.5:
        player.x += time.dt * PLAYER_MOVE_SPEED
    if mouse.left and not hasattr(player, 'fire_cooldown'):
        shoot_fireball()
        player.fire_cooldown = 0.3
    if hasattr(player, 'fire_cooldown'):
        player.fire_cooldown -= time.dt
        if player.fire_cooldown <= 0:
            del player.fire_cooldown
    if held_keys['space']:
        if not space_was_held:
            max_jumps = 2 if double_jump_enabled else 1
            if jump_count < max_jumps:
                player.y_speed = JUMP_FORCE
                is_jumping = True
                jump_count += 1
                jump_sound.play()
                play_sfx(jump_sound)
        space_was_held = True
    else:
        space_was_held = False

def apply_physics():
    global is_jumping, jump_count, on_water
    target_y = get_terrain_height(player.x, player.z) + 0.5
    player.y += player.y_speed * time.dt
    player.y_speed -= GRAVITY * time.dt
    if player.y <= target_y:
        player.y = target_y
        player.y_speed = 0
        is_jumping = False
        jump_count = 0
        # Sólo se miran los ~25 bloques de la columna del jugador, no los 525.
        column = ground_columns.get(int(round(player.x)), ())
        block = next((b for b in column if abs(b.z - player.z) < 0.6), None)
        was_on_water = on_water
        on_water = bool(block is not None and getattr(block, 'is_water', False))
        speed.water = on_water
        if on_water and not was_on_water:
            play_sfx(SPLASH_SOUND)

def update_stage():
    global current_stage, double_jump_enabled
    stage_idx = get_stage_index(score)
    if stage_idx != current_stage:
        player.model = stages[stage_idx]['player']['model']
        player.color = stages[stage_idx]['player']['color']
        player.scale = stages[stage_idx]['player']['scale']
        wall_bg.texture = stages[stage_idx]['bg']
        play_stage_music(stage_idx)
        current_stage = stage_idx
    double_jump_enabled = current_stage >= 2

_ui_cache = {}

def set_ui(key, value):
    """Reescribir un Text cuesta: sólo se hace cuando el valor cambia."""
    if _ui_cache.get(key) != value:
        _ui_cache[key] = value
        texts[key].text = value

def update_ui():
    set_ui('score', f"Puntaje: {score}")
    set_ui('best', f"Mejor: {best_score}")
    set_ui('combo', f"Combo x{combo}" if combo > 1 else "")
    set_ui('magnet', f"Imán: {int(magnet_timer)}s" if magnet_active else "")
    set_ui('shield', f"Escudo: {int(shield_timer)}s" if shield_active else "")
    set_ui('slowmo', f"Lento: {int(slowmo_timer)}s" if slowmo_active else "")
    set_ui('soda', f"Soda: {int(soda_timer)}s" if soda_active else "")
    update_stage()

def game_loop():
    global speed_timer
    if state != STATE_PLAYING: return
    speed_timer += time.dt
    if speed_timer >= SPEED_INCREASE_INT:
        speed.time_bonus += SPEED_INCREMENT
        speed_timer = 0
    handle_input()
    apply_physics()
    move_entities(time.dt)
    handle_collisions()
    spawn_entities(time.dt)
    update_ui()

def rebuild_terrain():
    """Recoloca y retexturiza el suelo: el reinicio lo dejaba con alturas viejas."""
    ground_columns.clear()
    for i, block in enumerate(ground_blocks):
        x = (i % (AREA_WIDTH * 2 + 1)) - AREA_WIDTH
        z = i // (AREA_WIDTH * 2 + 1)
        height = get_terrain_height(x, z)
        block.x = x
        block.z = z
        block.scale_y = height
        block.y = height / 2
        block.is_water = random() < 0.01
        block.texture = WATER_TEXTURE if block.is_water else choice(GROUND_TEXTURES)
        block.color = WATER_COLOR if block.is_water else GROUND_COLOR
        ground_columns.setdefault(x, []).append(block)

def start_game():
    global state, score, speed, speed_timer, combo, combo_timer
    global magnet_active, magnet_timer, shield_active, shield_timer, slowmo_active, slowmo_timer
    global soda_active, soda_timer, invincible, invincible_timer
    global is_jumping, jump_count, space_was_held, current_stage, double_jump_enabled, on_water

    texts['title'].enabled    = False
    texts['prompt'].enabled   = False
    texts['controls'].enabled = False
    texts['gameover'].text    = ""
    texts['restart'].text     = ""
    texts['pause'].enabled    = False

    state = STATE_PLAYING
    score = 0
    speed = SpeedController(INITIAL_SPEED)
    speed_timer = 0
    combo = 0
    combo_timer = 0
    invincible = False
    invincible_timer = 0
    magnet_active = False
    magnet_timer  = 0
    shield_active = False
    shield_timer  = 0
    slowmo_active = False
    slowmo_timer  = 0
    soda_active   = False
    soda_timer    = 0
    is_jumping    = False
    jump_count    = 0
    space_was_held = False
    on_water      = False
    current_stage = 0
    double_jump_enabled = False

    player.model = stages[0]['player']['model']
    player.color = stages[0]['player']['color']
    player.scale = stages[0]['player']['scale']
    player.position = Vec3(0, get_terrain_height(0, 3) + 0.5, 3)
    player.y_speed = 0

    for e in obstacles + coins + powerups + fireballs:
        e.disable()
    obstacles.clear(); coins.clear(); powerups.clear(); fireballs.clear()

    rebuild_terrain()
    play_stage_music(0)
    _ui_cache.clear()

def end_run():
    global state, best_score
    if state == STATE_GAMEOVER:
        return
    state = STATE_GAMEOVER
    stop_music()
    texts['gameover'].text = "¡Game Over!"
    texts['restart'].text  = "Presiona R para reiniciar  ·  ESC para salir"
    play_sfx(gameover_sound)
    if score > best_score: best_score = score

def pause_game():
    global state
    state = STATE_PAUSED
    texts['pause'].text = "PAUSA\nESC para continuar"
    texts['pause'].enabled = True

def resume_game():
    global state
    state = STATE_PLAYING
    texts['pause'].enabled = False

def toggle_mute():
    global muted
    muted = not muted
    if muted:
        stop_music()
    else:
        play_stage_music(current_stage)

def update_camera():
    cam_offset = Vec3(0, 7, -18)
    terrain_y = get_terrain_height(player.x, player.z)
    camera.position = Vec3(
        player.x + cam_offset.x,
        terrain_y + cam_offset.y,
        player.z + cam_offset.z
    )
    camera.look_at(player.position + Vec3(0, 2, 6))
    wall_bg.x = player.x

def input(key):
    if key == 'escape':
        if state == STATE_PLAYING:
            pause_game()
        elif state == STATE_PAUSED:
            resume_game()
        else:
            application.quit()
    elif key == 'm':
        toggle_mute()

def update():
    if state == STATE_MENU:
        if boot.AUTOSTART:
            start_game()
        elif held_keys['enter']:
            start_game()
        return
    if state != STATE_PLAYING:
        if state == STATE_GAMEOVER and held_keys['r']:
            start_game()
        return
    game_loop()
    update_camera()




if __name__ == '__main__':
    app.run()