# Arquitectura implementada

La IA percibe el entorno. Las reglas interpretan el contexto visible y configurado. El evento registra una condición observada y conserva evidencia para revisión humana.

| Nivel | Implementación |
| --- | --- |
| Contexto | Administrador, responsable de seguridad y visualizador usan Next.js. Fuentes incluyen archivo autorizado y RTSP de laboratorio. El acceso remoto pasa por Tailscale hacia el mismo frontend. |
| Contenedores | Next.js sirve interfaz y proxy de mismo origen. Django REST controla identidad, configuración y evidencia. PostgreSQL conserva registros y revisiones. FFmpeg emite fuentes del catálogo y MediaMTX distribuye LL-HLS en la red interna. |
| Motor | El worker decodifica, preprocesa, infiere PERSON/FORKLIFT y alimenta ByteTrack. Las parejas y zonas son datos operacionales del Motor. OpenCV estima contactos y valida geometría. |
| Archivo | Next.js → Django prepara la sesión y configura la fuente → worker CUDA → MJPEG durante procesamiento y MP4 al finalizar → journal y persistencia → clip. |
| RTSP | FFmpeg → MediaMTX → LL-HLS autenticado y worker dedicado. Observaciones por API HTTP se asocian a emisión, run y marca del fotograma. Reinicios de contexto impiden arrastrar reglas o clips entre videos. |
| Reglas | Revisiones de fuente → condición de zona, relación, estado o duración → candidato → admisión, deduplicación e idempotencia → evento y estado de evidencia. Se suspenden reglas espaciales cuyo contexto deja de ser compatible. |
| Persistencia | Evento lleva run, frame, tiempo, regla, parámetros y objetos. PNG y clip se conservan en volumen privado. Metadatos del clip comprueban identidad y hash. Los límites de almacenamiento pueden dejar medios ausentes con el evento intacto. |

[Diagramas editables y exportaciones](diagramas/README.md). Los ADR 01–05 y esquemas C4 del [diseño de Etapa 2](../architecture/README.md) permanecen como fuente histórica. Este corte refleja los procesos, publicaciones y controles que se ejecutan hoy.
