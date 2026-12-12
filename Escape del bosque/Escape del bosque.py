from ursina import *
from ursina.lights import AmbientLight, DirectionalLight, PointLight
from random import choice, randint, random
from perlin_noise import PerlinNoise
from math import radians, sin, cos
app = Ursina()
# === CONFIGURACIÓN GENERAL ===
WINDOW_TITLE = "Escape del bosque"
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

coin_model = load_model('coin.obj')
magnet_model = load_model('magnet.obj')
soda_model = load_model('soda.obj')

player_stages = [
    {'model': load_model('c1.obj'), 'color': color.orange, 'scale': 0.5, 'score': 0},
    {'model': load_model('c2.obj'), 'color': color.red,    'scale': 0.6, 'score': 250},
    {'model': load_model('c3.obj'), 'color': color.orange, 'scale': 0.5, 'score': 650},
    {'model': load_model('c4.obj'), 'color': color.black,  'scale': 0.6, 'score': 1000}
]

stages = [
    {'score': 0,    'player': player_stages[0], 'bg': 'bg1.png', 'music': 'm1.mp3'},
    {'score': 300,  'player': player_stages[1], 'bg': 'bg2.png', 'music': 'm2.ogg'},
    {'score': 750,  'player': player_stages[2], 'bg': 'bg3.png', 'music': 'm3.mp3'},
    {'score': 1500, 'player': player_stages[3], 'bg': 'bg4.png', 'music': 'm4.mp3'}
]

STATE_MENU, STATE_PLAYING, STATE_GAMEOVER = 0, 1, 2
state = STATE_MENU

score = best_score = speed = speed_timer = 0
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
original_speed = INITIAL_SPEED
double_jump_enabled = False
current_stage = 0
stage_music = None

ground_blocks, obstacles, coins, powerups, fireballs = [], [], [], [], []

# === SONIDOS ===
E1_sound = Audio('E1.ogg', autoplay=False)
E2_sound = Audio('E2.ogg', autoplay=False)
E3_sound = Audio('E3.ogg', autoplay=False)
jump_sound     = Audio('jump.wav', autoplay=False)
coin_sound     = Audio('coin.ogg', autoplay=False)
gameover_sound = Audio('gameover.ogg', autoplay=False)
magnet_sound   = Audio('magnet.ogg', autoplay=False)
shield_sound   = Audio('shield.ogg', autoplay=False)
slowmo_sound   = Audio('slowmo.wav', autoplay=False)
crash_sound    = Audio('crash.ogg', autoplay=False)
fireball_sound = Audio('fire.ogg', autoplay=False)
soda_sound     = Audio('soda.mp3', autoplay=False)
WATER_TEXTURE  = 'water.png'
SPLASH_SOUND   = Audio('splash.ogg', autoplay=False)


window.title = WINDOW_TITLE
window.borderless = False
EditorCamera.enabled = False

AmbientLight(color=color.rgba(255, 255, 255, 0.5))
DirectionalLight().look_at(Vec3(1, -1, -1))

def get_terrain_height(x, z):
    return noise_gen([x * NOISE_SCALE, z * NOISE_SCALE]) * HEIGHT_AMPLITUDE + 0.5

def play_stage_music(stage_idx):
    global stage_music
    if stage_music:
        stage_music.stop()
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
        'title':    Text('ESCAPE DE CUBOLANDIA', origin=(0,0), scale=3, color=color.black, background=False),
        'prompt':   Text('Presiona ENTER para comenzar', origin=(0,0), scale=1.5, color=color.black, y=-0.2, background=False),
        'score':    Text('', position=(-.85, .45), scale=1.5, color=color.black, background=True, parent=camera.ui),
        'best':     Text('', position=(-.85, .3),  scale=1.2, color=color.gray,  background=True, parent=camera.ui),
        'combo':    Text('', position=(-.85, .15), scale=1.2, color=color.rgb(255,150,0), background=True, parent=camera.ui),
        'magnet':   Text('', position=(-.85, .05), scale=1.2, color=MAGNET_COLOR, background=True, parent=camera.ui),
        'shield':   Text('', position=(-.85, -.05), scale=1.2, color=SHIELD_COLOR, background=True, parent=camera.ui),
        'slowmo':   Text('', position=(-.85, -.15), scale=1.2, color=SLOWMO_COLOR, background=True, parent=camera.ui),
        'gameover': Text('', origin=(0,0), scale=2, color=color.red, background=True),
        'restart':  Text('', origin=(0,-.1), scale=1.5, color=color.white, background=True)
    }
texts = create_texts()

def create_ground_segment(z_pos):
    for x in range(-AREA_WIDTH, AREA_WIDTH + 1):
        height = get_terrain_height(x, z_pos)
        if random() < 0.01:
            texture = WATER_TEXTURE
            is_water = True
        else:
            texture = choice(GROUND_TEXTURES)
            is_water = False
        block = Entity(
            model='cube',
            color=color.white,
            scale=(1, height, 1),
            position=(x, height / 2, z_pos),
            texture=texture,
            collider='box'
        )
        block.is_water = is_water
        ground_blocks.append(block)

for i in range(25):
    create_ground_segment(i)

def recycle_ground_block(e, rz):
    e.z -= time.dt * speed
    if e.z < -5:
        e.z += rz
        new_h = get_terrain_height(e.x, e.z)
        e.scale_y = new_h
        e.y = new_h / 2
        if random() < 0.01:
            e.texture = WATER_TEXTURE
            e.is_water = True
        else:
            e.texture = choice(GROUND_TEXTURES)
            e.is_water = False
        e.color = color.white

def spawn_obstacle(z_pos):
    xs = set(range(-AREA_WIDTH, AREA_WIDTH + 1))
    occupied = {int(g.x) for g in coins if abs(g.z - z_pos) < 1}
    free_x = list(xs - occupied)
    if not free_x: return
    x_pos = choice(free_x)
    y_pos = get_terrain_height(x_pos, z_pos) + 0.8
    r = random()
    if r < 0.2:
        ob = Entity(
            model='E2.obj',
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
        model_name = 'E1.obj' if is_moving else 'E3.obj'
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
    fireball_sound.play()

def spawn_coin(z_pos):
    xs = set(range(-AREA_WIDTH, AREA_WIDTH + 1))
    occupied = {int(o.x) for o in obstacles if abs(o.z - z_pos) < 1}
    free_x = list(xs - occupied)
    if not free_x: return
    x_pos = choice(free_x)
    y_pos = get_terrain_height(x_pos, z_pos) + 0.9
    g = Entity(
        model='coin.obj',
        color=COIN_COLOR,
        scale=0.04,
        position=(x_pos, y_pos, z_pos),
        collider='sphere'
    )
    coins.append(g)

def spawn_powerup(z_pos):
    pu_type = choice(['magnet', 'shield', 'slowmo', 'soda'])
    x_pos = choice(range(-AREA_WIDTH, AREA_WIDTH + 1))
    y_pos = get_terrain_height(x_pos, z_pos) + 0.8
    if pu_type == 'magnet':
        pu = Entity(model='magnet.obj', color=MAGNET_COLOR, scale=0.035, position=(x_pos, y_pos, z_pos), collider='mesh')
    elif pu_type == 'shield':
        pu = Entity(model='sphere', color=SHIELD_COLOR, scale=0.8, position=(x_pos, y_pos, z_pos), collider='sphere')
    elif pu_type == 'soda':
        pu = Entity(model='soda.obj', color=color.red, scale=0.09, position=(x_pos, y_pos, z_pos), collider='box')
    else:
        pu = Entity(model='bannana.obj', color=SLOWMO_COLOR, scale=0.1, position=(x_pos, y_pos, z_pos), collider='mesh')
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
    for i in range(16):
        offset = Vec3(randint(-10,10), randint(-10,10), randint(-10,10)) * 0.05
        p = Entity(model='sphere', color=color, position=pos, scale=0.25, render_queue=1)
        p.animate_position(pos + offset, duration=0.3, curve=curve.out_expo)
        p.animate('color', Color(color.h, color.s, color.v, 0), duration=0.3)
        destroy(p, delay=0.35)
        light = PointLight(parent=p, color=color, shadows=False)
        destroy(light, delay=0.35)

def move_entities(dt):
    for b in ground_blocks: recycle_ground_block(b, 25)
    for ob in obstacles[:]:
        ob.z -= dt * speed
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
        ob.rotation_y += 90 * dt
        if ob.z < -5:
            ob.disable()
            obstacles.remove(ob)
    for g in coins[:]:
        g.z -= dt * speed
        g.rotation_y += 180 * dt
        if g.z < -5:
            g.disable()
            coins.remove(g)
    for pu in powerups[:]:
        pu.z -= dt * speed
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
                        model='coin.obj',
                        color=COIN_COLOR,
                        scale=0.04,
                        position=(ob.x, ob.y + 0.5, ob.z),
                        collider='sphere'
                    )
                    coins.append(coin_drop)
                    # Play sound for enemy type
                    if hasattr(ob, 'ob_type'):
                        if ob.ob_type == 'E2':
                            E2_sound.play()
                        elif ob.ob_type == 'E3':
                            E3_sound.play()
                        else:
                            E1_sound.play()
                    else:
                        E1_sound.play()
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
                crash_sound.play()
                if shield_active: deactivate_shield()
                show_collect_effect(ob.position, color=OBSTACLE_COLOR)
                ob.disable()
                obstacles.remove(ob)
            else:
                crash_sound.play()
                camera.shake(duration=0.3, magnitude=0.3)
                invoke(game_over, delay=0.5)
                state = STATE_GAMEOVER
                return

    for g in coins[:]:
        if player.intersects(g).hit:
            coin_sound.play()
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
    magnet_sound.play()

def deactivate_magnet():
    global magnet_active
    magnet_active = False
    texts['magnet'].text = ""

def activate_shield():
    global shield_active, shield_timer
    shield_active = True
    shield_timer = SHIELD_DURATION
    shield_sound.play()

def deactivate_shield():
    global shield_active
    shield_active = False
    texts['shield'].text = ""

def activate_slowmo():
    global slowmo_active, slowmo_timer, speed
    slowmo_active = True
    slowmo_timer = SLOWMO_DURATION
    speed *= 0.5
    slowmo_sound.play()

def deactivate_slowmo():
    global slowmo_active, speed
    slowmo_active = False
    speed *= 2
    texts['slowmo'].text = ""

def activate_soda():
    global soda_active, soda_timer, speed, original_speed
    if not soda_active:
        original_speed = speed
        speed = original_speed * 1.6
    soda_active = True
    soda_timer = SODA_DURATION
    soda_sound.play()

def deactivate_soda():
    global soda_active, speed, original_speed
    soda_active = False
    speed = original_speed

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
        space_was_held = True
    else:
        space_was_held = False

def apply_physics():
    global is_jumping, jump_count, speed
    target_y = get_terrain_height(player.x, player.z) + 0.5
    player.y += player.y_speed * time.dt
    player.y_speed -= GRAVITY * time.dt
    if player.y <= target_y:
        player.y = target_y
        player.y_speed = 0
        is_jumping = False
        jump_count = 0
        for block in ground_blocks:
            if abs(block.x - round(player.x)) < 0.5 and abs(block.z - round(player.z)) < 0.5:
                if getattr(block, 'is_water', False):
                    if speed > INITIAL_SPEED * 0.7:
                        speed *= 0.7
                        SPLASH_SOUND.play()
                else:
                    if speed < INITIAL_SPEED:
                        speed = INITIAL_SPEED
                break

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

def update_ui():
    texts['score'].text = f"Puntaje: {score}"
    texts['best'].text = f"Mejor: {best_score}"
    texts['combo'].text = f"Combo x{combo}" if combo > 1 else ""
    texts['magnet'].text = f"Imán: {int(magnet_timer)}s" if magnet_active else ""
    texts['shield'].text = f"Escudo: {int(shield_timer)}s" if shield_active else ""
    texts['slowmo'].text = f"Lento: {int(slowmo_timer)}s" if slowmo_active else ""
    texts['soda'] = texts.get('soda') or Text('', position=(-.85, -.25), scale=1.2, color=color.red, background=True, parent=camera.ui)
    texts['soda'].text = f"Soda: {int(soda_timer)}s" if soda_active else ""
    update_stage()

def game_loop():
    global speed, speed_timer
    if state != STATE_PLAYING: return
    speed_timer += time.dt
    if speed_timer >= SPEED_INCREASE_INT:
        speed += SPEED_INCREMENT
        speed_timer = 0
    handle_input()
    apply_physics()
    move_entities(time.dt)
    handle_collisions()
    spawn_entities(time.dt)
    update_ui()

def start_game():
    global state, score, speed, speed_timer, combo, combo_timer
    global magnet_active, magnet_timer, shield_active, shield_timer, slowmo_active, slowmo_timer
    global invincible, invincible_timer

    texts['title'].enabled   = False
    texts['prompt'].enabled  = False
    texts['gameover'].text   = ""
    texts['restart'].text    = ""

    state = STATE_PLAYING
    score = 0
    speed = INITIAL_SPEED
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

    for e in obstacles + coins + powerups: e.disable()
    obstacles.clear(); coins.clear(); powerups.clear()

    player.position = Vec3(0, get_terrain_height(0, 3) + 0.5, 3)
    player.y_speed = 0

    for i, block in enumerate(ground_blocks):
        block.x = (i % (AREA_WIDTH*2 + 1)) - AREA_WIDTH
        block.z = i // (AREA_WIDTH*2 + 1)
        block.color = GROUND_COLOR

def game_over():
    global state, best_score
    state = STATE_GAMEOVER
    texts['gameover'].text = "¡Game Over!"
    texts['restart'].text  = "Presiona R para reiniciar"
    gameover_sound.play()
    if score > best_score: best_score = score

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

def update():
    if state == STATE_MENU:
        if held_keys['enter']: start_game()
        return
    if state == STATE_PLAYING: game_loop()
    if state == STATE_GAMEOVER and held_keys['r']: start_game()
    update_camera()

app.run()