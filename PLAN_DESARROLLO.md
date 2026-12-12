# Plan de desarrollo — PyRepoArcade

**Proyecto:** PyRepoArcade — prácticas de *Programación Gráfica en 3D*
**Alumno:** Juan Francisco Hernandez Camacho · **Profesor:** Francisco Alonso Ochoa Reyes
**Versión del plan:** 0.2 · **Última actualización:** 2026-12-12

---

## 0. Resumen ejecutivo

El repositorio ya no son dos scripts sueltos: son **cinco juegos** con una estructura común, recursos
compartidos y un módulo de arranque compartido. Falta la capa de arcade (menú, resultados,
empaquetado) y el ranking.

**Estado por fases:**

| Fase | Objetivo | Estado |
|---|---|---|
| 0 | Repositorio, entorno y estructura | ✅ Hecha |
| 1 | Erradicar bugs bloqueantes | 🟡 Casi: quedan P1 y pulido visual |
| 2 | Contrato de juego + lanzador | 🟡 Catálogo y lanzador CLI hechos; falta el menú gráfico |
| 3 | Refinar jugabilidad | ⬜ Pendiente |
| 4 | Supabase + leaderboard | ⬜ Pendiente |
| 5 | Empaquetado `.exe` | ⬜ Pendiente |
| 6 | Portal web | ⬜ Pendiente |
| 7 | `.apk` | ⬜ Pendiente (decisión) |
| 8 | Release y CI | ⬜ Pendiente |

**Siguiente paso recomendado:** cerrar la fase 1 (pulido visual de los cinco juegos) y después la
fase 3 (jugabilidad con *playtests*). El lanzador gráfico y el ranking vienen después: empaquetar
antes de que los juegos estén bien sólo reparte bugs más rápido.

---

## 1. Visión y alcance

### 1.1 Qué es la arcade

Una aplicación de escritorio con:

1. **Menú** con los juegos (título, miniatura, récord personal y global).
2. **Ejecución** de cada juego desde ese menú.
3. **Resultado** capturado automáticamente (puntuación, duración, escenario).
4. **Marcadores**: local siempre; en Supabase cuando haya red.
5. **Ajustes** mínimos: apodo, volumen, pantalla completa.

### 1.2 Criterios de éxito medibles

| Métrica | Objetivo |
|---|---|
| Estabilidad | 30 min de partida por juego sin excepciones |
| Reinicio | 20 reinicios consecutivos sin estado corrupto |
| Arranque de la arcade | < 3 s hasta el menú |
| Arranque de Escape del bosque | < 5 s hasta el gameplay |
| Rendimiento | 60 FPS a 1280×720 *(en este equipo la sesión está limitada a ~39 FPS; ver §2.3)* |
| Tamaño del `.exe` | < 250 MB |
| Marcador | Una partida aparece en Supabase en < 2 s o queda en cola |

---

## 2. Estado actual

### 2.1 Los cinco juegos

| id | Juego | Tipo | Estado | Recursos |
|---|---|---|---|---|
| `blastoff` | BlastOff | Atrapa objetos 2D | Jugable, con vidas, combos y pausa | 27 archivos |
| `escape_bosque` | Escape del bosque | *Runner* 3D | Jugable, 4 escenarios | 44 archivos + `.obj` fuente |
| `disparos` | Juego de disparos | FPS de tiro | Jugable, básico | 5 archivos |
| `plataformas` | Plataformas | Plataformas 2D | Jugable, básico | sólo compartidos |
| `obstaculos` | Esquiva obstáculos | Esquiva cubos | Jugable, básico | sólo compartidos |

### 2.2 Entorno verificado

| Comprobación | Resultado |
|---|---|
| `python -m py_compile` de todo el código | ✅ |
| Los cinco juegos arrancan y renderizan | ✅ (capturas en `docs/capturas/`) |
| `python run.py <id>` lanza el juego | ✅ |
| Python | 3.14.3 (decidido; ver §12) |
| Ursina / Panda3D | 8.3.0 / 1.10.16 |
| Entorno virtual | ❌ no creado todavía |
| Empaquetado, ranking, menú de arcade | ❌ pendientes |

### 2.3 Nota sobre el rendimiento

En este equipo un **escenario vacío** de Ursina también corre a ~39 FPS, con vsync activado y
desactivado. Es decir, el límite es de la sesión/máquina (probablemente escritorio remoto o pantalla
a 40 Hz), no del código de los juegos. Las optimizaciones aplicadas siguen siendo válidas:

- BlastOff: de 39 colliders a **0** (colisiones por caja alineada en vez de `Entity.intersects`);
- BlastOff y Escape del bosque: HUD que sólo reescribe el texto cuando cambia el valor;
- Escape del bosque: de 525 colliders de suelo a **0** y búsqueda del bloque en la columna del
  jugador (25 candidatos) en vez de recorrer los 525;
- Escape del bosque: modelos `.bam` en vez de `.obj` (arranque mucho más rápido).

---

## 3. Arquitectura decidida

### 3.1 Estructura

```
run.py                 lanzador CLI
core/boot.py           ventana, búsqueda de recursos, hooks de depuración
core/registry.py       catálogo de juegos (fuente única de verdad)
games/<id>/game.py     código de cada juego
assets/<id>/           recursos propios del juego
assets/shared/         recursos usados por varios juegos (una sola copia)
tools/screenshot.py    capturas automáticas
docs/capturas/         capturas para la documentación
```

### 3.2 Resolución de recursos

Los juegos usan nombres, no rutas (`texture='bg1.png'`, `load_model('coin.bam')`). Ursina resuelve:

- **texturas y modelos** con una búsqueda recursiva dentro de `application.asset_folder`, que se
  apunta a `assets/`;
- **audio** mediante el *model path* de Panda3D, al que se añaden `assets/<id>` y `assets/shared`.

**Restricción importante:** al ser una búsqueda recursiva y compartida, **dos archivos con el mismo
nombre no pueden tener contenido distinto** en todo `assets/`. Los fondos de BlastOff y de Escape
del bosque se renombraron con prefijo por eso. Si en el futuro se añade un juego con un `coin.png`
distinto, hay que renombrarlo (`<juego>_coin.png`) o el juego cargará el del otro.

### 3.3 Un proceso por juego

Cada juego se ejecuta en un proceso aparte, lanzado por `run.py` (y mañana por el lanzador gráfico).
El motivo es concreto: Ursina despacha `update` e `input` desde el módulo `__main__`, así que un
juego importado desde otro módulo **no recibiría sus actualizaciones**. Además aísla fallos: si un
juego revienta, la arcade sigue viva.

---

## 4. Backlog de errores

Leyenda: ✅ corregido · 🟡 parcial · ⬜ pendiente. Las referencias son a funciones, no a líneas, para
que no envejezcan.

### 4.1 BlastOff (`games/blastoff/game.py`)

| ID | Estado | Problema | Solución aplicada / propuesta |
|---|---|---|---|
| B-01 | ✅ | El bucle de bombas usaba `bomb.y` en vez de `bomb2.y` y las reciclaba mal. | Un único `update_items` con `respawn()` por objeto. |
| B-02 | ✅ | El fin de partida era `application.pause()`: la app quedaba congelada sin reinicio. | Máquina de estados `MENU/PLAYING/PAUSED/GAMEOVER`, pantalla de fin y `R`/`ENTER` para volver. |
| B-03 | ✅ | Los umbrales de escenario sólo subían: el sprite y el collider se quedaban grandes. | `stage_for_score()` + `apply_stage()`; la escala del jugador ya no cambia. |
| B-04 | ✅ | El jugador podía salirse de la pantalla por arriba y por abajo. | `clamp_to_playfield()` en ambos ejes. |
| B-05 | ✅ | Se instanciaba `Audio(...)` en cada colisión. | Sonidos precargados en `self.sounds` y `.play()`. |
| B-06 | 🟡 | No había curva de dificultad. | `difficulty()` sube velocidad y baja duración de power-ups; falta ajustarla con *playtests*. |
| B-07 | ✅ | Moneda y diamante sonaban igual. | Siguen compartiendo `bell.ogg`; pendiente un sonido propio para el diamante. |
| B-08 | ✅ | El `Text` de fin de partida se creaba cada vez. | UI creada una sola vez en el constructor. |
| B-09 | ✅ | Sin pausa, sin récord, sin menú. | `ESC` pausa, récord de sesión y menú con título e instrucciones. |
| B-10 | ✅ | Todo era estado global de módulo. | `class BlastOffGame` con `start()`/`end_run()`. |
| B-11 | ✅ | Sin configuración de ventana ni guarda `__main__`. | Ventana vía `core.boot.create_app()`, `main()` y guarda. |
| B-12 | 🟡 | Power-ups siempre disponibles, a veces inalcanzables. | Reaparecen en columna aleatoria; falta cadencia y distancia mínima. |
| B-13 | ✅ | `Juego 3.py` / `basket` / tema espacial mezclado. | Ahora `games/blastoff/game.py` y el personaje es `player`. |
| B-14 | ✅ | *(nuevo)* Cualquier bomba al empezar podía terminar la partida en el primer segundo. | Sistema de **3 vidas** (bomba pequeña −1, grande −2) e invulnerabilidad de 1,2 s con parpadeo. |
| B-15 | ✅ | *(nuevo)* Los objetos nunca caían sobre el jugador, así que quedarse quieto era la estrategia óptima. | `respawn()` vuelve a sortear la columna sin evitar al jugador; la altura de aparición da tiempo a reaccionar. |
| B-16 | ⬜ | Los power-ups se apilan sin límite de cantidad en pantalla. | Limitar a uno de cada tipo activo. |

### 4.2 Escape del bosque (`games/escape_bosque/game.py`)

| ID | Estado | Problema | Solución aplicada / propuesta |
|---|---|---|---|
| E-01 | ✅ | `start_game()` no reiniciaba soda, salto, bolas de fuego ni escenario: tras reiniciar, la velocidad quedaba corrupta. | `start_game()` reinicia **todo** el estado y destruye las bolas de fuego. |
| E-02 | ✅ | El *slowmo* multiplicaba `speed *= 0.5` y se apilaba. | `class SpeedController`: la velocidad se **calcula** desde una base. |
| E-03 | ✅ | `deactivate_soda()` restauraba un `original_speed` obsoleto y cancelaba el *slowmo*. | Igual que E-02: modificadores independientes. |
| E-04 | ✅ | Se cargaban `.obj` de hasta 10 MB teniendo los `.bam`. | Se cargan `.bam`; los `.obj` quedan en `assets/escape_bosque/models_src/`. |
| E-05 | ✅ | 16 `PointLight` por cada recogida. | Efecto de partículas sin luces. |
| E-06 | ✅ | El reinicio recolocaba el suelo sin recalcular altura ni textura. | `rebuild_terrain()` regenera altura, textura, color y el índice de columnas. |
| E-07 | ✅ | El `Text` de la soda se creaba dentro de `update_ui()`. | Está en `create_texts()`. |
| E-08 | ✅ | La música no se paraba al terminar ni volvía al reiniciar. | `stop_music()` en `end_run()`, `play_stage_music(0)` en `start_game()`. |
| E-09 | ✅ | `invoke(game_over, delay=0.5)` con el estado ya cambiado. | Un único `end_run()` sin diferir. |
| E-10 | ✅ | Se recorrían los 525 bloques del suelo cada frame. | `ground_columns`: se miran sólo los ~25 de la columna del jugador. |
| E-11 | ✅ | Power-ups podían aparecer dentro de un enemigo o del agua. | `occupied_cells()` compartido por enemigos, monedas y power-ups. |
| E-12 | ✅ | Enemigos y monedas podían compartir celda. | Misma función `occupied_cells()`. |
| E-13 | ✅ | Sin pausa, sin silencio, sin instrucciones. | `ESC` pausa, `M` silencia (`play_sfx()`), controles en el menú. |
| E-14 | ✅ | El título decía «ESCAPE DE CUBOLANDIA». | Ahora «ESCAPE DEL BOSQUE», igual que la carpeta. |
| E-15 | 🟡 | El récord vive en memoria. | Persistencia local en la fase 4. |
| E-16 | ⬜ | 525 cubos con 12 texturas distintas: muchos *draw calls*. | Atlas de texturas o instancing. |
| E-17 | ⬜ | Cada enemigo lleva dos cubos extra para la barra de vida. | Barra 2D proyectada. |
| E-18 | ✅ | Todos los enemigos giraban y la barra de vida giraba con ellos. | Se quitó el giro; las barras se leen bien. |
| E-19 | 🟡 | `Ursina()` se instanciaba al importar el módulo. | Ahora lo hace `core.boot.create_app()`, pero sigue a nivel de módulo (fase 2). |
| E-20 | ⬜ | Doble criterio de destrucción de bolas de fuego. | Simplificar a un solo criterio. |
| E-21 | ⬜ | *(nuevo)* El modelo del jugador no se distingue de los enemigos: el `.bam` trae sus propios colores y el tinte no se aplica. | Neutralizar el color del modelo o añadir un contorno/indicador. |
| E-22 | ✅ | *(nuevo)* El texto de «reiniciar» se colocó con `origin` en vez de `position` y se superponía a «Game Over». | `position=(0,-.12)`. |
| E-23 | ✅ | *(nuevo)* El HUD se dibujaba en negro sobre fondo oscuro. | Colores claros y fondos semitransparentes. |

### 4.3 Juegos nuevos (`disparos`, `plataformas`, `obstaculos`)

| ID | Estado | Problema | Solución aplicada / propuesta |
|---|---|---|---|
| N-01 | ✅ | `plataformas`: `sin` sin importar → `NameError` al primer movimiento de plataforma. | `from math import sin`. |
| N-02 | ✅ | `plataformas`: `MoverPlatform.update()` se llamaba también desde `update()` → doble velocidad. | Se quitó la llamada manual; Ursina ya actualiza las entidades. |
| N-03 | ✅ | `plataformas`: el texto de puntuación se reescribía cada frame. | Sólo cuando cambia el valor. |
| N-04 | ⬜ | `plataformas`: suelo y fondo son bloques de color plano, sin textura. | Usar `grass.jpg` y un fondo. |
| N-05 | ⬜ | `plataformas`: las plataformas nunca se destruyen → la memoria crece sin límite. | Destruir las que quedan muy por debajo del jugador. |
| N-06 | ⬜ | `plataformas`: no hay fin de partida ni forma de perder. | Definir condición de derrota y récord. |
| N-07 | ✅ | `obstaculos`: faltaba `jugador.png`; sólo existe `jugador.jpg`. | Se usa `jugador.jpg` (recuperado del material original). |
| N-08 | ✅ | `obstaculos`: `invoke(self.cambiar_direccion)` se reprogramaba tras destruir el obstáculo. | Guarda `if not self.enabled: return`. |
| N-09 | ✅ | `obstaculos`: se mutaba la lista de obstáculos mientras se iteraba y se llamaba `mover()` sobre destruidos. | Iterar sobre una copia y salir del bucle tras regenerar. |
| N-10 | ✅ | `obstaculos`: `player.position = pos_inicial` compartía el `Vec3` y movía el punto de origen. | Se asigna una copia. |
| N-11 | ✅ | `obstaculos`: 400 colliders de suelo para nada. | Se quitaron. |
| N-12 | ⬜ | `obstaculos`: la textura del jugador es un sprite cuadrado poco integrado en la escena 3D. | Modelo o billboard con transparencia. |
| N-13 | ✅ | `disparos`: faltaban `shoot.wav` y `hit.ogg`. | Recuperados a `assets/shared/`. |
| N-14 | ⬜ | `disparos`: no hay instrucciones ni fin de partida; el jugador no sabe qué hacer. | HUD de instrucciones, cronómetro y resultado. |
| N-15 | ⬜ | `disparos`: las balas se acumulan si el jugador dispara sin parar. | Límite de balas vivas y caducidad. |
| N-16 | ✅ | Los tres juegos nuevos llamaban `app.run()` al importar. | Guarda `if __name__ == '__main__'`. |

### 4.4 Transversal

| ID | Estado | Problema | Solución |
|---|---|---|---|
| X-01 | ✅ | Rutas de recursos relativas al directorio de trabajo. | `core.boot.prepare_assets()` + `application.asset_folder`. |
| X-02 | 🟡 | Código duplicado de arranque y de hooks de captura. | Movido a `core/boot.py`; los juegos nuevos aún montan la ventana a nivel de módulo. |
| X-03 | 🟡 | Estado global de módulo. | BlastOff ya es una clase; Escape del bosque sigue con globales (fase 2). |
| X-04 | ✅ | Recursos duplicados entre juegos. | `assets/shared/` sin copias; `grass.jpg` y `bg1.png` deduplicados. |
| X-05 | ⬜ | Sin estilo ni análisis estático. | `ruff` + `ruff format` + `pytest` para lógica pura. |
| X-06 | ✅ | *(nuevo)* Nombres de archivo colisionando entre juegos. | Prefijo por juego (`blastoff_bgN.png`, `escape_bgN.png`); regla documentada en el README. |
| X-07 | ⬜ | *(nuevo)* Los `.obj` fuente (26 MB) siguen versionados junto a los `.bam`. | Decidir si se sacan del repositorio o se pasan a Git LFS. |

---

## 5. Fases

### Fase 0 — Repositorio, entorno y estructura ✅

Hecho: repositorio git, `.gitignore`, `.gitattributes`, `requirements*.txt`, documentación,
reestructuración a `core/` + `games/` + `assets/`, catálogo de juegos y lanzador CLI.

Pendiente: `CREDITS.md` con licencias, entorno virtual, `ruff`, y decidir qué hacer con los `.obj`.

### Fase 1 — Depuración 🟡

Corregidos todos los P0 y la mayoría de los P1 de §4. Lo que queda:

1. Pulido visual: jugador de Escape (E-21), suelo de Plataformas (N-04), jugador de Obstáculos (N-12).
2. Instrucciones y fin de partida en Disparos, Plataformas y Obstáculos (N-06, N-14).
3. Rendimiento de Escape: atlas de texturas (E-16) y barras de vida (E-17).
4. Protocolo de *playtest*: 20 reinicios por juego, recoger cada power-up dos veces y comprobar que
   los tiempos no se apilan, alcanzar los cuatro escenarios y bajar de puntuación.

**Criterio de salida:** rúbrica de *playtest* completa y 30 min sin caídas.

### Fase 2 — Contrato de juego y lanzador 🟡

Hecho: `core/registry.py` (catálogo) y `run.py` (lanzamiento en proceso aparte).

Pendiente:

- `core/result.py` con el contrato `GameResult` y publicación por archivo JSON
  (`%LOCALAPPDATA%\Arcade3D\runs\<uuid>.json`), para que cada juego entregue su resultado;
- menú gráfico de la arcade (Ursina `Button`), miniaturas y récords;
- ocultar el lanzador mientras corre el juego.

**Criterio de salida:** desde el menú se lanzan los cinco juegos, se juega, se vuelve y el resultado
queda registrado localmente.

### Fase 3 — Jugabilidad ⬜

Curva de dificultad con datos, *feedback* (sacudida, destellos, sonidos distintos), legibilidad,
balance de power-ups y accesibilidad mínima. Ver §4 de este plan y el protocolo de *playtest*.

### Fase 4 — Supabase ⬜

Local primero (SQLite + cola de sincronización), luego nube. Esquema:

```sql
create table games (
  id          text primary key,          -- 'blastoff', 'escape_bosque', ...
  title       text not null,
  sort_order  integer not null default 0
);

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

create view leaderboard as
select game_id, player_name, max(score) as best_score, count(*) as runs, max(created_at) as last_played
from scores
group by game_id, player_name;

create view leaderboard_weekly as
select game_id, player_name, max(score) as best_score
from scores
where created_at > now() - interval '7 days'
group by game_id, player_name;
```

Seguridad: RLS con lectura pública y **sin** política de `INSERT` para `anon`; las partidas se envían
por una Edge Function `submit-score` con `service_role`, que valida rangos y coherencia
puntuación/duración. La `service_role` **nunca** va en el cliente.

> Limitación honesta: cualquier clave incluida en un `.exe` se puede extraer y un cliente puede
> mentir sobre su puntuación. La mitigación real es la validación de plausibilidad en servidor.

### Fase 5 — Empaquetado `.exe` ⬜

PyInstaller en modo *one-folder*; incluir `panda3d/etc/Config.prc`, las DLL de `panda3d/bin` y la
carpeta `assets/`. Probar en una máquina sin Python. Cuidado: los juegos cargan recursos por nombre,
así que hay que empaquetar `assets/` completa y mantener la misma estructura relativa.

### Fase 6 — Portal web ⬜

Sitio estático con el catálogo, capturas, tabla de récords leída de Supabase y descarga del `.exe`.
Ursina no puede correr en el navegador, así que «jugar en web» implicaría reescribir los juegos
(fase 7).

### Fase 7 — `.apk` ⬜

| Opción | Coste | Riesgo | Resultado |
|---|---|---|---|
| A. Sólo portal + `.exe` | Bajo | Bajo | Web informativa; sin Android |
| B. *UrsinaForMobile* | Medio | Alto (experimental, táctil limitado) | `.apk` de los juegos actuales |
| C. Reescribir en web (Phaser) + Capacitor | Alto | Medio | Web jugable **y** `.apk` |
| D. Híbrido | Alto | Medio | Ambos, con doble mantenimiento |

Recomendación: ejecutar A y decidir B/C después de la fase 4.

### Fase 8 — Release y CI ⬜

`ruff check`, `pytest` de la lógica pura y construcción del `.exe` en un *tag* desde GitHub Actions
(`windows-latest`).

---

## 6. Calidad

- **Estilo:** `ruff` + `ruff format`.
- **Pruebas:** `pytest` sólo para lógica sin ventana: `SpeedController`, cálculo de nivel,
  serialización de resultados, validación de puntuación, cola de sincronización.
- **Rendimiento:** medir FPS y arranque en cada hito y anotarlo en `docs/rendimiento.md`.
- **Definición de terminado:** compila, pasa `ruff`, se ha jugado y la tarea está marcada aquí.

---

## 7. Riesgos

| Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|
| PyInstaller + Panda3D + Python 3.14 falla | Media | Alto | Probar el `.exe` pronto; si falla, empaquetar con 3.11 sin cambiar el código |
| Nombres de recurso repetidos entre juegos | Media | Medio | Regla documentada (X-06); renombrar con prefijo del juego |
| El `.apk` no es viable con este stack | Alta | Medio | Decidir con la tabla de la fase 7 |
| El alcance crece (más juegos) | Alta | Alto | Una fase por vez; cerrar la fase 1 antes de añadir nada |
| Licencias de recursos | Media | Medio | `CREDITS.md` en la fase 0 |
| Falta de tiempo por la escuela | Alta | Alto | Fases 0–2 y 5 ya dan un producto demostrable |

---

## 8. Decisiones

**Resueltas:**

1. **Nombre del proyecto:** PyRepoArcade ✅
2. **Versión de Python:** 3.14 ✅ (funciona con Ursina 8.3 + Panda3D 1.10.16; si el empaquetado
   falla, se usa 3.11 sólo para construir el `.exe`).
3. **Estructura:** `core/` + `games/<id>/` + `assets/<id>/` + `assets/shared/` ✅
4. **Reinicio de los juegos:** subproceso por juego ✅

**Abiertas:**

1. **Tema visual de BlastOff:** el arte mezcla bosque y espacio, y el nombre es espacial. ¿Se
   unifica con el resto?
2. **Prioridad de plataforma:** ¿`.exe` primero y Android sólo si sobra tiempo, o Android es
   requisito de entrega?
3. **Identidad del jugador:** ¿sólo apodo, o cuenta anónima persistente por dispositivo?
4. **Los `.obj` fuente:** ¿se quedan en el repositorio, pasan a Git LFS o se sacan?
5. **Los tres juegos nuevos:** ¿se convierten en juegos «de verdad» (menú, fin de partida, récord)
   o se quedan como prácticas dentro de la arcade?

---

## 9. Calendario sugerido

Suponiendo ~8 h/semana, en paralelo con la escuela:

| Semanas | Fase | Hito |
|---|---|---|
| 1 | 0 | ✅ Repo reproducible y reestructurado |
| 2–3 | 1 | Los cinco juegos sin bugs P0 y con pulido visual |
| 4–5 | 3 | Jugabilidad ajustada con datos de *playtest* |
| 6–7 | 2 | Menú gráfico de la arcade y resultados |
| 8–9 | 4 | Leaderboard en vivo en Supabase |
| 10–11 | 5 | `.exe` distribuible |
| 12–13 | 6 | Portal web publicado |
| 14+ | 7 | Decisión y, si aplica, `.apk` |

---

## 10. Registro de avance

- [x] Diagnóstico inicial del código y del entorno
- [x] README y plan de desarrollo
- [x] Corrección de los bugs P0 de BlastOff y Escape del bosque
- [x] Sistema de vidas y combos en BlastOff
- [x] Sistema de velocidad de Escape del bosque (`SpeedController`)
- [x] Modelos `.bam` y efectos sin luces en Escape del bosque
- [x] Reestructuración a `core/` + `games/` + `assets/`
- [x] Recursos compartidos sin duplicados
- [x] Los tres juegos nuevos arrancan
- [x] Catálogo de juegos y `run.py`
- [x] Herramienta de capturas
- [ ] Fase 0 completada (faltan `CREDITS.md`, `.venv` y `ruff`)
- [ ] Fase 1 completada (pulido visual pendiente)
- [ ] Fase 2 completada (menú gráfico)
- [ ] Fase 3 completada
- [ ] Fase 4 completada
- [ ] Fase 5 completada
- [ ] Fase 6 completada
- [ ] Fase 7 decidida
