# Operix

Operix es un sistema inteligente para el análisis preventivo de riesgos operacionales mediante visión artificial. Integra detección de objetos, seguimiento multiobjeto, análisis espacio-temporal y reglas operacionales configurables para transformar secuencias de video en eventos estructurados, asociados a metadatos y evidencia visual para revisión humana.

> La IA percibe el entorno; las reglas interpretan el contexto.

**Etapa 4 · Versión académica del prototipo · Corte del 4 de diciembre de 2026**

![Resumen operativo de Operix con historial de eventos y filtros por procedencia](assets/demo/current/dashboard.jpg)

## Problema abordado

Revisar manualmente horas de video dificulta localizar interacciones breves entre personas, equipos y zonas de trabajo. Operix organiza observaciones en expedientes y conserva la regla y su versión para que el equipo de seguridad pueda revisar qué condición se registró y en qué contexto.

## Características principales

- Análisis de archivos con vista previa y salida anotada. Monitoreo RTSP concurrente, playlists de laboratorio y reproducción LL-HLS con detecciones y distancias sincronizadas.
- Seguimiento ByteTrack, zonas por fuente y reglas de proximidad, permanencia, ingreso observado y coexistencia. Calibración del plano del suelo mediante referencias manuales o patrones ArUco compatibles.
- Eventos vinculados al escenario, observaciones y configuración efectiva, con PNG y clip cuando están disponibles. Historial paginado e indicadores filtrables basados en PostgreSQL.
- Catálogo autorizado, gestión de cámaras, acceso por roles y permisos aplicados a expedientes, medios y video. Presupuestos de almacenamiento y retención optativa de clips elegibles.

## Arquitectura del sistema

En Compose, Django coordina los workers del Motor y conserva configuración, sesiones de usuario y eventos en PostgreSQL. Los medios se guardan en un volumen privado. Next.js sirve la interfaz y un proxy del mismo origen para API y medios protegidos. El laboratorio agrega emisores FFmpeg y MediaMTX. En modo nativo se conservan las mismas responsabilidades.

```mermaid
flowchart LR
    F[Archivo] --> M[Motor de análisis]
    R[Fuente RTSP] --> M
    R --> T[MediaMTX]
    M --> B[Django REST]
    B --> P[(PostgreSQL)]
    B --> E[PNG y clips privados]
    B --> W[Next.js]
    T -->|LL-HLS protegido por el proxy web| W
    W --> N[Navegador]
```

[Arquitectura implementada](docs/cierre-academico/03-arquitectura-final.md) · [Diseño conceptual e histórico](docs/architecture/README.md).

## Flujo de procesamiento

1. El Motor decodifica el video, ejecuta el detector y asocia observaciones con ByteTrack dentro de cada ejecución.
2. La geometría de la fuente permite estimar posición y distancia. Una escala física confirmada y una calibración válida habilitan metros aproximados. En su ausencia, `norm.` expresa distancia en coordenadas de imagen.
3. El Motor evalúa la regla versionada sobre observaciones efectivas. El evento conserva la configuración y el contexto. Las posiciones interpoladas en el navegador sirven a la visualización.
4. Django registra el evento y habilita la consulta autorizada del expediente y sus medios. Los indicadores cuentan condiciones registradas para revisión humana.

## Perfiles de detección

| Perfil | Uso en la configuración de Etapa 4 |
| --- | --- |
| **UNIFIED V7** | Detector unificado basado en YOLO11m, con ONNX Runtime CUDA para grabaciones reales y RTSP. Conserva `PALLET_JACK` como categoría experimental de percepción. |
| **LEGACY_DUAL** | YOLO11m COCO para PERSON y especialista FORKLIFT v2 con PyTorch. Se usa en las simulaciones configuradas y está disponible como perfil de recuperación. |

Los checkpoints y modelos ONNX se preparan fuera de Git y se montan en solo lectura. [Pesos y configuración](deployment/docker/README.md#gpu-y-perfiles-del-motor) · [Recuperación a LEGACY_DUAL](deployment/rtsp-lab/README.md#recuperar-legacy_dual).

## Capturas y demostraciones

| Recorrido | Qué muestra |
| --- | --- |
| **Análisis de archivo** | Selección de grabación o carga manual, zona y regla, vista previa durante el procesamiento y MP4 anotado al completar. [Recorrido reproducible](docs/demostracion-academica.md). |
| **Monitoreo RTSP** | Reproducción de grabaciones autorizadas como cámaras de laboratorio, observaciones sincronizadas con LL-HLS y consulta de un evento con PNG y clip. [Preparación del laboratorio](deployment/rtsp-lab/README.md#recorrido-de-demostración). |

<details>
<summary>Ver extracto de análisis de archivo · grabación real de Önal y Dandıl</summary>

![Extracto anotado de una grabación industrial con una persona, un montacargas y una distancia en unidades normalizadas](assets/demo/current/analisis-extracto.webp)

Salida del análisis de `7_te6`. El azul delimita la zona y la distancia `norm.` se calcula en coordenadas de imagen. [Önal y Dandıl, Mendeley Data V1, CC BY 4.0](https://data.mendeley.com/datasets/xjmtb22pff/1?download=1).

</details>

<details>
<summary>Ver extracto de evidencia RTSP · grabación de laboratorio de NVIDIA SmartSpaces</summary>

![Clip del expediente generado en el laboratorio RTSP con una zona de acceso y una pareja persona-montacargas observada](assets/demo/current/rtsp-extracto.webp)

Extracto del clip de un evento de Cámara 01, emitida en el laboratorio a partir de Warehouse 026, cámara 0002. [NVIDIA PhysicalAI SmartSpaces, CC BY 4.0](https://huggingface.co/datasets/nvidia/PhysicalAI-SmartSpaces).

</details>

<details>
<summary>Ver capturas de Análisis, Monitoreo, zonas, reglas, expediente e indicadores</summary>

**Análisis de grabación real**

![Selector de perfiles y resultado anotado con cajas y distancia normalizada](assets/demo/current/analisis.jpg)

**Monitoreo de laboratorio**

![Mosaico de tres emisiones de laboratorio con capas de detección y distancia](assets/demo/current/monitoreo.jpg)

**Zona de Simulación C y configuración de reglas**

![Editor de una zona dibujada sobre un fotograma sintético](docs/demostracion/zona.jpg)
![Editor de plantillas de reglas operacionales](docs/cierre-academico/capturas/07-reglas.jpg)

**Expediente e indicadores**

![Expediente de ingreso a zona con fotograma anotado y pestaña de clip](assets/demo/current/expediente.jpg)
![Indicadores con filtros, frecuencia y recurrencia basados en registros](docs/cierre-academico/capturas/08-indicadores.jpg)

</details>

Las capturas proceden de Edge en la instancia local o QA. Los conteos corresponden al corte de cada captura. Las grabaciones de las simulaciones A/B/C son sintéticas; las grabaciones industriales del catálogo tienen procedencia independiente. [Créditos y modificaciones del material visual](THIRD_PARTY_NOTICES.md#material-visual-de-la-demostración-actual).

## Tecnologías

| Capa | Tecnologías |
| --- | --- |
| Web | Next.js, React, TypeScript, Tailwind CSS, hls.js |
| API y persistencia | Django REST Framework, PostgreSQL |
| Visión | Python 3.12, OpenCV, YOLO11, ByteTrack, PyTorch, ONNX Runtime CUDA |
| Video y entorno | RTSP, MediaMTX, FFmpeg, LL-HLS, Docker Compose |

## Requisitos e instalación

Para una instalación nueva en Windows, usa Git, PowerShell y Docker Desktop con Compose en modo de contenedores Linux. El siguiente recorrido inicia la infraestructura, permite crear una cuenta y verificar el acceso.

```powershell
git clone https://github.com/DPBascur/Operix.git
cd Operix
if (-not (Test-Path .env)) { Copy-Item .env.docker.example .env }
# Completar OPERIX_DOCKER_DB_PASSWORD y OPERIX_DOCKER_SECRET_KEY en .env.
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec backend python manage.py createsuperuser
```

Entra en [Operix local](http://127.0.0.1:13000). Las guías de [Backend](backend/README.md), [Frontend](frontend/README.md) y [Motor](engine/README.md) incluyen la alternativa nativa.

## Configuración de Docker y GPU

El Compose base permite comprobar infraestructura y acceso sin reservar GPU. Para análisis real, configura un controlador NVIDIA compatible con CUDA 13, WSL2 en Windows o NVIDIA Container Toolkit en Linux, y los montajes de modelos de la sobrecapa GPU. V7 requiere la imagen con ONNX Runtime GPU y los artefactos ONNX correspondientes. El equipo de referencia fue una RTX 3070 de 8 GiB y un Ryzen 5 5500.

Sigue la [guía de Docker, GPU y pesos](deployment/docker/README.md) y el [orden de sobrecapas del laboratorio RTSP](deployment/rtsp-lab/README.md). Usa un proyecto Compose separado para QA y conserva los volúmenes de las instalaciones existentes. PostgreSQL y los servicios internos permanecen en redes privadas.

## Resultados experimentales

| Ensayo | Resultado y alcance |
| --- | --- |
| Reconocimiento de montacargas | F1 **0,500** para LEGACY_DUAL, **0,786** para V3 y **0,800** para V7. Muestra diagnóstica Vidal RGB consultada durante el desarrollo, con 33 imágenes y 14 instancias anotadas. [Reconocimiento](docs/cierre-academico/07-resultados-reconocimiento.md) |
| Reglas | **13 de 16** episodios de referencia correctamente identificados y tres sin cobertura suficiente. F1 **1,00** calculado exclusivamente sobre el subconjunto evaluable. [Ensayo controlado](engine/evidence/ETAPA4-FINAL-VALIDATION.md#resultados-nuevos-de-reglas-y-seguimiento) |
| Seguimiento | **HOTA 36,15 %**, **MOTA 36,76 %** e **IDF1 43,98 %** con el adaptador ByteTrack y las detecciones FRCNN oficiales de dos escenas urbanas MOT17. [Configuración y resultados](docs/cierre-academico/conciliacion-v018/README.md#op-75--bytetrack-con-referencia-temporal-mot17) |
| Rendimiento | Tres fuentes RTSP durante 30 minutos en QA nativo Windows. **63.571** fotogramas procesados, **525** expedientes, **523** PNG y **523** clips. Las latencias del worker se miden desde la llegada al Motor. [Resultados sostenidos](engine/evidence/ETAPA4-FINAL-VALIDATION.md#resultados-sostenidos-de-tres-fuentes) |

Cada resultado conserva su entorno y revisión. La corrida Docker del 29 de noviembre corresponde a un corte anterior del software. [Índice de evidencia](docs/cierre-academico/00-indice-evidencias.md).

## Limitaciones conocidas

- Siguen pendientes la evaluación industrial independiente, la verificación física de distancias y la aprobación previa del protocolo operacional completo. La revisión profesional del 1 de diciembre valoró el prototipo demostrado.
- Persisten omisiones y falsos positivos de reconocimiento. La opción experimental de exclusión de ocupantes está desactivada porque puede confundir un ocupante con un tercero próximo. [Caso de prueba](docs/cierre-academico/conciliacion-v018/README.md#op-76--ocupación-y-terceros)
- El sistema conserva los expedientes persistidos tras un reinicio. La reanudación de una sesión activa sigue pendiente. Los controles de acceso y retención tienen pruebas técnicas y requieren revisión de los responsables operacionales.
- El candidato requiere comprobar construcción y ejecución completa en Docker. Queda pendiente medir de extremo a extremo desde la fuente hasta la disponibilidad del evento. Los resultados de laboratorio tienen el alcance de las fuentes y del hardware ensayados.

## Documentación académica

La revisión técnica de referencia evaluada es [`34cde81`](https://github.com/DPBascur/Operix/commit/34cde81b7179433914f06bcef42396a96b7ea982). La publicación incorpora las [evidencias del 4 de diciembre](docs/cierre-academico/conciliacion-v018/README.md) y el [protocolo prospectivo para PERSON](engine/evidence/PERSON-INDEPENDENT-HOLDOUT-PROTOCOL.md). La tesis, el acumulativo y el Product Backlog corresponden a la [entrega académica V0.19](https://github.com/DPBascur/Operix-TT-Informe/tree/45a55c7903b8e0de361298ed272ded2ffd0b6e3e). V0.19 identifica los documentos y v0.3.0 la publicación del repositorio técnico.

[Notas de versión](RELEASE_NOTES.md) · [Producto](PRODUCT.md) · [Diseño](DESIGN.md) · [Evidencia del Motor](engine/evidence/README.md).

## Autor y licencia

Trabajo de Título de **Daniel Felipe Peña Bascur**, Ingeniería Civil en Informática, Universidad Católica de Temuco, con la guía de Luis Alberto Caro.

El código propio se distribuye bajo [AGPL-3.0-or-later](LICENSE). Los recursos de terceros conservan las licencias indicadas en las [atribuciones](THIRD_PARTY_NOTICES.md).
