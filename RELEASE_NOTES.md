# Notas de release

## v0.3.0 — Etapa 4 · Versión académica del prototipo

Vinculada a la [entrega académica V0.19](https://github.com/DPBascur/Operix-TT-Informe/tree/45a55c7903b8e0de361298ed272ded2ffd0b6e3e). La revisión técnica de referencia es [34cde81](https://github.com/DPBascur/Operix/commit/34cde81b7179433914f06bcef42396a96b7ea982). Se incluyen los resultados complementarios del 4 de diciembre, con sus revisiones y entornos. Las versiones internas de los paquetes se conservan según el candidato ensayado.

### Funcionalidades incorporadas desde Etapa 3

- V7 con ONNX Runtime CUDA para video industrial y monitoreo. LEGACY_DUAL para simulaciones y recuperación. Seguimiento ByteTrack por ejecución.
- RTSP concurrente, playlists de laboratorio, MediaMTX y reproducción LL-HLS con overlays sincronizados. Análisis de archivos con video anotado.
- Zonas y reglas versionadas, calibración manual y ArUco, distancia de imagen y estimación métrica aproximada cuando hay referencias físicas válidas.
- Expedientes en PostgreSQL con medios protegidos, historial e indicadores. Roles, sesiones, cuotas de almacenamiento y retención optativa de clips elegibles.

### Resultados documentados

- Vidal RGB, 33 imágenes y 14 instancias de montacargas. F1 de 0,500 (dual), 0,786 (V3) y 0,800 (V7).
- Reglas, 13 de 16 episodios identificados y tres con cobertura insuficiente. F1 de 1,00 para los evaluables.
- MOT17 con detecciones oficiales FRCNN, HOTA 36,15 %, MOTA 36,76 %, IDF1 43,98 %. Dos escenas urbanas.
- QA nativo Windows, tres fuentes RTSP durante 30 minutos. 63.571 fotogramas procesados, 525 expedientes, 523 PNG y 523 clips.

### Requisitos y alcance

[Instalación](README.md#requisitos-e-instalación) · [Docker, GPU y pesos externos](deployment/docker/README.md) · [Laboratorio y recuperación](deployment/rtsp-lab/README.md) · [Evidencia experimental](docs/cierre-academico/00-indice-evidencias.md).

Siguen pendientes la evaluación industrial independiente, la verificación física de distancias, la distinción fiable de ocupantes y terceros, la recuperación de sesiones activas, la revisión operacional de acceso y retención, la aprobación previa del protocolo completo, la construcción y ejecución de la revisión final en Docker y la medición de extremo a extremo de la latencia. Los resultados RTSP corresponden a grabaciones reproducidas en laboratorio.

## Antecedente · Candidato para demostración y revisión profesional

Estado funcional demostrado en `ef281a32c7fbc9c4379a19e5ed8adc0165b08b7d`. La revisión profesional del 1 de diciembre de 2026 fue favorable al prototipo mostrado. El cierre posterior verifica la consulta exacta por regla y sus límites. [Informe de cierre](engine/evidence/ETAPA4-FINAL-VALIDATION.md).

La instancia local de demostración usa **UNIFIED V7** con ONNX Runtime CUDA
para grabaciones reales y monitoreo. **LEGACY_DUAL** analiza las simulaciones
y sigue disponible para recuperación. Ambos perfiles utilizan ByteTrack.
Consulta la [instalación y arquitectura vigentes](README.md) y el
[procedimiento de recuperación](deployment/rtsp-lab/README.md#recuperar-legacy_dual).

- Tres cámaras de laboratorio con playlists de grabaciones autorizadas y
  monitoreo LL-HLS. Cada emisión conserva su revisión espacial y contexto de
  seguimiento. Las posiciones estimadas se dibujan y quedan fuera de las reglas.
- Seis perfiles de análisis, entre grabaciones reales y simulaciones. Los
  eventos se guardan en PostgreSQL y sus expedientes enlazan el PNG, el clip y
  la regla aplicada. Un evento expresa una condición configurada que requiere
  revisión humana.
- Los overlays indican `norm.` sin calibración métrica y permiten mostrar
  metros aproximados con una calibración física válida. Continúa pendiente
  la validación de exactitud y reconocimiento en terreno.
- Se observaron omisiones y falsos positivos sobre maquinaria fija. Subir la
  resolución recuperó detecciones en un conjunto y aumentó los falsos
  positivos en otro. Se conserva el perfil V7 evaluado para la demostración.
- Las listas revisadas usan dos vistas del almacén 026 y dos del 027 para
  demostrar proximidad, permanencia, ingreso observado y un control negativo.
  El material de Önal y Dandıl y las grabaciones anonimizadas de SPARL siguen
  en el catálogo para evaluación.
- La cuota compartida de clips se puede configurar dentro de un límite. En la instancia de demostración se comprobó la creación de PNG y clips nuevos tras aumentar los presupuestos. Las ausencias históricas permanecen visibles y los respaldos se cotejaron por hash.

[Verificación funcional](docs/cierre-academico/06-resultados-funcionales.md) · [Seguridad y evidencia histórica](docs/cierre-academico/10-seguridad-y-persistencia.md).

## v0.2.0 — Antecedente del MVP integrado de Etapa 3

Esta sección conserva el alcance y los resultados del cierre técnico de
Etapa 3. El estado operativo de la demostración figura en la sección anterior.

### Alcance

- Pipeline integrado de video, percepción dual, ByteTrack por clase, variables
  espacio-temporales y reglas configurables.
- YOLO11m COCO para PERSON, seleccionado por equilibrio calidad/costo sobre datos
  de desarrollo para análisis diferido; FORKLIFT specialist v2 congelado.
- Zonas, zone_dwell y person_forklift_proximity; distancia entre segmentos
  inferiores bajo `person_equipment_nearest_ground_edges_v1`.
- Eventos PostgreSQL, evidencia PNG, snapshots con identidad/SHA de modelos,
  journal y reenvíos acotados. Video anotado H.264 temporal de sesión.
- Histórico, filtros, frecuencias/indicadores y detalle con evidencia, mediciones
  y trazabilidad técnica, separados del dashboard ilustrativo.
- Hardening de sesiones, integridad/cadencia de video, navegación y respuestas
  obsoletas; correcciones del replay multiclase y entradas numéricas extremas.
- Ruta nativa y Docker Compose CPU/GPU, con pesos externos read-only.
- Geometría de botones compartida entre light/dark, conservando colores y estados.
- [Captura histórica de Etapa 3](assets/demo/v0.2.0/README.md) del flujo real.
  El video de esa prueba permanece fuera de Git. El
  [PoC v0.1.0](assets/demo/README.md) permanece identificado como histórico.

### Evidencia y regresión

La base de preparación de assets es `21b9b05704c2a8560d08f21a5a915b2b0a58cc91`.
El cierre P1 registró Motor 425 PASS + 2 SKIP, Backend 127/127, Frontend 37/37,
browser 1/1, lint/typecheck/build y checks Django/migraciones/dependencias aprobados.
No se convierten pruebas fixture en evaluación de percepción ni se atribuye el
benchmark histórico OP-43 al pipeline actual.

La [auditoría](engine/evidence/ETAPA4-TECHNICAL-AUDIT.md) conserva decisiones,
resultados y el gate final. La selección de PERSON **no constituye validación
independiente final**. No se reutilizan holdouts para preparar esta demo.

### Límites conocidos

- Pendientes validación externa/contextual experta y operacional final realista;
  v0.2.0 no representa cierre académico final ni sistema industrial terminado.
- Distancia normalizada en imagen, sin metros ni umbral universal de seguridad.
  Evento significa condición configurada satisfecha; requiere revisión humana.
- Gaps/cambios de ID pueden fragmentar episodios. No hay supresión automática de
  operador ni ground truth MOT suficiente para garantías de continuidad.
- MOBILE_EQUIPMENT/TRUCK y PERSON v2 diferidos. Análisis de video diferido, sin
  garantía universal de tiempo real.
- API local sin autenticación empresarial y retención manual. P2 conocidos de
  PNG, recuperación de journals truncados, deadlines, contexto de filtros y
  mantenibilidad permanecen abiertos según auditoría.

### Versionado pendiente del release final

No existe una única versión global compartida entre componentes:

- `engine/pyproject.toml`: versión del paquete Motor, fuente de metadata de build.
- `engine/src/operix_engine/__init__.py`: constante pública que debe concordar.
- `frontend/package.json`: versión propia de la aplicación Web.

En el corte de Etapa 3 esas tres fuentes declaraban **0.2.0**.
La ruta `/api/v1` es versión del contrato API y no cambia por este release.
El tag anotado v0.1.0 conserva su objetivo histórico.
