# Conciliación del Product Backlog V0.18

Aprobada el 4 de diciembre de 2026. Criterios transcritos de Backlog General, columna K, de V0.17. Se conservan los 85 criterios del libro.

| Actividad | Criterio literal | V0.17 | V0.18 | Evidencia y justificación |
| --- | --- | --- | --- | --- |
| OP-46 | La revisión registra participante, material revisado, observaciones, decisiones y cambios derivados. | Completado | Completado | Demostración del 1 de diciembre y registro de observaciones. Se acreditó el filtro exacto por regla en la revisión posterior. |
| OP-74 | Protocolo nuevo, datos apropiados y evaluación independiente quedan definidos antes de entrenar/promover un modelo. | Pendiente | Completado | Protocolo prospectivo, datos de desarrollo y reserva externa definidos. Queda pendiente verificar su solapamiento antes de ejecutar, sin entrenamiento ni promoción. |
| OP-75 | Se reportan métricas MOT sobre datos etiquetados y sus límites por escena, percepción y configuración. | Pendiente | Completado | Métricas formales de ByteTrack sobre dos escenas urbanas MOT17 con FRCNN externo. La evaluación industrial con percepción Operix permanece abierta. |
| OP-76 | La regla distingue ocupante y terceros bajo casos etiquetados sin ocultar relaciones de proximidad relevantes. | En progreso | En progreso | Cinco pruebas de ocupación y un contraejemplo: un tercero con proyección y movimiento indistinguibles pierde su candidato con exclusión activa. Sigue desactivada por defecto. |
| OP-77 | Política y controles son revisados por responsables; pruebas demuestran acceso autorizado y retención aplicada. | En progreso | En progreso | Permisos y expiración optativa con PostgreSQL 17.11 aislado. Falta revisión por responsables. |
| OP-78 | Una sesión activa se recupera tras recrear Backend y mantiene estado coherente con eventos persistidos. | En progreso | En progreso | El ID de sesión activa devuelve HTTP 404 tras reiniciar Django. Persisten nueve expedientes y medios muestreados. |
| OP-81 | Cada observación recibida queda trazada a un cambio verificable o justificación documentada. | Completado | Completado | Registro de retroalimentación de Etapa 3 y decisiones trazables. |
| OP-82 | Protocolo aprobado identifica datos, cobertura, métricas, umbrales contextuales, limitaciones y responsables antes de ejecutar. | En progreso | En progreso | Protocolo técnico fijado. Falta acreditar aprobación previa del protocolo completo, con umbrales contextuales y responsables. |
| OP-83 | Informe final reúne datos cuantitativos y cualitativos, gráficos/tablas, cumplimiento por requisito y límites observados. | Completado | Completado | Resultados cuantitativos, revisión cualitativa y matriz por requisito de ambos informes. |
| OP-84 | Documento final revisado contra pauta y evidencia, con gráficos, tablas, referencias y distinción entre validación técnica y experta. | En progreso | Completado | Tesis y acumulativo compilados y revisados con la pauta. Las hojas institucionales reservan los campos por confirmar. |
| OP-85 | Conclusiones indican evidencia y alcance de cada objetivo; recomendaciones derivan de resultados, limitaciones y revisión experta. | Completado | Completado | Conclusiones y recomendaciones contrastadas con objetivos, resultados y límites. |

Etapa 4 pasa de 4/11 (36,36 %) a **7/11 (63,64 %)**. Quedan cuatro en progreso y cero pendientes. La implementación acumulada permanece en **15/18 (83,33 %)**, con OP-76, OP-77 y OP-78 abiertos. OP-74, OP-75 y OP-84 pertenecen al balance general de actividades.
