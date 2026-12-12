# PyRepoArcade

> Arcade con mis prácticas y juegos de **Programación Gráfica en 3D**, rescatados de 2024 y
> convertidos —paso a paso— en una arcade con varios juegos, recursos compartidos y (a futuro)
> puntuaciones en línea.

| | |
|---|---|
| **Alumno** | Juan Francisco Hernandez Camacho |
| **Profesor** | Francisco Alonso Ochoa Reyes |
| **Materia** | Programación Gráfica en 3D — 4.º semestre |
| **Curso original** | 2024 |
| **Rescate y ampliación** | 2025 – 2026 |
| **Motor** | Python 3.14 + Ursina 8.3 sobre Panda3D 1.10.16 |

---

## 1. Qué es esto

Un repositorio con **cinco juegos** hechos con Ursina, unificados en una misma estructura de
archivos, compartiendo recursos y código común. El objetivo final es una aplicación única tipo
arcade con el `.exe`, un portal web y (si es viable) un `.apk`, con puntuaciones guardadas en
Supabase y un *leaderboard* por juego.

Ahora mismo el repositorio ya tiene la **base técnica** de esa arcade:

- una estructura de carpetas que separa el código de cada juego de sus recursos;
- una carpeta de **recursos compartidos**, sin copias duplicadas entre juegos;
- un módulo común (`core/`) con el arranque de ventana, la búsqueda de recursos y los hooks de
  depuración;
- un **catálogo de juegos** (`core/registry.py`) y un lanzador de línea de comandos (`run.py`).

Lo que **no** hay todavía: el menú gráfico de la arcade, el empaquetado `.exe`, la conexión con
Supabase y el ranking. El plan completo está en [`PLAN_DESARROLLO.md`](PLAN_DESARROLLO.md).

---

## 2. Los juegos

| id | Juego | Tipo | Estado |
|---|---|---|---|
| `blastoff` | **BlastOff** | Atrapa objetos que caen | Jugable, con vidas y combos |
| `escape_bosque` | **Escape del bosque** | *Runner* 3D infinito | Jugable, con 4 escenarios |
| `disparos` | **Juego de disparos** | FPS de tiro al blanco | Jugable, básico |
| `plataformas` | **Plataformas** | Plataformas 2D | Jugable, básico |
| `obstaculos` | **Esquiva obstáculos** | Esquiva cubos en una arena | Jugable, básico |

### BlastOff — `games/blastoff/`

Atrapa diamantes (**+5**) y monedas (**+1**), esquiva las bombas y aprovecha los power-ups.
Hay **3 vidas**: una bomba pequeña cuesta 1 vida y una grande 2, con un instante de
invulnerabilidad después del golpe. Los encadenados sin fallar suben un multiplicador de puntos
(hasta ×5) y cada 200/1000/2000 puntos cambia el escenario. El imán atrae las monedas y la cámara
lenta frena la caída durante 5 s.

**Controles:** flechas para mover · `ENTER` empezar · `ESC` pausa · `R` reiniciar.

### Escape del bosque — `games/escape_bosque/`

*Runner* 3D sobre un terreno de ruido Perlin. Esquiva enemigos, salta y dispara bolas de fuego.
Las monedas dan **+10** y suben el combo (a partir de 5 seguidas, invulnerabilidad temporal). Los
power-ups son imán, escudo, cámara lenta y soda. Cuatro escenarios por puntuación
(0 / 300 / 750 / 1500), con doble salto a partir del tercero, y el agua frena la marcha.

**Controles:** `A`/`D` mover · `ESPACIO` saltar · clic izquierdo disparar · `M` silenciar · `ESC` pausa · `R` reiniciar.

### Juego de disparos — `games/disparos/`

Vista en primera persona: muévete con `WASD` y derriba con el ratón los blancos que se desplazan.

### Plataformas — `games/plataformas/`

Sube por plataformas móviles; la puntuación es la altura alcanzada.

### Esquiva obstáculos — `games/obstaculos/`

Muévete por una arena con cubos que rebotan y cambian de dirección sin chocar con ellos.

---

## 3. Cómo ejecutarlo

Requisitos: Windows, Python 3.14 y una GPU con OpenGL.

```powershell
cd C:\Python\PythonArcade

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python run.py                # lista los juegos
python run.py blastoff       # ejecuta uno
python run.py escape_bosque
```

También se puede ejecutar un juego directamente:

```powershell
python games\blastoff\game.py
```

Cada juego se lanza en un **proceso aparte**. No es un capricho: Ursina busca las funciones
`update` e `input` en el módulo `__main__`, así que el juego tiene que ejecutarse como programa
principal y no importado desde otro módulo. Es además el mismo mecanismo que usará el lanzador
gráfico de la arcade.

---

## 4. Estructura del repositorio

```
PyRepoArcade/
├── run.py                     # lanzador de línea de comandos
├── core/                      # código compartido entre juegos
│   ├── boot.py                #   ventana, búsqueda de recursos, hooks de depuración
│   └── registry.py            #   catálogo de juegos (id, título, ruta)
├── games/                     # código de cada juego
│   ├── blastoff/game.py
│   ├── escape_bosque/game.py
│   ├── disparos/game.py
│   ├── plataformas/game.py
│   └── obstaculos/game.py
├── assets/                    # recursos, organizados por juego
│   ├── shared/                #   usados por varios juegos (una sola copia)
│   ├── blastoff/
│   ├── escape_bosque/         #   + models_src/ con los .obj originales
│   └── disparos/
├── tools/
│   └── screenshot.py          # capturas automáticas para revisión visual
├── docs/capturas/             # capturas de los cinco juegos
├── README.md
└── PLAN_DESARROLLO.md
```

### Cómo se resuelven los recursos

Los juegos siguen escribiendo `texture='bg1.png'` o `load_model('coin.bam')`, sin rutas. Detrás
hay dos mecanismos de Ursina:

- **texturas y modelos**: se buscan de forma recursiva dentro de `application.asset_folder`, que
  `core.boot.create_app()` apunta a `assets/`;
- **audio**: se resuelve con el *model path* de Panda3D, al que
  `core.boot.prepare_assets()` añade `assets/<juego>` y `assets/shared`.

**Regla que hay que respetar:** como la búsqueda es recursiva dentro de `assets/`, **dos juegos no
pueden tener archivos con el mismo nombre y distinto contenido**. Por eso los fondos propios de
BlastOff y Escape del bosque llevan prefijo (`blastoff_bg2.png`, `escape_bg2.png`); el resto de
nombres es único en todo el repositorio.

### Recursos compartidos

`assets/shared/` contiene lo que usan varios juegos, en una sola copia:

| Archivo | Lo usan |
|---|---|
| `bg1.png` | BlastOff y Escape del bosque (fondo del escenario 1) |
| `bell.ogg` | BlastOff (monedas) y Escape del bosque (monedas) |
| `end.ogg` | BlastOff y Escape del bosque (fin de partida) |
| `jugador.jpg` | Plataformas y Esquiva obstáculos (sprite del jugador) |
| `grass.jpg` | Esquiva obstáculos (suelo) y Juego de disparos |
| `shoot.wav` | Juego de disparos (disparo) |
| `hit.ogg` | Juego de disparos (impacto) |

Los recursos que sólo usa un juego viven en `assets/<id>/`.

---

## 5. Capturas

| | |
|---|---|
| ![BlastOff](docs/capturas/blastoff.png) | ![Escape del bosque](docs/capturas/escape_bosque.png) |
| **BlastOff** | **Escape del bosque** |
| ![Juego de disparos](docs/capturas/disparos.png) | ![Plataformas](docs/capturas/plataformas.png) |
| **Juego de disparos** | **Plataformas** |

![Esquiva obstáculos](docs/capturas/obstaculos.png)

---

## 6. Herramientas de desarrollo

```powershell
# Captura de un juego (abre el juego, guarda el PNG y lo cierra)
python tools/screenshot.py blastoff docs/capturas/blastoff.png --delay 6

# Menú en lugar de partida
python tools/screenshot.py blastoff docs/capturas/menu.png --menu --delay 2

# Capturar todos
python tools/screenshot.py --todos docs/capturas
```

Variables de entorno que entienden todos los juegos (las usa la herramienta):

| Variable | Efecto |
|---|---|
| `PYREPO_SCREENSHOT` | ruta del PNG; el juego se captura y se cierra |
| `PYREPO_SHOT_DELAY` | segundos antes de capturar (4 por defecto) |
| `PYREPO_AUTOSTART=1` | empieza la partida sin pasar por el menú |
| `PYREPO_DEBUG=1` | muestra los contadores de Ursina (FPS, entidades) |

---

## 7. Estado técnico

| Comprobación | Resultado |
|---|---|
| Los cinco juegos arrancan y renderizan | ✅ (verificado con capturas) |
| `python -m py_compile` de todo el código | ✅ |
| `run.py` lanza cada juego en un proceso aparte | ✅ |
| Recursos compartidos sin duplicados | ✅ |
| Empaquetado `.exe` | ❌ pendiente (fase 5) |
| Ranking en Supabase | ❌ pendiente (fase 4) |
| Menú gráfico de la arcade | ❌ pendiente (fase 2) |

Problemas visuales conocidos, anotados en el plan:

- en Escape del bosque el modelo del jugador (`.bam`) trae sus propios colores y no se distingue
  bien de los enemigos;
- en Plataformas el suelo y el fondo son bloques de color plano, sin textura.

---

## 8. Documentación

| Documento | Contenido |
|---|---|
| [`PLAN_DESARROLLO.md`](PLAN_DESARROLLO.md) | Fases, estado del backlog de errores, diseño del lanzador, esquema de Supabase, riesgos y decisiones. |
| [`README.md`](README.md) | Este documento. |

## 9. Créditos

- **Código:** Juan Francisco Hernandez Camacho.
- **Asesoría académica:** Francisco Alonso Ochoa Reyes.
- **Recursos gráficos y sonoros:** de práctica y de bancos de recursos libres; la autoría y las
  licencias están **pendientes de documentar** en `CREDITS.md` (tarea de la fase 0 del plan).

## 10. Licencia

Pendiente de definir. Propuesta: **MIT** para el código y respetar la licencia de cada recurso en
`CREDITS.md`.
