# Arcade 3D — Prácticas de Programación Gráfica en 3D

> Repositorio de prácticas y juegos del curso **Programación Gráfica en 3D**, rescatados en 2025
> y en proceso de convertirse en una **arcade multiplataforma** con marcadores en línea.

| | |
|---|---|
| **Alumno** | Juan Francisco Hernandez Camacho |
| **Profesor** | Francisco Alonso Ochoa Reyes |
| **Materia** | Programación Gráfica en 3D — 4.º semestre |
| **Curso original** | 2024 |
| **Rescate y ampliación** | 2025 – 2026 |
| **Motor** | Python 3 + Ursina 8.3 sobre Panda3D 1.10.16 |

---

## 1. Objetivo

Convertir dos prácticas sueltas de 2024 en un **arcade unificado** que se pueda probar de una sola
vez, con puntuaciones guardadas en la nube y un *leaderboard* por juego.

Meta a largo plazo (producto final):

1. **`.exe`** — una sola aplicación de escritorio con el menú de la arcade y todos los juegos dentro.
2. **`.apk`** — la misma arcade en Android *(viabilidad por confirmar, ver §7)*.
3. **Web** — una página que sirva de portal de la arcade *(viabilidad por confirmar, ver §7)*.
4. **Supabase** — puntuaciones persistentes, marcador por juego (global y semanal) y ranking de jugadores.

Meta inmediata (lo que se está haciendo ahora):

> **Depurar los dos juegos y refinar la jugabilidad antes de empaquetar o implementar el ranking.**
> Este repositorio aún **no** tiene lanzador, ni empaquetado, ni conexión a Supabase: sólo los dos
> juegos originales, documentación y un plan de trabajo.

---

## 2. Estado actual

| Juego | Carpeta | Motor | Estado | Código | Recursos | Empaquetado |
|---|---|---|---|---|---|---|
| **BlastOff** | `BlastOff/` | Ursina 8.3 | Jugable, prototipo | `Juego 3.py` (126 líneas) | 0.5 MB | ❌ |
| **Escape del bosque** | `Escape del bosque/` | Ursina 8.3 | Jugable, con bugs de reinicio | `Escape del bosque.py` (676 líneas) | 56 MB | ❌ |

Ambos scripts **compilan** (`python -m py_compile`) y sus dependencias están instaladas y funcionan
con Python 3.14.3 + Ursina 8.3.0 + Panda3D 1.10.16.

Ninguno de los dos tiene todavía: menú propio completo, pausa, guardado de récord, empaquetado ni
conexión a red. El detalle de lo que falta y de los fallos detectados está en
[`PLAN_DESARROLLO.md`](PLAN_DESARROLLO.md).

---

## 3. Los juegos

### BlastOff — `BlastOff/Juego 3.py`

Juego de atrapar objetos que caen en vista 2D con sprites, dentro de una escena Ursina.

- **Personaje:** un sprite que se mueve libremente por la zona inferior de la pantalla.
- **Se recogen:** diamantes (**+5**) y monedas (**+1**).
- **Se evitan:** bombas. Las imágenes `b1`-`b2` restan **−50**; las `b3`-`b4` restan **−10**.
- **Power-ups:** `magnet` (imán: atrae monedas y diamantes durante 5 s) y `slow` (cámara lenta: los
  objetos caen al 40 % de su velocidad durante 5 s).
- **Fin de partida:** cuando la puntuación baja de **0**.
- **Progresión:** al superar 200 / 1000 / 2000 puntos cambian el sprite del personaje y el fondo
  (4 escenarios en total). Tiene efectos de sonido propios pero **no** música de fondo.

**Controles:** flechas ←→↑↓ mueven al personaje. No hay más entradas.

> Nota de nomenclatura: en el código el personaje se llama `basket` ("cesta") y el juego `BlastOff`,
> pero los sprites y fondos actuales son de bosque y personaje, no espaciales. Es herencia de las
> iteraciones anteriores; conviene unificar nombre y arte (ver plan, tarea `B-13`).

### Escape del bosque — `Escape del bosque/Escape del bosque.py`

*Endless runner* 3D con cámara en tercera persona sobre un terreno generado con ruido de Perlin.

- **Escenario:** 25 segmentos de terreno de 21 bloques cada uno (525 cubos) que se reciclan; altura
  por `PerlinNoise`; ~1 % de bloques son agua y frenan la velocidad.
- **Jugador:** avanza automáticamente; esquiva enemigos, salta y dispara bolas de fuego al ratón.
- **Recolectables:** monedas (**+10**) con multiplicador de **combo**; a partir de 5 monedas
  seguidas se activa invulnerabilidad temporal.
- **Power-ups:** `magnet` (5 s), `shield` (10 s), `slowmo` (5 s), `soda` (4 s, acelera).
- **Enemigos:** `E1` oscilante, `E2` que salta, `E3` estático. Tienen barra de vida (5–8 PV) y
  sueltan una moneda al morir. Las bolas de fuego hacen más daño según el escenario (1 → 4).
- **4 escenarios** por puntuación (0 / 300 / 750 / 1500): cambian modelo del jugador, fondo y música.
  A partir del escenario 3 se habilita el **doble salto**.

**Controles:** `A`/`D` mover, `Espacio` saltar, **clic izquierdo** disparar, `Enter` empezar,
`R` reiniciar.

> Nota: el título en pantalla dice «ESCAPE DE CUBOLANDIA» y la carpeta «Escape del bosque»;
> pendiente de unificar (tarea `E-14` del plan).

---

## 4. Cómo ejecutar

Requisitos: Windows, Python 3.11+ (probado en 3.14.3), GPU con OpenGL.

```powershell
cd C:\Python\PythonArcade

# Opción A — usar el entorno global (como está hoy)
python "BlastOff\Juego 3.py"
python "Escape del bosque\Escape del bosque.py"

# Opción B — entorno virtual reproducible (recomendado para el repo)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python "BlastOff\Juego 3.py"
```

Los scripts cargan texturas, modelos y sonidos **relativos al directorio de trabajo**, así que hay
que ejecutarlos desde su propia carpeta o con `cwd` apuntando a ella. Es una de las razones por las
que el plan propone una refactorización de rutas con `arcade.utils.asset_path`.

> Estado del entorno: hay **dos** instalaciones de Python en la máquina (3.14 por defecto y 3.11) y
> `ursina`/`Panda3D` están instalados en el `site-packages` del usuario para 3.14. No hay `.venv`
> todavía.

---

## 5. Estructura actual

```
PythonArcade/
├── README.md                  # este documento
├── PLAN_DESARROLLO.md         # plan de trabajo, backlog de bugs y roadmap
├── .gitignore
├── requirements.txt           # dependencias de ejecución
├── requirements-dev.txt       # herramientas de desarrollo y empaquetado
│
├── BlastOff/                  # Juego 1 — "BlastOff"
│   ├── Juego 3.py             #   código (nombre heredado, a renombrar)
│   ├── *.png                  #   sprites (personaje, bombas, monedas, diamantes, fondos)
│   ├── *.ogg / *.wav          #   sonidos
│
└── Escape del bosque/         # Juego 2 — "Escape del bosque"
    ├── Escape del bosque.py   #   código
    ├── c1-c4.obj/.mtl         #   modelos del jugador (4 escenarios)
    ├── E1-E3.obj/.mtl         #   modelos de enemigos
    ├── coin/soda/magnet/bannana.obj
    ├── models_compressed/     #   los mismos modelos en .bam (más rápidos) — sin uso aún
    ├── g1-g12.png, bg1-bg4.png, water.png
    └── m1-m4, *.ogg/.wav      #   música y efectos
```

---

## 6. Estructura objetivo

Una vez ejecutadas las fases 2 y 3 del plan:

```
arcade/
├── arcade/                    # lanzador
│   ├── main.py                #   menú, lanzamiento de juegos, HUD
│   ├── registry.py            #   catálogo de juegos (id, título, ruta, versión)
│   ├── runner.py              #   ejecuta cada juego como subproceso + canal de resultado
│   └── config.py
├── games/
│   ├── blastoff/
│   │   ├── game.py
│   │   └── assets/
│   └── escape_bosque/
│       ├── game.py
│       └── assets/
├── core/                      # puntuaciones, persistencia, cliente Supabase
│   ├── result.py              #   contrato GameResult
│   ├── storage.py             #   SQLite local + cola de sincronización
│   └── supabase_client.py
├── shared_assets/             # recursos repetidos entre juegos (ver §8)
├── docs/
└── tools/                     # build.spec, scripts de empaquetado
```

---

## 7. Plataformas objetivo — viabilidad

| Plataforma | Viabilidad con el stack actual | Nota |
|---|---|---|
| **Windows `.exe`** | ✅ **Alta** | PyInstaller funciona con Panda3D; hay que incluir `Config.prc`, las DLL de `panda3d/bin` y los assets de cada juego. Es el entregable principal. |
| **Web** | ❌ **No con Ursina** | Ursina no soporta web y Panda3D no tiene backend WebGL publicado. Las alternativas reales son (a) portal web con marcadores + juegos descargables, o (b) reescribir los minijuegos en tecnología web. |
| **Android `.apk`** | ⚠️ **Baja** | Panda3D no soporta Android oficialmente. Existen proyectos comunitarios (*UrsinaForMobile*) experimentales y con soporte táctil limitado. Alternativa: reimplementar en web y empaquetar con Capacitor. |

**Recomendación** (a decidir contigo, ver «Decisiones abiertas» en el plan):

- **Fase 4:** `.exe` con el stack actual. Es el único entregable multiplataforma de bajo riesgo.
- **Fase 5:** portal web (Astro/React + Supabase) que muestre los juegos, el ranking y permita
  descargar el `.exe`. Cubre el requisito «si es posible una web» sin reescribir nada.
- **Fase 6:** decidir si el `.apk` se aborda vía *UrsinaForMobile* (riesgo alto) o reimplementando
  la arcade en web (más trabajo, pero resuelve web + Android de una vez).

---

## 8. Notas técnicas para el plan

- **Recursos duplicados:** `BlastOff/bg1.png` y `Escape del bosque/bg1.png` son idénticos (SHA-256);
  también lo son `BlastOff/bell.ogg` ↔ `Escape del bosque/coin.ogg` y
  `BlastOff/end.ogg` ↔ `Escape del bosque/gameover.ogg`. Candidatos a `shared_assets/`.
- **Recursos sin uso:** ~1.9 MB en Escape del bosque (`coin.jpg`, `gem.ogg`, `grass.jpg`) y ~100 KB
  en BlastOff (`basket0-2.ogg`). Los `diamond1-7.png` no están exentos: su nombre se construye con
  `randint`, así que **sí** se usan.
- **Modelos sin comprimir:** `Escape del bosque` carga `.obj` (hasta 9.9 MB) mientras tiene los
  equivalentes `.bam` en `models_compressed/` sin usar. Cambiar a `.bam` acelera el arranque.
- **Tamaño del repo:** 56 MB, dominado por música (15 MB) y modelos (26 MB). Aceptable para git;
  si crece, valorar Git LFS.
- **Dos instalaciones de Python:** conviene fijar una sola (ver plan, fase 0).

---

## 9. Documentación

| Documento | Contenido |
|---|---|
| [`PLAN_DESARROLLO.md`](PLAN_DESARROLLO.md) | Fases, backlog de bugs con archivo y línea, contrato de juego, esquema de Supabase, riesgos y decisiones abiertas. |
| [`README.md`](README.md) | Este documento: qué es el proyecto, estado y cómo ejecutarlo. |

---

## 10. Créditos

- **Código:** Juan Francisco Hernandez Camacho.
- **Asesoría académica:** Francisco Alonso Ochoa Reyes.
- **Recursos gráficos y sonoros:** de práctica y de bancos de recursos libres; la autoría individual
  y las licencias están **pendientes de documentar** en `CREDITS.md` (tarea de la fase 0 del plan).

## 11. Licencia

Pendiente de definir. Propuesta: **MIT** para el código y respetar la licencia de cada recurso
gráfico/sonoro en `CREDITS.md`.
