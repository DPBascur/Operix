# Motor de análisis de video

[Versión académica de Etapa 4, arquitectura y recorridos vigentes](../README.md).

Componente de Operix Architecture v1.0 que transforma video en resultados de análisis. La regla inicial emite candidatos transitorios. Un replay de tracks y una prueba local integrada desde video pueden publicarlos opcionalmente por HTTP hacia el Backend, que gestiona su persistencia.

> La IA percibe el entorno; las reglas interpretan el contexto.

Estado de implementación, integración, pruebas y límites actuales:
[matriz de validación preliminar de Etapa 3](evidence/ETAPA3-VALIDATION-MATRIX.md).
Separa integración funcional, persistencia web/CLI y evaluación de percepción.
El [índice de evidencia](evidence/README.md) y el
[estado técnico](evidence/ETAPA4-TECHNICAL-AUDIT.md#24-final-v020-release-gate-pass--26-10-2026) resumen el estado vigente:
evaluación PERSON V1 ejecutada y sellada, con limitación importante de
generalización de CURRENT_PERSON, conservado como PRE_EVALUATION_PRIMARY_PERSON.
La primera configuración operacional post-evaluación fue YOLO11N_COCO_PERSON.
Posteriormente se seleccionó **YOLO11M_COCO_PERSON** para análisis diferido,
mediante comparación sobre datos de desarrollo. Esta selección no constituye
validación independiente final ni PERSON v2, que sigue diferido.
El historial y la decisión se conservan en la [auditoría de Etapa 4](evidence/ETAPA4-TECHNICAL-AUDIT.md).
La [demo histórica de Etapa 3](../assets/demo/v0.2.0/README.md) documenta la configuración
demostrativa explícita y el flujo integrado; los experimentos OP-34/60/61 de
secciones posteriores conservan sus modelos y resultados históricos.

Flujo conceptual: video → detección → tracking → variables espacio-temporales → reglas configurables → `EventCandidate`. `scripts/evaluate_rules.py` conserva el replay de tracks; `scripts/process_video_events.py` demuestra la cadena desde video en una sola pasada local controlada.

## Tecnologías y límites

- Python 3.12 x64 y OpenCV para procesamiento de video.
- YOLO11 para detección y ByteTrack para seguimiento, como selecciones iniciales y experimentales.
- El Backend prepara la configuración efectiva de sesión y lanza el worker existente;
  el Motor también admite configuración explícita por CLI y publicación HTTP optativa.
- Sin acceso directo a PostgreSQL.
- Reglas y umbrales configurables según escenario y organización, sin valores operacionales universales fijados en código.

## Entorno local

El entorno del motor se crea en `engine/.venv`. PyTorch y TorchVision deben instalarse antes que el proyecto, usando la distribución oficial correspondiente a la plataforma. Después, la instalación editable de `engine` agrega las dependencias comunes declaradas en `pyproject.toml`.

Desde la raíz del repositorio, en PowerShell:

```powershell
py -3.12 -m venv .\engine\.venv
.\engine\.venv\Scripts\python.exe -m pip install --upgrade pip
```

Si el lanzador `py` no registra Python 3.12, puede crearse el entorno con la ruta de instalación por usuario:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .\engine\.venv
```

### Windows con GPU NVIDIA

La configuración validada para el equipo principal usa PyTorch 2.14.0, TorchVision 0.29.0 y las ruedas oficiales CUDA 13.0 (`cu130`). Estas ruedas incluyen las bibliotecas de ejecución requeridas; no se instala CUDA Toolkit ni `nvcc`.

```powershell
.\engine\.venv\Scripts\python.exe -m pip install torch==2.14.0 torchvision==0.29.0 --index-url https://download.pytorch.org/whl/cu130
```

### CPU

```powershell
.\engine\.venv\Scripts\python.exe -m pip install torch==2.14.0 torchvision==0.29.0 --index-url https://download.pytorch.org/whl/cpu
```

### macOS con Apple Silicon

La instalación compatible con MPS se validará posteriormente en un equipo Apple Silicon. No se considera validada como parte de OP-59.

### Dependencias comunes y verificación

```powershell
.\engine\.venv\Scripts\python.exe -m pip install --editable .\engine
.\engine\.venv\Scripts\python.exe -m pip check
.\engine\.venv\Scripts\python.exe .\engine\scripts\check_environment.py
```

El comando anterior verifica el entorno también en CPU. En el equipo Windows/NVIDIA
validado, exigir CUDA explícitamente:

```powershell
.\engine\.venv\Scripts\python.exe .\engine\scripts\check_environment.py --require-cuda
```

El mecanismo de selección de dispositivo sigue el orden `CUDA → MPS → CPU`. En el entorno Windows/NVIDIA validado se comprobaron operaciones reales de tensores tanto CUDA como CPU. La instalación CPU no implica que los scripts de demostración configurados con `--device cuda` puedan ejecutarse sin cambiar ese argumento.

El verificador dirige la configuración que Ultralytics crea al importarse hacia `.venv`, evitando generar archivos locales sin seguimiento en la raíz del repositorio. No descarga pesos ni procesa videos.

### Entorno congelado validado

`pyproject.toml` mantiene las dependencias comunes del proyecto. PyTorch y TorchVision se instalan primero con la distribución correspondiente a cada plataforma.

`requirements.windows-cu130.lock.txt` registra exclusivamente las versiones exactas del entorno probado en Windows x64 con NVIDIA y CUDA 13.0.

En particular, ese lock fija `ultralytics==8.4.146`, versión utilizada en las
evidencias experimentales del entorno Windows/CUDA. La instalación genérica
mediante `pyproject.toml` no fija esa versión: una prueba limpia en CPU resolvió
`ultralytics==8.4.166` y completó la suite con 126 pruebas aprobadas y 2
omitidas. No se reinterpretan por ello los resultados históricos.

El entorno fijado puede reconstruirse como referencia de OP-59 con:

```powershell
.\engine\.venv\Scripts\python.exe -m pip install --requirement .\engine\requirements.windows-cu130.lock.txt
.\engine\.venv\Scripts\python.exe -m pip install --no-deps --editable .\engine
```

Un entorno futuro, como macOS con MPS, podrá incorporar su propio archivo lock después de ser validado. El lock de Windows no reemplaza `pyproject.toml` ni define compatibilidad universal del motor.

## Procesar una exportación PERSON de CVAT

El protocolo para adquirir un **holdout PERSON independiente y reservado** está
en [PERSON-INDEPENDENT-HOLDOUT-PROTOCOL.md](evidence/PERSON-INDEPENDENT-HOLDOUT-PROTOCOL.md).
El dataset final y el protocolo V1 están congelados; su evaluación posterior quedó
sellada. Ese documento conserva el procedimiento histórico de adquisición y enlaza
los resultados actuales. No se debe ejecutar nuevamente el material reservado para
desarrollo o tuning. Videos, anotaciones y artefactos crudos quedan fuera de Git.

Codex procesa cada export; quien anota solo necesita revisar todos los frames en CVAT,
exportar COCO 1.0 y confirmar que terminó. Desde `engine/`, con el entorno
editable instalado, el comando de procesamiento es:

```powershell
.\.venv\Scripts\python.exe scripts/process_person_cvat_export.py --campaign "C:\ruta\a\la-campaña"
```

No se debe usar el `python` global sin instalar `operix-engine`: no encuentra
`operix_engine`. Para una tarea nueva, **solo después de confirmación humana**,
Codex puede registrar `review.csv` y `completion.json` con el mismo procesador,
añadiendo `--complete-human-task TASK_ID --reviewer NOMBRE
--confirm-full-frame-human-review`. Los estados se derivan de las cajas del
export; las imágenes irresolubles deben señalarse con `--ambiguous-image NOMBRE`
y nunca se transforman en verificadas por omisión. El comando no sobrescribe
recibos existentes. El procesador acepta JSON/CSV UTF-8 con o sin BOM. Revisa
`04-qa/qa-summary.json`, `07-readiness/readiness.json` y
`annotation-progress.md` después de ejecutarlo.

## Licencia

El código fuente propio del Operix académico se distribuye bajo
**AGPL-3.0-or-later**; véase el [LICENSE](../LICENSE) del repositorio.
La biblioteca Ultralytics utilizada para YOLO11 y su implementación de ByteTrack
declara **AGPL-3.0** y conserva su propia titularidad y política de licencia;
véanse los [avisos de terceros](../THIRD_PARTY_NOTICES.md). Operix no reclama
titularidad sobre Ultralytics ni ByteTrack.

## Procesamiento de video grabado

OP-33 incorpora una fuente de video grabada que valida el archivo, obtiene sus propiedades y entrega sus frames secuencialmente. Toda la lógica de lectura y control de recursos reside en `operix_engine.video_processor`; el script es solo una interfaz CLI.

Desde la raíz del repositorio:

```powershell
.\engine\.venv\Scripts\python.exe .\engine\scripts\process_video.py <ruta-al-video>
```

La salida incluye resolución, FPS y frames declarados por OpenCV, duración estimada, frames efectivamente procesados y tiempo total. Una diferencia entre el total declarado y el leído genera una advertencia cuando corresponde, ya que el contenedor y el backend pueden informar valores aproximados.

Pruebas automatizadas:

```powershell
.\engine\.venv\Scripts\python.exe -m unittest discover -s .\engine\tests -v
```

Las pruebas generan un AVI/MJPEG sintético en un directorio temporal. En las
ejecuciones originales los videos de entrada se conservaron fuera de Git;
posteriormente se incorporaron **solo** dos entradas sintéticas verificadas y
una salida anotada en [`assets/demo/`](../assets/demo/README.md). Los demás videos
y las salidas nuevas de ejecución deben permanecer fuera del repositorio.

Las pruebas de integración real con YOLO11/ByteTrack son optativas: utilizan
`OPERIX_YOLO11_WEIGHTS`, `OPERIX_OP18_VIDEO` y `OPERIX_OP35_VIDEO` cuando se
proporcionan rutas locales válidas; sin ellas, `unittest` las omite. La suite
restante no necesita descargar pesos.

## Detección de objetos

OP-34 incorpora un contrato propio que transforma cada frame BGR `uint8` en una tupla
inmutable de detecciones. `operix_engine.detection` define los tipos y el contrato;
`operix_engine.yolo_detector` adapta YOLO11 sin exponer objetos internos de Ultralytics.

El detector recibe una ruta local de pesos y nunca descarga pesos implícitamente. El
script `engine/scripts/detect_video.py` coordina la fuente de OP-33, el detector y los
artefactos diagnósticos de validación. El índice del frame permanece fuera de
`Detection`. El adaptador no abre videos, no realiza tracking, no aplica reglas y no
dibuja visualizaciones.

La línea base experimental es YOLO11n con pesos COCO: archivo exacto
`yolo11n.pt`, SHA-256 del experimento
`0EBBC80D4A7680D14987A577CD21342B65ECFD94632BD9A8DA63AE6417644EE1`.
Los pesos no están en Git. Ultralytics documenta que su API puede obtener
automáticamente los pesos oficiales en el primer uso de `YOLO("yolo11n.pt")`;
esa obtención debe hacerse **por separado**, verificar el hash y pasar después
la ruta local al detector de Operix. El detector y los scripts de este proyecto
no descargan pesos implícitamente. Véase [OP-34](evidence/OP-34-yolo11-detection.md)
y la [documentación oficial de YOLO11](https://github.com/ultralytics/yolo11).
COCO contiene la clase `person`,
pero no contiene una clase `forklift`; `truck` no se reinterpreta como montacargas.

## Seguimiento multiobjeto

OP-35 incorpora ByteTrack detrás de tipos propios de Operix. El tracker recibe una
tupla de `Detection` por cada frame y devuelve una tupla inmutable de `Track` con ID
temporal, clase observada, confianza y caja. No recibe imágenes ni expone objetos
internos de Ultralytics.

El orquestador debe llamar al tracker exactamente una vez por frame, incluso si no
hay detecciones, y reiniciarlo al comenzar cada video. Las trayectorias se reconstruyen
externamente agrupando los centros de las cajas por `track_id`; no forman parte del
estado público de `Track`. Los IDs solo son válidos dentro de una sesión y no
identifican personas.

## Visualización técnica

OP-60 incorpora un renderer OpenCV reutilizable para anotar copias de frames con
cajas, clase, confianza, IDs temporales y trayectorias. El renderer recibe únicamente
`Detection`, `Track` y trayectorias propias de Operix; no abre videos, ejecuta modelos,
actualiza el tracker ni escribe archivos.

`TrajectoryAccumulator` mantiene fuera de `Track` un historial acotado por ID. Los
puntos incluyen el índice del frame, por lo que las pérdidas se muestran como cortes
de trayectoria y no como desplazamientos observados. Los scripts continúan siendo
responsables de la orquestación y de escribir nuevos videos diagnósticos fuera del
repositorio; las tres copias revisadas de `assets/demo/` son la excepción.

## Medición de rendimiento

OP-43 incorpora instrumentación reproducible con `time.perf_counter_ns()` para medir
lectura OpenCV, inferencia YOLO11, ByteTrack, visualización, escritura y tiempo total.
La inferencia CUDA se sincroniza antes y después de cada medición. El warm-up queda
fuera de las estadísticas y la finalización de `VideoWriter` se registra separada de
la latencia por frame.

El escenario A representa el **pipeline base de procesamiento**, no todos los
componentes futuros del Motor. El FPS principal se calcula como frames medidos sobre
tiempo acumulado; no como promedio de FPS instantáneos. Los resultados describen el
equipo, muestra y configuración documentados y no constituyen un umbral universal de
tiempo real.

## PoC técnico integrado

OP-61 reutiliza `scripts/track_video.py` para ejecutar los 277 frames de `ceiling_04`
con YOLO11n-COCO, filtro `person`, ByteTrack, trayectorias y video anotado. La ejecución
local del 21/09/2026 produjo 1.088 detecciones, 644 observaciones y 8 IDs temporales.
La suite completa aprobó 55/55 pruebas con ambas integraciones reales habilitadas.

El [informe OP-61](evidence/OP-61-poc.md) incluye el comando reproducible con todos
los argumentos obligatorios, verificaciones previas, ficha del entorno y revisión
visual. El [resumen JSON](evidence/OP-61-poc-summary.json) conserva trazabilidad sin
rutas privadas. En la ejecución histórica, pesos, video de entrada y salidas,
JSONL por frame, capturas y logs estaban fuera de Git. Más tarde se incorporaron
las dos entradas verificadas y una copia del video anotado en
[`assets/demo/`](../assets/demo/README.md); **solo esos tres MP4** son excepciones.
Pesos, JSONL y nuevas salidas siguen fuera del repositorio; cada ejecución debe
usar destinos nuevos para no sobrescribir evidencia.

Las métricas A/B/C se reutilizan de OP-43. Su escenario C no incluye escritura JSONL,
por lo que sus FPS no se atribuyen directamente a la ejecución integrada de OP-61.
COCO no contiene `forklift`; persisten pérdidas, duplicaciones y fragmentación del
tracking. El PoC no acredita cobertura completa del dominio ni tiempo real sostenido.

## Configuración operacional (OP-30)

El ejemplo `config/examples/op30-zone-rule.json` declara una vista, zonas con
coordenadas normalizadas y parámetros de regla. Puede cargarse con
`operix_engine.operational_config.load_operational_config(path)`; el módulo valida
la estructura y devuelve `Zone`, `RuleConfig` y `OperationalConfig` sin depender
del detector, tracker ni renderer. `schema_version` es `1` y el único sistema de
coordenadas admitido es `normalized`. Cambiar parámetros en el JSON no modifica
el código de percepción. La prueba geométrica de zonas y la evaluación de reglas
se implementaron en OP-36 y OP-38, respectivamente; OP-37 proporciona las
variables descriptivas de pertenencia y permanencia.

## Regla configurable inicial (OP-38)

`RuleEngine` consume `FrameSpatialState` de OP-37 y el `RuleConfig` de OP-30.
La primera regla `zone_dwell` exige clase y zona configuradas, pertenencia y
`dwell_time_s >= min_duration_s`. Emite un `EventCandidate` en memoria solo al
pasar de falso a verdadero. Gaps, ausencias y salidas rearman la condición;
una configuración nueva inicia una instancia/sesión nueva. El umbral de 2 s del
ejemplo es experimental, no universal. Véase la [evidencia OP-38](evidence/OP-38-rules.md).

## Publicación opcional de candidatos

`RuleEngine.evaluate(...)` devuelve `EventCandidate`; inmediatamente después, el
orquestador `scripts/evaluate_rules.py` puede delegar cada candidato a
`HttpEventSink`. Sin `--publish-api`, el replay conserva su comportamiento local
y no requiere Backend. `NoopEventSink` está disponible para otros orquestadores.
El Motor solo conoce el contrato HTTP; no importa Django ni accede a PostgreSQL.
El Backend entrega al worker web y al replay el token de publicación mediante
su entorno. Para publicar desde una CLI independiente, configure
`OPERIX_EVENT_PUBLISH_TOKEN` con el mismo valor privado que usa Django.

Para publicar se exige `--analysis-run-id` (UUID de esta ejecución) y
`--recording-start-at` (inicio civil conocido del medio, ISO 8601 con zona
horaria). El candidato solo contiene tiempo relativo al video: el adaptador
calcula `occurred_at = recording_start_at + timestamp_s` y no inventa una fecha
de captura. La vista procede de la configuración operacional. El Backend debe
estar activo con `EVENT_POST_ENABLED=1` **solo en desarrollo controlado**.

Ejemplo reproducible con el fixture sintético de tracks, desde la raíz del
repositorio en macOS/Linux:

```bash
export OPERIX_API_BASE_URL=http://127.0.0.1:8000/api/v1
export OPERIX_API_TIMEOUT_S=5
engine/.venv/bin/python engine/scripts/evaluate_rules.py \
  engine/tests/fixtures/op39-zone-dwell-tracks.ndjson \
  --expected-jsonl-sha256 10e0bbead4df4297db5847567a0d5288750167cd2fa279e816b5c26d8102688d \
  --config engine/config/examples/op30-zone-rule.json \
  --view-id ceiling_04 --width 100 --height 100 --fps 2 --end-frame 5 \
  --publish-api --analysis-run-id "$(uuidgen)" \
  --recording-start-at 2026-10-13T12:00:00Z
```

El fixture representa **tracks sintéticos ya observados**: ejercita variables,
regla, candidato y salida HTTP, pero no ejecuta YOLO11 ni ByteTrack ni prueba
percepción sobre video. La salida informa estado HTTP e ID persistido. Una falla
de red, timeout o respuesta inválida se informa sin interrumpir la evaluación
de los frames restantes; el proceso sale con código no cero si hubo fallos de
publicación. No hay reintentos automáticos. El sink evita repetir una
publicación completada dentro de su sesión y permite reintentar fallos; el
Backend evita duplicados si se reutiliza el mismo `analysis_run_id` para el
mismo candidato. El ejemplo usa `uuidgen` para una ejecución nueva: en un
retry debe reutilizarse ese UUID, no generar otro.

`engine/.env.example` documenta las variables sin secretos. No se carga
automáticamente; la publicación requiere el flag y las variables explícitas.

El orquestador de **video** `process_video_events.py`, a diferencia del replay
anterior, reintenta hasta tres veces errores transitorios de red, timeout o HTTP
429/500/502/503/504, con esperas de 0.1 y 0.2 s. Mantiene exactamente candidato,
UUID y PNG del frame original; informa `publish_attempts`. No reintenta errores
de validación ni 409. Tras agotar intentos informa fallo, sin una cola duradera.
Los conteos de creados/duplicados describen confirmaciones recibidas; si se creó
una fila pero falló la imagen, su ID se conserva y no se afirma una publicación
completa hasta recuperar la evidencia. No se deduce el conteo real de DB de una
respuesta perdida. La idempotencia sigue siendo responsabilidad de PostgreSQL.

Con `--capture-evidence`, el replay genera un PNG **del estado sintético exacto
del frame que emitió el candidato** (zona y caja del track, rotulado
`SINTETICO`) y lo adjunta después del POST del evento mediante multipart. No
son píxeles de cámara ni una inferencia YOLO/ByteTrack. Si se omite el flag,
el evento queda sin evidencia. No se versiona ni guarda el PNG en el Motor;
el Backend lo conserva en su `OPERIX_MEDIA_ROOT`. Un fallo de captura o envío
se reporta y deja la ejecución con código no cero; si el POST del evento ya
tuvo éxito, su ID se informa para diagnóstico.

Para repetir el ejemplo con captura, añada `--capture-evidence` al comando
anterior. Los videos sintéticos de `assets/demo/` no están sincronizados con
este JSONL de tracks; por eso no se usa un frame arbitrario de esos clips.

## Prueba local integrada desde video

`scripts/process_video_events.py` inicia en el MP4 original y reutiliza los
adaptadores YOLO11/ByteTrack, el analizador espacio-temporal, `RuleEngine` y
`HttpEventSink`. Cuando surge un candidato `zone_dwell`, captura y anota el
frame **real** que lo produjo y lo adjunta al evento persistido. Exige hashes
esperados del video y de los pesos y una ancla temporal explícita con zona
horaria. Deriva por defecto un UUID estable de los hashes de fuente/modelo,
configuración y parámetros de procesamiento; `--analysis-run-id` permite
declarar una ejecución deliberadamente distinta. Repetir el mismo análisis
devuelve eventos existentes (HTTP 200) y omite evidencia ya disponible;
un retry puede completar una imagen faltante. Acepta solo una API HTTP en
localhost; no abre servicios por sí mismo. Los pesos siguen fuera de Git.

Las configuraciones de demostración para A, B y C son, respectivamente,
[`desktop-zone-dwell.json`](config/examples/desktop-zone-dwell.json),
[`warehouse-nearmiss-zone-dwell.json`](config/examples/warehouse-nearmiss-zone-dwell.json)
y [`warehouse-box-pickup-zone-dwell.json`](config/examples/warehouse-box-pickup-zone-dwell.json).
Sus polígonos manuales siguen la perspectiva visible del piso; la pertenencia
geométrica y el render usan la misma `Zone.polygon`. Las zonas y el umbral de 2 s
son experimentales, no reglas de seguridad universales. Las evidencias históricas
de Etapa 3 utilizaron polígonos anteriores; véase la
[síntesis experimental](evidence/etapa3-experimentos.md). El Backend debe estar
activo en loopback con `EVENT_POST_ENABLED=1`.
Para mostrar los eventos reales en el frontend local, seleccionar
`NEXT_PUBLIC_DATA_SOURCE=api` y apuntar `NEXT_PUBLIC_API_BASE_URL` a la API
local; configurar el origen local del frontend en `CORS_ALLOWED_ORIGINS`.
Los comandos, mediciones, IDs y limitaciones de la corrida están en la
[evidencia técnica](evidence/video-to-event-local.md).

## Percepción experimental de person y forklift

La integración experimental de dos canales puede revisarse localmente con
`scripts/run_dual_perception.py`. Acepta `--person-weights` y
`--forklift-weights` como rutas explícitas fuera de Git, junto con sus SHA-256
esperados. El canal operacional `person` usa únicamente la clase `person` de YOLO11n COCO (`imgsz=640`, confidence `0.10`, NMS IoU `0.70`); descarta las
otras clases COCO. COCO no contiene una clase forklift. El canal especializado usa únicamente `forklift` (`imgsz=640`,
confidence `0.45`, NMS IoU `0.55`). Cada canal mantiene su propio ByteTrack;
la identidad lógica es `(clase, track_id)`. Los pesos se cargan una vez por
video. `--disable-person` o `--disable-forklift` permite medir un canal aislado.

El comando exige `VIDEO`, `--config`, `--output-dir` (fuera del repositorio),
`--expected-video-sha256` y los pesos/hashes de cada canal activo. Produce
`observations.jsonl`, `annotated.mp4` y `summary.json`; `--capture-frames N...`
guarda PNG locales solo cuando ambas clases tienen tracks. El resumen contiene
FPS efectivo, tiempos de inferencia/tracking, conteos, huecos, candidatos de las
reglas ya habilitadas y memoria CUDA. Ese comando no publica eventos ni activa
reglas nuevas. `stream_dual_perception.py`, usado por las sesiones web, admite
un contexto preparado por Backend para publicar candidatos de objeto único o
pares mediante outbox y HTTP; véase [Backend](../backend/README.md#publicación-operacional-desde-sesiones-web).

La ruta web realiza una prelectura sin modelos para verificar integridad y CFR
antes de inferir. Usa el tiempo relativo del decodificador si es fiable; registra
el fallback nominal cuando no está disponible y rechaza VFR observable. No admite
conversión VFR automática. Los scripts diagnósticos anteriores conservan su
contrato nominal CFR; no reciben por extensión esta validación web. El analizador
acepta `timestamp_s` explícito sin cambiar parámetros ni tolerancias de reglas.
Véase el [contrato de sesiones/video](../backend/README.md#integridad-de-sesiones-y-tiempo-de-video).
El resultado web conserva H.264 y sus verificaciones de frames, FPS y resolución.
En Windows se abre directamente MSMF, evitando el intento FFmpeg/OpenH264 fallido
asociado a un acceso inválido al cerrar OpenCV 5. Si ese codificador no está
disponible, el análisis falla explícitamente; no reintenta el sondeo afectado.
En otras plataformas se mantiene la selección automática. No se silencian logs.
Los códigos de salida fallidos se registran en Backend con sesión y run, sin
rutas ni credenciales; un receipt completo no sustituye una salida correcta.

Esta integración es experimental en A/B/C; no acredita
validación industrial, rendimiento sostenido ni cobertura general.

Cuando una regla `person_forklift_proximity` está habilitada, ambos orquestadores
dibujan los episodios activos usando sus evaluaciones reales: puntos más cercanos
de los segmentos inferiores de PERSON y equipo, distancia `norm`,
IDs, duración/mínimo y estado. No son metros ni una
confirmación de incidente. El MP4 y el PNG del worker comparten la imagen anotada.
Se muestran hasta cuatro relaciones habituales, con prioridad a las satisfechas;
las emisiones del frame no se ocultan por ese límite. No se activan reglas en los
perfiles demo por incorporar el overlay. Véanse [semántica, revisión histórica y límites](evidence/ETAPA4-TECHNICAL-AUDIT.md#13-proximidad-y-visualización-operacional--25-10-2026).

La geometría vigente es `person_equipment_nearest_ground_edges_v1`:
se conserva junto a los puntos en `observations.proximity_geometry` de eventos
nuevos. Los históricos sin versión no se reinterpretan. **Los umbrales anteriores
no son automáticamente equivalentes con esta geometría**: sus valores no se han
recalibrado. La [corrección final y comparación A/B/C/D](evidence/ETAPA4-TECHNICAL-AUDIT.md#15-corrección-final-de-segmentos-inferiores--25-10-2026)
documenta alcance y limitaciones.

## Preparación exploratoria de anotaciones NVIDIA

`scripts/prepare_nvidia_dataset.py` audita anotaciones de la revisión NVIDIA
`d5b88d3abcf659f304a107f4336b71b4e2159133` sin descargar shards completos
ni entrenar. `fetch-annotation` lee por HTTP Range un `object_detection.jsonl`
identificado por shard, run y cámara; la salida debe ubicarse **fuera de Git**.
`fetch-rgb` obtiene solo un clip para revisión visual si no existe localmente.
El comando `audit --catalog CATALOGO.csv --output-dir SALIDA` genera allí
`audit.json`, `combinations.csv` e `instances.csv`. El catálogo UTF-8 tiene
columnas `run_id,seed,scenario,camera,annotation_path,video_path,width,height`;
`video_path` es opcional y los paths pueden ser relativos al catálogo. Se
recomiendan `annotation_sha256` (verificado al leer) y `source_shard` para
conservar procedencia de cada JSONL.
Para reservar test antes de inspeccionar nuevos JSONL, exportar localmente
`run_id,scenario,seed,source_kind` de `metadata/runs.parquet` a CSV y ejecutar
`reserve-splits --runs-index RUNS.csv --output SPLITS.json --seen-run ID...`.
Pasar después `--registry SPLITS.json` a `audit` y `build-manifest`: ambos
rechazan cualquier run reservado como test. El registro es local, no versionado.
`build-manifest --catalog CATALOGO.csv --output MANIFEST.json` genera solo un
**candidato** local con muestreo temporal y separación por seed/run; declarar
con `--seen-run ID` cada run exploratorio ya inspeccionado. A/B/C quedan
excluidos automáticamente como regresiones conocidas. `contact-sheet` dibuja
cajas sobre clips locales alineados y `verify-yolo` convierte **una** entrada
de ejemplo a `0 person` / `1 forklift`. Todas las salidas se rechazan dentro
del repositorio. El mapeo y las cajas tight 2D requieren revisión visual y
conteos más amplios antes de cerrar el piloto o un test realmente ciego.

## Componentes de arquitectura

Estos siete componentes conceptuales pertenecen al mismo motor; no son servicios independientes. El worker lanzado por el Backend ya orquesta el pipeline local integrado; el Motor publica por HTTP y la gestión persistente corresponde al Backend. Esto no implica despliegue industrial ni validación operacional final:

1. Procesador de video.
2. Detector de objetos.
3. Seguimiento multiobjeto.
4. Analizador espacio-temporal.
5. Gestor de configuración.
6. Motor de reglas.
7. Gestor de eventos.

## Estado

OP-59 estableció el entorno reproducible, OP-33 incorporó el procesamiento secuencial
de video grabado, OP-34 integró YOLO11 y OP-35 integró ByteTrack. OP-60 incorpora la
visualización técnica reutilizable. OP-43 instrumenta FPS y latencia del pipeline
vigente sin optimizarlo.

OP-61 consolidó la ejecución integrada y sus evidencias y quedó cerrada; ese PoC
no incorporó reglas, zonas, proximidad ni eventos. Posteriormente
OP-30, OP-36 y OP-37 añadieron configuración, pertenencia y variables descriptivas;
OP-38 incorpora evaluación inicial de reglas y candidatos en memoria.
La integración posterior conecta sesiones web/CLI, journal durable de candidatos,
HTTP, PostgreSQL y evidencia PNG. Admite `zone_dwell` y
`person_forklift_proximity`, reenvío idempotente y consultas por período/tipo.
El Backend gestiona persistencia, histórico e indicadores; el Motor no accede a DB.
El estado técnico no actualiza automáticamente tareas ni aceptación académica.

Docker es una alternativa local validada con GPU; el modo nativo y su lock se
conservan. Véanse la [guía Docker](../deployment/docker/README.md) y la
[validación](evidence/DOCKER-LOCAL-VALIDATION.md). Los resultados del holdout PERSON
no promovieron COCO automáticamente: su adopción posterior fue una decisión
explícita documentada en la [síntesis experimental](evidence/etapa3-experimentos.md#decisión-operacional-person-post-evaluación--25-10-2026).
PERSON v2 sigue diferido. El CLI diagnóstico conserva argumentos explícitos
de pesos/hash para trazabilidad de otras corridas; eso no cambia el gate
operacional de la Web ni reetiqueta checkpoints históricos.

Consulte el [índice de arquitectura](../docs/architecture/README.md) para los artefactos vigentes.


## Configuración espacial desde la web

En Análisis, después de preparar una fuente, **Zonas, calibración y reglas** permite
crear y editar polígonos, asignar finalidad, habilitarlos y configurar permanencia,
ingreso observado, coexistencia y proximidad. Guarda revisiones en PostgreSQL por
usuario y SHA-256 del video; al volver a cargar ese archivo se puede recuperar la
configuración guardada. Un video diferente no hereda esas zonas. Las sesiones de
análisis siguen siendo temporales; las revisiones espaciales son persistentes.

El ingreso exige una zona restringida y una transición fuera → dentro en frames
consecutivos. No equivale a aparecer inicialmente dentro. La coexistencia exige
los dos roles dentro de la misma zona durante el tiempo configurado; no infiere
peligro ni suprime personas por una supuesta asociación con un operador.
La combinación disponible es espacial + temporal, sin lenguaje arbitrario de reglas
y admite proximidad opcional condicionada al movimiento observable descrito abajo.

**Alcance por categoría operacional de equipo**

El canal FORKLIFT conserva su clase, IDs y geometría. Su subtipo es siempre
`UNKNOWN`. Un perfil JSON autorizado en el servidor puede declarar una sola
categoría operacional para todos los tracks del canal en una fuente homogénea.
Agregue al perfil `equipment_profile` con `category`, `source_sha256` (SHA-256
del archivo) y `authority_reference` (identificador de la revisión autorizada).
Omita el perfil para fuentes mixtas o sin revisión. Una huella distinta deja la
categoría en `UNKNOWN`. El sistema aplica la declaración cuando coincide la
huella. La revisión debe cubrir el video completo y todos los equipos que se
ven simultáneamente. La cantidad de pistas y la huella por sí solas no prueban
homogeneidad.

Las categorías disponibles son `MANUAL_PALLET_JACK`, `MANUAL_STACKER`,
`ELECTRIC_STACKER`, `ELECTRIC_PALLET_JACK`, `COUNTERBALANCE_FORKLIFT`,
`REACH_TRUCK` y `POWERED_PALLET_TRUCK`. La coincidencia usa el valor exacto.
Use el mismo valor en la declaración y en el parámetro `equipment_category` de
la regla. Declare también `unknown_equipment_policy` como `exclude` para exigir
la categoría conocida, o `include` para evaluar también tracks de categoría
desconocida. La inclusión conserva `UNKNOWN` y no atribuye motorización.
Las reglas sin ambos campos conservan su alcance histórico. El alcance se admite
en proximidad, coexistencia, permanencia e ingreso observado de equipos.

En el análisis de video grabado, `equipment_context.rule_scope` cuenta cada
observación de alcance por regla y versión antes de comprobar las condiciones
espaciales y temporales. La última exclusión conserva razón, frame, época, pista
y taxonomía. Un evento emitido conserva la taxonomía aplicable en el dossier.

Para metros aproximados, capture el primer fotograma de una cámara fija, seleccione entre
4 y 16 referencias distribuidas y escriba coordenadas del suelo **medidas externamente**.
Confirme el encuadre y la revisión de zonas; guarde antes de analizar. El servidor
calcula la homografía con OpenCV y rechaza referencias degeneradas, horizonte
interior, mal condicionamiento y error de ajuste mayor a 0,05 m. Ese residual
**no mide exactitud física**: con cuatro correspondencias el ajuste puede ser exacto
aun cuando las referencias estén mal medidas.

`ground_plane_contact_edges_v1` proyecta los segmentos inferiores de las cajas
como aproximación del contacto con un suelo plano. Solo mide dentro de la envolvente
de referencias, sin extrapolación. No reconstruye 3D ni garantiza distancia de
seguridad. El método normalizado `person_equipment_nearest_ground_edges_v1` y sus
umbrales históricos se conservan; ninguna conversión implícita a metros ocurre.

La comprobación automática experimental se habilita en el editor después de
capturar el primer fotograma. `first_frame_orb_affine_v1` compara el fondo del
primer fotograma con muestras cada 0,25 s, enmascarando personas y montacargas
detectados. Exige al menos 24 correspondencias coherentes y distribuidas. La
geometría se suspende cuando no hay soporte suficiente o el desplazamiento
supera 0,8 % de la diagonal. Dos muestras compatibles permiten reanudar desde
un episodio nuevo. Tres muestras consecutivas con desplazamiento de al menos
1,5 % bloquean la geometría por el resto del análisis. El estado queda en el
resultado de la sesión. Las revisiones guardadas conservan su historial.

Para declarar un cambio de encuadre, marque la calibración inválida en el editor
y guarde. El servidor impide iniciar hasta revisar y recalibrar. Las revisiones
anteriores sin referencia automática conservan este control manual. El guardia
puede perder movimientos entre muestras o quedar sin referencias ante una
oclusión o un fondo sin textura. En el clip B sin preparar, el fondo visible
tras enmascarar los objetos no ofreció correspondencias suficientes. La
invalidación manual es el modo inicial. La comprobación automática se aplica
al análisis de archivos calibrados.
Las fuentes RTSP quedan fuera de este mecanismo.

Las reglas métricas requieren calibración válida. Evento, PNG y clip conservan
el método, unidades, versión/huella de calibración y configuración efectiva del run.
Modificar una revisión no cambia eventos anteriores. Se mantienen los permisos de
análisis existentes y la publicación interna autenticada. Para desplegar, aplicar
`python manage.py migrate` en Backend, con el entorno del Motor disponible para
validar configuraciones. No se añaden dependencias.

### Relaciones múltiples y movimiento observable

El analizador evalúa cada pareja PERSON–FORKLIFT; las épocas separan continuidad,
tracks y episodios, incluso si coinciden los IDs numéricos. El editor **Movimiento y
relaciones visibles** permite limitar las parejas dibujadas (activas, próximas al
umbral o todas en zona). Ese límite no filtra cálculos ni eventos. Las emisiones
siempre se muestran en la política activa. Las líneas usan los endpoints canónicos;
la distancia queda junto a la línea y los IDs/reglas en anotación secundaria.

La estimación opcional `bottom_center_window_motion_v1` ajusta velocidad a las
posiciones del centro inferior de la caja en una ventana temporal completa. Requiere
configurar ventana, observaciones mínimas, separación máxima, máximo estacionario,
mínimo en movimiento y residual máximo de posición; no se activan valores nuevos
en los perfiles existentes. Sin calibración, la unidad es imagen normalizada/s;
con plano válido y contacto dentro del área referenciada, m/s **aproximados**.
No equivale a velocidad física validada del vehículo.

`MOVING`, `STATIONARY` y `UNKNOWN` distinguen movimiento observado, estacionariedad
y datos insuficientes, ruido o velocidad entre umbrales. La ventana se reinicia ante
pérdidas, discontinuidades, nuevas épocas o revisión de calibración. Una cámara
no confirmada fija o invalidada produce `UNKNOWN`; no hay detección automática del
movimiento de cámara. La oclusión y la variación de caja pueden alterar el contacto.
Los parámetros son experimentales y requieren validación contextual.

La proximidad conserva por defecto `motion_condition: "any"`; `"moving"` exige
movimiento confirmado durante toda la condición temporal. No suprime por defecto
los eventos de equipos estacionarios. Los eventos conservan observación, método,
época y configuración; los históricos sin esos campos siguen consultándose.
El responsable de seguridad puede configurar y ejecutar sus propios análisis;
la administración de cuentas sigue reservada al administrador. El piloto RTSP
rechaza calibraciones vinculadas a archivos: su asociación métrica a una cámara
real continúa pendiente de validación.
## Evaluación operacional independiente

`scripts/evaluate_operational_holdout.py` mantiene los videos, exportaciones y
resultados fuera del repositorio. `prepare <raíz> <sources.json>` verifica los
SHA-256 de origen y crea un ZIP de imágenes sin predicciones por toma, las
etiquetas CVAT, el manifiesto y los snapshots de reglas. Las tomas de una misma
grabación conservan la misma familia. El muestreo uniforme y las ventanas
contiguas se fijan antes de inferir. Los timestamps de este protocolo son
relativos al origen CFR y no corresponden a fechas de captura.

Importar cada ZIP en una tarea de imágenes CVAT con `cvat-labels.json`. Marcar
la caja visible de cada PERSON y FORKLIFT, incluyendo personas que conducen.
Mantener IDs anónimos de actor durante cada ventana contigua, incluso tras una
oclusión si la identidad puede comprobarse. Marcar `SMALL` si la caja visible
tiene menos de 32 px de alto y `PARTIAL` si el objeto está ocluido o recortado.
Distinguir peatón, operador visible y `UNKNOWN`. En equipos, juzgar el
desplazamiento del vehículo respecto del fondo fijo, no el alzado de las horquillas.
Revisar también fotogramas sin objetos. Registrar escenarios y distractores
observados en `checked_frames` y exportar **CVAT for images 1.1**.

En una copia de `review-template.json`, completar la revisión ciega y declarar
cada ventana revisada como `[fuente, ventana]`, incluso si no tiene condiciones
satisfechas. Cada episodio lleva `source`, `rule`, `version`, `zone`, `actors`
(por ejemplo `person/p1`, `forklift/f1`), `from_frame` (primera observación
que sustenta la condición) y `to_frame` (primer frame elegible según la regla).
Comparar con los parámetros del snapshot y anotar el tramo desde el video.
Las distancias del piloto se expresan en coordenadas normalizadas de imagen.
Un caso indeterminado requiere adjudicación antes de confirmar la revisión.

`freeze <raíz> <revisión.json> <exports.xml> ...` valida la cobertura y devuelve
el hash del conjunto. `infer <raíz> <hash> <predicciones.json>` requiere los
dos checkpoints congelados (`--person-weights`, `--forklift-weights`). Para
ONNX CUDA, añadir `--onnx-report` con un recibo del benchmark FP32 rectangular
de 384 × 640 y sus dos artefactos verificados. `score <raíz> <predicciones.json>
<hash> <resultado.json>` calcula tasas a los umbrales operacionales y AP50 sobre
los scores exportados. La evaluación temporal separa los episodios que tienen
observaciones continuas de los que cruzan descartes o cambios de época. La
hipótesis `POSSIBLE_OCCUPANT` se registra sin excluir personas de las reglas.
