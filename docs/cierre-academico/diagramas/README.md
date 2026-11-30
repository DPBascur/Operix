# Diagramas de la implementación

| Vista | Editable | Exportación |
| --- | --- | --- |
| Contexto, contenedores, Docker, roles y acceso Tailscale | [Mermaid](01-contexto-despliegue.mmd) · [SVG](01-contexto-despliegue.svg) | [PNG](01-contexto-despliegue.png) |
| Motor, visión, archivos, RTSP, LL-HLS y reglas | [Mermaid](02-pipeline.mmd) · [SVG](02-pipeline.svg) | [PNG](02-pipeline.png) |
| Datos, expedientes, medios y recuperación | [Mermaid](03-persistencia.mmd) · [SVG](03-persistencia.svg) | [PNG](03-persistencia.png) |

Las flechas reflejan recorridos operativos. En la vista de persistencia, `Event.analysis_run_id` es un identificador del contrato y `CameraRun.snapshot` tiene relación uno a uno con el snapshot. El archivo MP4 y su metadato viven en el volumen. Una nueva emisión, reconexión o pérdida de continuidad corta el contexto espacial o temporal según sus marcas, antes de evaluar reglas.
