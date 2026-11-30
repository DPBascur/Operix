# Arquitectura conceptual de Operix v1.0

La línea base **Operix Architecture v1.0** se cerró el 10 de septiembre de 2026. Los diagramas y ADR de esta página conservan el diseño de Etapa 2. Para ver procesos, flujos y controles del candidato, consulta la [arquitectura implementada](../cierre-academico/03-arquitectura-final.md).

## Diagramas

Los seis diagramas están disponibles en este directorio. Para los tres C4, el PNG facilita la visualización en GitHub y el PDF conserva la página documental extraída sin redibujar de la [exportación completa de IcePanel](architecture-v1.0-icepanel-export.pdf). Esta última conserva también el índice y las descripciones de actores, sistemas y componentes.

| ID | Artefacto | Visualización | Alternativa documental |
| --- | --- | --- | --- |
| C4-01 | Contexto | [PNG](C4-01-contexto.png) | [PDF](C4-01-contexto.pdf), página 2 del original |
| C4-02 | Contenedores | [PNG](C4-02-contenedores.png) | [PDF](C4-02-contenedores.pdf), página 3 del original |
| C4-03 | Componentes del motor | [PNG](C4-03-componentes-motor.png) | [PDF](C4-03-componentes-motor.pdf), página 4 del original |
| SEQ-01 | Flujo de procesamiento de un evento preventivo | [PNG](SEQ-01-flujo-evento.png) | — |
| ERD-01 | Modelo de datos | [PNG](ERD-01-modelo-datos.png) | — |
| DEP-01 | Diagrama de despliegue | [PNG](DEP-01-despliegue.png) | — |

## Decisiones de arquitectura

Los cinco ADR aprobados forman parte de la arquitectura base v1.0. Sus textos originales exportados de IcePanel se encuentran en:

| ID | Decisión documentada |
| --- | --- |
| ADR-01 | [Arquitectura híbrida y modular de Operix](adr/ADR-01.md) |
| ADR-02 | [Separación del motor de análisis y Backend](adr/ADR-02.md) |
| ADR-03 | [Persistencia desacoplada del motor](adr/ADR-03.md) |
| ADR-04 | [Selección del stack tecnológico de Operix](adr/ADR-04.md) |
| ADR-05 | [Estrategia de procesamiento de video en Operix](adr/ADR-05.md) |

## Evolución al cierre

Se mantuvieron la separación entre Motor, Backend e interfaz y la persistencia de eventos mediante API. El diseño de procesamiento diferido se amplió con RTSP y MediaMTX, reglas versionadas por fuente, sincronización de observaciones con LL-HLS y medios protegidos. Los workers corren bajo el Backend en la composición validada. Los PNG y clips se guardan en un volumen. PostgreSQL conserva los eventos, las revisiones y las sesiones de usuario. [Flujos de la implementación](../cierre-academico/03-arquitectura-final.md) · [Despliegue y recuperación](../../deployment/rtsp-lab/README.md).
