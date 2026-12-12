# Plan de desarrollo — Arcade 3D

**Proyecto:** Arcade 3D — prácticas de *Programación Gráfica en 3D*
**Alumno:** Juan Francisco Hernandez Camacho · **Profesor:** Francisco Alonso Ochoa Reyes
**Versión del plan:** 0.1 · **Última actualización:** 2026-12-12

---

## 0. Resumen ejecutivo

Hay **dos juegos jugables** hechos con Ursina (Python) en 2024 que hoy corren, pero que nunca se
terminaron: no tienen menú, pausa, récord guardado, empaquetado ni red. El objetivo final es una
**arcade única** con `.exe`, web y (si es viable) `.apk`, con puntuaciones en Supabase.

**Principio rector de este plan:** *no se empaqueta ni se conecta a la nube lo que todavía no es
divertido ni estable.* Por eso el orden es: **estabilizar → refactorizar → jugar y ajustar → medir →
empaquetar → ranking**. El ranking es lo último porque un marcador encima de un juego con bugs sólo
hace visible el bug.

| Fase | Objetivo | Duración estimada |
|---|---|---|
| 0 | Repositorio, entorno reproducible, licencias | 1 semana |
| 1 | Erradicar bugs bloqueantes (P0) de ambos juegos | 1–2 semanas |
| 2 | Contrato de juego + lanzador de la arcade | 2–3 semanas |
| 3 | Refinar jugabilidad (con *playtests*) | 2 semanas |
| 4 | Persistencia local + Supabase + leaderboard | 2 semanas |
| 5 | Empaquetado `.exe` | 1–2 semanas |
| 6 | Portal web | 1–2 semanas |
| 7 | `.apk` (decisión y, si aplica, ejecución) | 2–6 semanas |
| 8 | Release, CI y documentación final | 1 semana |

Las fases 5–7 pueden solaparse; la 3 conviene repetirla después de cada hito importante.

---

## 1. Visión y alcance

### 1.1 Qué es «la arcade»

Una aplicación de escritorio con:

1. **Menú** con la lista de juegos (título, miniatura, récord personal, récord global).
2. **Ejecución** de cada juego desde ese menú.
3. **Resultado** de cada partida capturado automáticamente (puntuación, duración, escenario).
4. **Marcadores**: local siempre; en Supabase cuando haya red.
5. **Ajustes** mínimos: nombre de jugador, volumen, pantalla completa.

### 1.2 Fuera de alcance (por ahora)

- Multijugador online.
- Editor de niveles.
- Cuentas de usuario con contraseña (se usará identidad anónima + apodo).
- Monetización, analytics, telemetría.

### 1.3 Criterios de éxito medibles

| Métrica | Objetivo |
|---|---|
| Estabilidad | 30 min de partida continua por juego sin excepción ni caída de FPS por debajo de 30 |
| Reinicio | 20 reinicios consecutivos sin fuga de entidades ni estado corrupto |
| Arranque de la arcade | < 3 s hasta el menú en un equipo con SSD |
| Arranque de Escape del bosque | < 5 s hasta el gameplay (hoy > 10 s por los `.obj`) |
| Rendimiento | 60 FPS estables en 1280×720 en el equipo de desarrollo |
| Tamaño del `.exe` | < 250 MB (Panda3D pesa; es normal) |
| Marcador | Una partida aparece en Supabase en < 2 s o queda en cola y se sincroniza al reabrir |

---

## 2. Diagnóstico de partida

Lo verificado el 2026-12-12:

| Comprobación | Resultado |
|---|---|
| `python -m py_compile` de ambos juegos | ✅ Sin errores |
| Importación de `ursina`, `panda3d`, `perlin_noise` | ✅ OK con Python 3.14.3 |
| Versiones instaladas | Ursina 8.3.0 · Panda3D 1.10.16 · panda3d-gltf 1.3.0 · panda3d-simplepbr 0.13.1 · perlin-noise 1.13 · numpy 2.4.6 · Pillow 12.2.0 |
| Entorno virtual | ❌ No existe; todo está en `site-packages` del usuario |
| Repositorio git | ❌ No existía (se inicializa en la fase 0) |
| Tamaño del proyecto | 56.5 MB (BlastOff 0.5 MB · Escape del bosque 56 MB) |
| APIs dudosas comprobadas | ✅ `Entity.shake()`, `destroy(entity, delay=)` y `application.pause()/resume()` existen en Ursina 8.3 |
| Recursos duplicados entre juegos | 3 archivos idénticos por SHA-256 (fondo, moneda, game over) |
| Modelos `.bam` sin usar | `Escape del bosque/models_compressed/` — 20 MB de versiones comprimidas ignoradas |

**Conclusión:** el código es rescatable. Los problemas son de arquitectura (estado global, sin
máquina de estados, sin contrato de resultado) y de unos pocos bugs concretos, no de base técnica.

---

## 3. Backlog de depuración

Prioridades: **P0** rompe la partida o la hace injugable · **P1** afecta a la jugabilidad o al
rendimiento de forma perceptible · **P2** deuda técnica o pulido.

### 3.1 BlastOff — `BlastOff/Juego 3.py`

| ID | Prioridad | Ubicación | Problema | Arreglo propuesto |
|---|---|---|---|---|
| **B-01** | P0 | `:84–92` | Dentro de `for bomb2 in bombs2` la condición usa `bomb.y` (variable que quedó del bucle anterior) en vez de `bomb2.y`. Las bombas b1/b2 se reciclan de forma errática o se pierden fuera de pantalla. | Cambiar a `if bomb2.y < -5:`. Idealmente: una sola función `respawn_if_offscreen(item)`. |
| **B-02** | P0 | `:108–111` | El «game over» es `application.pause()`: la app queda congelada, sin reinicio posible; hay que matar el proceso. Además crea un `Text` nuevo cada vez que se dispara. | Máquina de estados `MENU / PLAYING / GAMEOVER`, pantalla de fin de partida con puntuación y récord, y reinicio limpio (`application.resume()` si se pausó). |
| **B-03** | P0 | `:112–123` | Los umbrales 200/1000/2000 sólo cambian textura y escala hacia arriba. Si la puntuación baja, el personaje se queda con el sprite y el tamaño «mejorados» (y el `collider` crece, lo que hace la partida más difícil sin motivo). | Calcular el nivel con una función `get_stage_index(score)` y aplicarlo cuando cambie, como ya hace Escape del bosque. |
| **B-04** | P1 | `:19, 52–56` | `clamp` sólo en `x`; el personaje puede salir por arriba o por abajo de la pantalla. | Limitar también `y` al rango jugable. |
| **B-05** | P1 | `:72, 81, 91, 99` | Se instancia `Audio(...)` en cada colisión y nunca se destruye: fuga de entidades y sonidos solapados. | Precargar un `Audio` por efecto y llamar `.play()`. |
| **B-06** | P1 | `:21–49` | No hay curva de dificultad: las velocidades son `uniform(-0.5, -3)` fijas para toda la partida. | Escalar velocidad y frecuencia de bombas con la puntuación o el tiempo. Degradar el imán/cámara lenta a duraciones decrecientes. |
| **B-07** | P1 | `:62` | Moneda y diamante comparten `bell.ogg`: el jugador no distingue premio de premio. | Sonido propio para moneda. |
| **B-08** | P1 | `:109` | El `Text` de fin de partida no está en `camera.ui` ni se guarda en una variable: no se puede reutilizar ni ocultar. | Crear la UI una sola vez, como en Escape del bosque. |
| **B-09** | P1 | — | No hay pausa (`Esc`), ni *mute*, ni récord, ni menú de inicio. | Incluir en la máquina de estados (B-02). |
| **B-10** | P2 | `:6–19` | Todo es estado global a nivel de módulo; imposible reiniciar sin reiniciar el proceso. | Encapsular en una clase `BlastOffGame` con `reset()`. |
| **B-11** | P2 | `:5` | No hay configuración de ventana (título, tamaño, vsync) ni `if __name__ == "__main__":`. | Añadir bloque de configuración y guarda de entrada. |
| **B-12** | P2 | `:29–49` | Los power-ups se crean una sola vez por tipo y pueden quedar inalcanzables; al recogerse reaparecen en posición aleatoria sin control. | Regla de *spawn* con distancia mínima al jugador y cadencia controlada. |
| **B-13** | P2 | nombre | El archivo se llama `Juego 3.py`, el juego `BlastOff`, el personaje `basket` y el arte es de bosque. | Unificar: `games/blastoff/game.py`, personaje `player`, y decidir el tema visual. |

### 3.2 Escape del bosque — `Escape del bosque/Escape del bosque.py`

| ID | Prioridad | Ubicación | Problema | Arreglo propuesto |
|---|---|---|---|---|
| **E-01** | P0 | `:613–647` | `start_game()` no reinicia `soda_active`, `soda_timer`, `original_speed`, `is_jumping`, `jump_count`, `space_was_held`, `current_stage`, ni limpia `fireballs`. Tras reiniciar: velocidad alterada para siempre, bolas de fuego de la partida anterior, doble salto disponible antes de tiempo. | Reiniciar **todas** las variables de estado en un único `reset_state()`, y destruir `fireballs` igual que se hace con `obstacles/coins/powerups`. Añadir una prueba de 20 reinicios. |
| **E-02** | P0 | `:503–514` | El *slowmo* multiplica `speed *= 0.5` sin comprobar si ya estaba activo; recogerlo dos veces lo apila (0.25×, 0.125×…) y `deactivate_slowmo` sólo deshace un factor (`*= 2`), así que la velocidad queda corrupta. | Ver §6.3: `speed` derivada de `base` + multiplicadores, nunca mutada acumulativamente. |
| **E-03** | P0 | `:516–528` | `deactivate_soda` hace `speed = original_speed`, un valor capturado antes y ya obsoleto. Cancela el *slowmo* y el incremento de dificultad por tiempo. | Igual que E-02: sistema único de modificadores. `original_speed` desaparece. |
| **E-04** | P1 | `:45–47` | Se cargan `.obj` (coin 9.9 MB, soda 2.8 MB, c4 0.7 MB…) cuando existen los `.bam` equivalentes en `models_compressed/` sin usar. El arranque se va a más de 10 s. | Cargar desde `models_compressed/*.bam` y borrar los `.obj`/`.mtl` del repo. Ganancia esperada: arranque 3–5× más rápido. |
| **E-05** | P1 | `:319–327` | Cada recogida crea 16 esferas **y 16 `PointLight`**: 32 entidades y un coste de iluminación enorme justo cuando el juego va rápido. | Un solo `PointLight` reutilizado, o partículas sin luz (sprites) con `blend`. |
| **E-06** | P1 | `:644–647` | El reinicio recoloca `x` y `z` de los bloques del suelo pero no recalcula `scale_y`, `y`, textura ni `is_water`: el terreno visible no coincide con la altura real que usa la física. | Regenerar el terreno con la misma función que al inicio (`create_ground_segment`). |
| **E-07** | P1 | `:595` | El `Text` de la soda se crea dentro de `update_ui()` con `texts.get('soda') or Text(...)`. Frágil y mezcla construcción de UI con actualización. | Añadirlo a `create_texts()`. |
| **E-08** | P1 | `:116–120, 649–655` | La música de escenario no se detiene al terminar la partida ni se reinicia al reiniciar; el estado de `stage_music` queda colgado. | `stop_music()` en `game_over()` y `play_stage_music(0)` en `start_game()`. |
| **E-09** | P1 | `:416–425` | Al chocar se hace `invoke(game_over, delay=0.5)` pero el estado ya está en `STATE_GAMEOVER`: medio segundo de congelación y riesgo de que el reinicio se dispare antes que el *game over*. | Un único `end_run()` que fije estado y reproduzca efectos sin `invoke` diferido, o manteniendo el estado en `PLAYING` hasta que el `invoke` dispare. |
| **E-10** | P1 | `:565–574` | Cada frame se recorren los 525 bloques del suelo para encontrar el que está bajo el jugador. | Calcular la altura con `get_terrain_height()` (ya existe) y consultar `is_water` con una rejilla `dict[(x, z)]`. |
| **E-11** | P1 | `:284–308` | Los power-ups aparecen en cualquier `x`, incluso encima de un enemigo o dentro del agua, y sin comprobar ocupación. | Reutilizar la lógica de `free_x` que ya usan los obstáculos. |
| **E-12** | P1 | `:200–240` | Enemigos y monedas pueden compartir celda (cada *spawn* sólo comprueba una de las dos listas) → moneda inalcanzable. | Una única función `occupied_cells(z)` que considere todas las entidades. |
| **E-13** | P1 | — | No hay pausa (`Esc`), ni *mute*, ni remapeo, ni instrucciones en pantalla más allá del prompt inicial. | HUD de controles en el menú + pausa. |
| **E-14** | P2 | `:149` | El título dice «ESCAPE DE CUBOLANDIA», la carpeta «Escape del bosque» y el arte es de bosque. | Decidir nombre y aplicarlo a carpeta, título y README. |
| **E-15** | P2 | `:66, 649–655` | El récord (`best_score`) vive en memoria: se pierde al cerrar. | Persistencia local en la fase 4. |
| **E-16** | P2 | `:182–183` | 525 cubos con 12 texturas distintas ⇒ muchísimos *draw calls* con texturas sin agrupar. | Atlas de texturas o `Texture` compartida + `UVMapping`; valorar instancing. |
| **E-17** | P2 | `:238–239` | Cada enemigo lleva dos cubos extra para la barra de vida. | `NodePath` compartido o barra 2D proyectada. |
| **E-18** | P2 | `:349` | Todos los enemigos rotan `90°/s` incluido el `E2` que salta, lo que despista visualmente. | Rotación sólo para los tipos que lo justifican. |
| **E-19** | P2 | `:1–676` | Sin `if __name__ == "__main__":`; `Ursina()` se instancia al importar, lo que impide importar el juego desde el lanzador. | Envolver en `def main()` (requisito de la fase 2). |
| **E-20** | P2 | `:404` | Una bola de fuego se destruye si `fb.z > player.z + 30`, pero al disparar hacia +z se aleja del jugador: el criterio funciona, aunque el `life_timer` es el que manda realmente. | Simplificar a un único criterio y documentarlo. |

### 3.3 Transversal

| ID | Prioridad | Problema | Arreglo |
|---|---|---|---|
| **X-01** | P0 | Las rutas de recursos son relativas al directorio de trabajo: si se lanza el juego desde otra carpeta, no carga texturas. | `asset_path()` basado en `__file__` y `sys._MEIPASS` (ver §7.1). |
| **X-02** | P1 | Ninguno de los dos juegos tiene `main()`, así que no pueden convivir en un lanzador. | Fase 2. |
| **X-03** | P1 | Estado global de módulo: dos partidas en el mismo proceso se contaminan. | Fase 2 (`Game` como clase o subproceso). |
| **X-04** | P1 | 3 archivos duplicados entre juegos, ~20 MB de modelos comprimidos sin usar y **1.9 MB de recursos sin referencia**: `coin.jpg` (1.8 MB), `gem.ogg` y `grass.jpg` en Escape del bosque; `basket0-2.ogg` en BlastOff. | Fase 0: borrar lo que no se usa y mover lo compartido a `shared_assets/`. Ojo: `diamond1-7.png` **sí** se usan (nombre construido con `randint`), no borrarlos. |
| **X-05** | P2 | Sin estilo ni análisis estático: nombres inconsistentes, líneas largas, imports sin usar. | `ruff` + `ruff format` (fase 0). |

**Total: 38 hallazgos — 7 P0, 19 P1 y 12 P2** (13 en BlastOff, 20 en Escape del bosque y 5
transversales). Con B-01, B-02, B-03, E-01, E-02, E-03 y X-01 resueltos, los dos juegos pasan de
«prototipo» a «jugable de principio a fin».

---

## 4. Fase 0 — Repositorio y entorno

**Objetivo:** que cualquier persona (o yo mismo en 6 meses) pueda clonar y ejecutar.

Tareas:

- [ ] `git init` + `.gitignore` + primer commit *(hecho en esta sesión)*.
- [ ] Decidir versión de Python y fijarla. Hay 3.14 (por defecto) y 3.11 en la máquina.
      Recomendación: **3.11** para desarrollo y empaquetado, por madurez de PyInstaller y del
      ecosistema Panda3D; 3.14 funciona pero el empaquetado está menos probado.
- [ ] Crear `.venv` con esa versión e instalar `requirements.txt` + `requirements-dev.txt`.
- [ ] Verificar los juegos dentro del `.venv` (no en el `site-packages` global).
- [ ] `CREDITS.md` con la procedencia y licencia de cada recurso gráfico y sonoro.
- [ ] Depurar recursos sin uso y mover los compartidos a `shared_assets/` (X-04).
- [ ] Renombrar archivos con espacios (`Juego 3.py`) y unificar nombres (B-13, E-14).
- [ ] Añadir `ruff` y `ruff format`; ejecutar sobre los juegos sin cambiar comportamiento.

**Criterio de salida:** `git clone` en una carpeta limpia + `pip install -r requirements.txt` +
ejecutar ambos juegos sin tocar nada más.

---

## 5. Fase 1 — Depuración (P0 y P1)

**Objetivo:** que los juegos sean estables y justos antes de tocarlos más.

Orden recomendado (cada paso deja algo jugable):

1. **B-02** (máquina de estados de BlastOff) — sin esto no se puede ni reiniciar.
2. **E-01** (`reset_state()` completo) — el bug más visible de Escape.
3. **B-01** (reciclado de bombas) y **B-03** (umbrales de nivel).
4. **E-02 + E-03 + §6.3** (sistema de multiplicadores de velocidad).
5. **E-04** (`.bam`) — arranque rápido para poder iterar cómodamente.
6. **E-05** (efectos de recogida), **E-06** (terreno al reiniciar), **E-10** (búsqueda del bloque).
7. Resto de P1: B-04, B-05, B-06, B-07, B-08, E-07, E-08, E-09, E-11, E-12, E-13.

**Protocolo de *playtest* mínimo (repetir al final de cada sesión):**

- [ ] Partida completa hasta el *game over* sin excepciones en consola.
- [ ] 20 reinicios seguidos: puntuación a 0, velocidad inicial correcta, sin entidades fantasma.
- [ ] Recoger cada power-up dos veces seguidas y verificar que los tiempos no se apilan.
- [ ] Alcanzar los 4 escenarios y volver a bajar de puntuación (comprobar que el nivel baja).
- [ ] `Esc` en mitad de partida y volver (cuando exista pausa).
- [ ] Medir FPS con el HUD de la consola; anotar en `docs/playtests.md`.

**Criterio de salida:** rúbrica de *playtest* completa y 30 min sin caídas. Cero bugs P0 abiertos.

---

## 6. Fase 2 — Contrato de juego y lanzador

**Objetivo:** que la arcade pueda ejecutar cualquier juego sin tocar su código.

### 6.1 Decisión de arquitectura: subproceso (recomendada)

Dos opciones:

| | **A. Subproceso** ✅ | **B. En proceso** |
|---|---|---|
| Cómo | El lanzador arranca cada juego como proceso hijo | El lanzador importa `game.main()` |
| Ventajas | Aislamiento total: si un juego cae, la arcade sigue. `Ursina()` se instancia una vez por proceso. Recursos liberados al salir. | Una sola ventana, transiciones más rápidas. |
| Inconvenientes | Unos milisegundos de más al arrancar; dos ventanas (se oculta la del lanzador). | `Ursina()` es efectivamente un singleton; liberar audio y escena entre juegos es frágil. |
| Riesgo | Bajo | Alto |

**Se adopta A.** Es el mismo patrón que usan los lanzadores de verdad y, sobre todo, permite seguir
desarrollando los juegos por separado.

### 6.2 Contrato de resultado

Cada juego, al terminar una partida, escribe un JSON en la ruta que le indique el lanzador mediante
la variable de entorno `ARCADE_RESULT_PATH`. Se usa **archivo y no `stdout`** porque Panda3D escribe
su propio log en la salida estándar y sería frágil de parsear.

```json
{
  "game": "blastoff",
  "version": "0.1.0",
  "score": 1250,
  "duration_ms": 214300,
  "stage_reached": 3,
  "ended_reason": "score_below_zero",
  "started_at": "2026-12-12T18:04:11Z",
  "extra": { "coins": 120, "diamonds": 40, "bombs": 3 }
}
```

`ended_reason` ∈ `game_over` · `quit` · `crash`. Si el juego se cierra sin resultado, el lanzador lo
trata como `quit` y no envía nada al marcador (un cierre no es una puntuación).

```python
# core/result.py  (esqueleto)
import json, os
from dataclasses import dataclass, asdict

@dataclass
class GameResult:
    game: str
    version: str
    score: int
    duration_ms: int
    stage_reached: int = 0
    ended_reason: str = "game_over"

    def publish(self) -> None:
        path = os.environ.get("ARCADE_RESULT_PATH")
        if not path:
            return                      # ejecución suelta: no hay marcador, no pasa nada
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(asdict(self), fh, ensure_ascii=False)
```

```python
# arcade/runner.py  (esqueleto)
import json, os, subprocess, sys, uuid
from pathlib import Path

RUNS = Path(os.environ["LOCALAPPDATA"]) / "Arcade3D" / "runs"

def run_game(game_id: str) -> dict | None:
    RUNS.mkdir(parents=True, exist_ok=True)
    out = RUNS / f"{uuid.uuid4().hex}.json"
    env = {**os.environ, "ARCADE_RESULT_PATH": str(out)}

    if getattr(sys, "frozen", False):
        cmd = [sys.executable, "--game", game_id]     # el propio .exe se relanza
    else:
        cmd = [sys.executable, "-m", f"games.{game_id}.game"]

    subprocess.run(cmd, env=env, check=False)
    return json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
```

> En el `.exe` empaquetado, `sys.executable` es el propio binario: por eso `main.py` debe leer
> `--game` **antes** de construir el menú y limitarse a ejecutar ese juego.

### 6.3 Sistema de modificadores de velocidad (arregla E-02 y E-03)

Una sola fuente de verdad: la velocidad **se calcula**, no se multiplica y desmultiplica.

```python
class SpeedController:
    def __init__(self, base: float):
        self.base = base          # la dificultad por tiempo escribe aquí
        self.slowmo = False
        self.soda = False

    @property
    def value(self) -> float:
        factor = 1.0
        if self.slowmo:
            factor *= 0.5
        if self.soda:
            factor *= 1.6
        return self.base * factor
```

Ventajas: recoger dos veces el mismo power-up no apila nada, terminar uno no corrompe al otro y el
incremento de dificultad (`base += 0.4`) sigue funcionando. Se puede probar sin abrir ventana.

### 6.4 Tareas

- [ ] Envolver cada juego en `def main()` con guarda `if __name__ == "__main__":` (E-19).
- [ ] Añadir `asset_path()` y migrar todas las rutas (X-01).
- [ ] Implementar `core/result.py` y `publish()` al terminar partida en ambos juegos.
- [ ] Implementar `arcade/registry.py` con el catálogo de juegos.
- [ ] Implementar el menú del lanzador (Ursina `Button` o similar) con: título, miniatura,
      récord local, récord global y botón Jugar.
- [ ] Ocultar el lanzador mientras corre el juego y recuperarlo al volver.
- [ ] Manejar el caso «el juego no escribió resultado».

**Criterio de salida:** desde el menú se lanzan los dos juegos, se juega, se vuelve al menú y el
resultado se registra en la base local. Si un juego se cierra a lo bruto, la arcade sigue viva.

---

## 7. Fase 3 — Jugabilidad

**Objetivo:** que sea divertido, no sólo estable.

- **Curva de dificultad** en ambos juegos con tabla explícita (velocidad, frecuencia de obstáculos,
  duración de power-ups por minuto jugado). Hoy BlastOff no tiene curva y Escape sólo sube velocidad.
- **Feedback:** *juice* mínimo — sacudida de cámara, parpadeo de la puntuación al sumar, flash al
  recibir daño, sonido distinto por tipo de recogida (B-07).
- **Legibilidad:** que el jugador entienda por qué perdió. En Escape, indicar qué enemigo golpeó;
  en BlastOff, distinguir visualmente las bombas de −10 y de −50.
- **Balance de power-ups:** duraciones y probabilidades; hoy el escudo dura 10 s y la cámara lenta 5 s
  sin criterio documentado.
- **Curva de puntuación:** en BlastOff, −50 por bomba con +1 por moneda es una relación muy dura;
  revisar con datos de partidas reales.
- **Accesibilidad mínima:** remapeo de teclas, volumen, opción de ventana completa.

**Herramienta:** registrar cada partida en local (`docs/playtests.md` + JSON) para decidir con datos
en vez de con sensación. Cinco partidas por sesión con puntuación, duración y causa de muerte.

**Criterio de salida:** dos personas distintas juegan 10 minutos y saben qué hacer sin explicación.

---

## 8. Fase 4 — Persistencia y Supabase

### 8.1 Local primero

SQLite en `%LOCALAPPDATA%\Arcade3D\arcade.db`:

```sql
create table runs (
  id            integer primary key autoincrement,
  game_id       text    not null,
  score         integer not null,
  duration_ms   integer not null,
  stage_reached integer default 0,
  played_at     text    not null,
  synced        integer not null default 0
);
```

Toda partida se guarda siempre en local; la nube es un extra, nunca un requisito para jugar.

### 8.2 Esquema en Supabase

```sql
-- catálogo
create table games (
  id          text primary key,          -- 'blastoff', 'escape_bosque'
  title       text not null,
  sort_order  integer not null default 0
);

-- partidas
create table scores (
  id             bigint generated always as identity primary key,
  game_id        text not null references games(id),
  player_id      uuid not null,                    -- auth.uid() anónimo
  player_name    text not null check (char_length(player_name) between 1 and 24),
  score          integer not null check (score between 0 and 1000000),
  duration_ms    integer not null check (duration_ms between 1000 and 3600000),
  stage_reached  integer not null default 0,
  client_version text,
  created_at     timestamptz not null default now()
);

create index scores_game_best_idx on scores (game_id, score desc, created_at desc);

-- récord por jugador y juego
create view leaderboard as
select game_id,
       player_name,
       max(score)      as best_score,
       count(*)        as runs,
       max(created_at) as last_played
from scores
group by game_id, player_name;

-- marcador semanal
create view leaderboard_weekly as
select game_id, player_name, max(score) as best_score
from scores
where created_at > now() - interval '7 days'
group by game_id, player_name;
```

### 8.3 Seguridad (RLS)

```sql
alter table scores enable row level security;
alter table games  enable row level security;

create policy "games: lectura pública"  on games  for select using (true);
create policy "scores: lectura pública" on scores for select using (true);

-- sin policy de INSERT para anon: sólo la Edge Function (service_role) inserta
```

- El cliente **nunca** lleva la `service_role`. Sólo `SUPABASE_URL` + `SUPABASE_ANON_KEY` en `.env`.
- Autenticación anónima de Supabase (`signInAnonymously`) para tener `auth.uid()` estable por
  dispositivo.
- Validación del lado servidor en una Edge Function `submit-score`: rango de puntuación, duración
  mínima, coherencia puntuación/segundo máxima, límite de envíos por jugador y hora.

> **Aviso honesto:** cualquier clave incluida en un `.exe` se puede extraer, y un cliente puede
> mentir sobre su puntuación. La mitigación real es la validación de plausibilidad en servidor, no
> el secreto de la clave. Para un proyecto académico es suficiente; se documenta como limitación
> conocida en `docs/seguridad.md`.

### 8.4 Sincronización

- Cola `runs` con `synced = 0`.
- Al abrir la arcade y al terminar cada partida: subir pendientes con reintentos y *backoff*.
- Si no hay red, la arcade funciona igual y muestra el marcador local.
- Fusionar en la vista: récord local vs. global, marcado visualmente.

### 8.5 Tareas

- [ ] Crear el proyecto en Supabase + tablas + vistas + RLS.
- [ ] Cliente Python (`core/supabase_client.py`) con `httpx` o `supabase-py`.
- [ ] Edge Function `submit-score` con validación.
- [ ] Cola local y sincronización.
- [ ] Pantalla de marcador: top 10 global, top 10 semanal, mis mejores.
- [ ] Entrada de apodo en el menú (validada y persistida).
- [ ] `.env.example` + `python-dotenv`.

**Criterio de salida:** se juega sin red, se apaga, se enciende con red y las partidas aparecen en el
marcador global sin perder ninguna.

---

## 9. Fase 5 — Empaquetado `.exe`

- **PyInstaller en modo *one-folder*** (no `--onefile`): arranca más rápido y evita falsos positivos
  de antivirus.
- Contenido obligatorio:
  - `panda3d/etc/Config.prc` junto al ejecutable.
  - DLL de `panda3d/bin/` (usar `collect_all('panda3d')` en el `.spec`).
  - `panda3d-gltf` y `panda3d-simplepbr` (sus DLL también).
  - Assets de cada juego, con rutas resueltas por `asset_path()`.
- `--noconsole` sólo en la versión final: en desarrollo, consola visible y log a archivo.
- Probar **en una máquina sin Python instalado** (máquina virtual limpia).
- Icóno propio y metadatos de versión.

**Criterio de salida:** un `.exe` que, en un Windows limpio, abre el menú, lanza ambos juegos y
guarda la puntuación.

---

## 10. Fase 6 — Portal web

Dado que Ursina no puede ejecutarse en el navegador (§11), se separa el problema:

- **Portal (sí):** sitio estático (`Astro` o `React` + Vite) en Cloudflare Pages/Vercel con
  descripción de la arcade, capturas, tabla de récords leída de Supabase, y botón de descarga del
  `.exe`. Coste bajo, riesgo bajo, y cumple «que sirva como arcade para probar todos los juegos»
  como escaparate.
- **Jugar en el navegador (no, por ahora):** implicaría reescribir los juegos en WebGL/Phaser o
  WebAssembly. Se decide en la fase 7.

**Criterio de salida:** URL pública con el marcador real en vivo.

---

## 11. Fase 7 — Web jugable y `.apk`: decisión

| Opción | Qué implica | Coste | Riesgo | Resultado |
|---|---|---|---|---|
| **A. Sólo portal web + `.exe`** | Lo descrito en la fase 6 | Bajo | Bajo | Web informativa; Android no |
| **B. *UrsinaForMobile*** | Portar los dos juegos con el proyecto comunitario de Panda3D en Android | Medio | **Alto**: soporte táctil mínimo (un sólo evento tipo ratón), sin garantías, mantenimiento incierto | `.apk` experimental |
| **C. Reescribir en web** | Los dos juegos en Phaser/Three.js; luego `.apk` con Capacitor | Alto | Medio | **Web jugable + `.apk`** de una vez |
| **D. Híbrido** | Mantener los `.exe` (Ursina, válidos como práctica) y construir una versión web aparte para Android | Alto | Medio | Ambos, con doble mantenimiento |

**Recomendación:** ejecutar **A** ahora (fase 6) y decidir **B/C/D** después de la fase 4, cuando el
producto de escritorio ya funcione y se sepa cuánto tiempo real hay disponible.

---

## 12. Calidad y CI

- **Estilo:** `ruff` + `ruff format`; pre-commit opcional.
- **Pruebas:** `pytest` sólo para lógica pura y sin ventana — `SpeedController`, cálculo de nivel,
  serialización de `GameResult`, cola de sincronización, validación de puntuación. No se automatiza
  el render.
- **CI (GitHub Actions, `windows-latest`):** instalar dependencias, `ruff check`, `pytest`, y en
  *tags*, construir el `.exe` y adjuntarlo al release.
- **Rendimiento:** medir FPS y tiempo de arranque en cada hito; anotar en `docs/rendimiento.md`.
- **Definición de terminado** de cualquier tarea: compila, pasa `ruff`, se ha jugado, y está
  registrado en este plan (tarea marcada).

---

## 13. Riesgos

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| PyInstaller + Panda3D + Python 3.14 da problemas | Media | Alto | Fijar Python 3.11 para empaquetar; probar el `.exe` en la fase 5 y no al final |
| El `.apk` no es viable con este stack | Alta | Medio | Decidir con la tabla de §11; el `.exe` y el portal no dependen de ello |
| El alcance crece sin control (más juegos, más features) | Alta | Alto | Una fase por vez; nada nuevo hasta cerrar la anterior |
| Assets sin licencia clara | Media | Medio | `CREDITS.md` en la fase 0; sustituir si alguna licencia no permite distribuir |
| Los juegos no son divertidos ni refinados | Media | Alto | Fase 3 con *playtests* y datos, antes del ranking |
| Falta de tiempo por la escuela | Alta | Alto | Fases 0–2 y 5 ya dan un producto entregable y demostrable |
| Fugas de entidades de Ursina | Media | Medio | Protocolo de 20 reinicios; contadores de entidades en el HUD de depuración |

---

## 14. Decisiones abiertas

Necesitan tu criterio; conviene cerrarlas antes de la fase 2:

1. **Nombre del proyecto:** ¿«Arcade 3D», «Cubolandia Arcade», «Arcade UADEO»…? Afecta al título de
   ventana, al portal y al nombre del `.exe`.
2. **Tema de BlastOff:** el arte actual es de bosque y el nombre es espacial, y Escape del bosque
   también es de bosque. ¿Se unifican ambos bajo una misma estética?
3. **Prioridad de plataforma:** ¿`.exe` primero y Android sólo si sobra tiempo, o Android es
   requisito de entrega?
4. **Identidad del jugador:** ¿sólo un apodo por defecto, o cuenta anónima persistente por
   dispositivo? (recomendado: apodo + `auth.uid()` anónimo).
5. **¿Reestructurar carpetas ahora** (`games/<id>/`) o después de la fase 1, cuando los bugs P0 estén
   cerrados? (recomendado: después).
6. **Versión de Python a fijar:** ¿3.11 (más segura para empaquetar) o 3.14 (la que ya funciona)?
7. **¿Se conservan los juegos como práctica de la materia** (misma estética y controles) o se
   rediseñan como producto?

---

## 15. Calendario sugerido

Suponiendo ~8 h/semana, en paralelo con la escuela:

| Semanas | Fase | Hito |
|---|---|---|
| 1 | 0 | **M1** Repo reproducible y limpio |
| 2–3 | 1 | **M2** Los dos juegos sin bugs P0, 30 min estables |
| 4–6 | 2 | **M3** Lanzador funcionando con ambos juegos |
| 7–8 | 3 | **M4** Jugabilidad ajustada con datos de *playtest* |
| 9–10 | 4 | **M5** Leaderboard en vivo en Supabase |
| 11–12 | 5 | **M6** `.exe` distribuible |
| 13–14 | 6 | **M7** Portal web publicado |
| 15+ | 7 | **M8** Decisión y, si aplica, `.apk` |

---

## 16. Registro de avance

- [x] Diagnóstico inicial del código y del entorno
- [x] `README.md` y `PLAN_DESARROLLO.md`
- [x] `.gitignore`, `requirements.txt`, `requirements-dev.txt`, repositorio git inicializado
- [ ] Fase 0 completada
- [ ] Fase 1 completada
- [ ] Fase 2 completada
- [ ] Fase 3 completada
- [ ] Fase 4 completada
- [ ] Fase 5 completada
- [ ] Fase 6 completada
- [ ] Fase 7 decidida
