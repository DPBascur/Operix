# Retroalimentación trazable

| Observación | Origen acreditado | Cambio y evidencia | Estado |
| --- | --- | --- | --- |
| Priorizar interacción persona–equipo, regla configurable, historial y evidencia revisable | Entrevista de levantamiento, 31 de agosto. V0.15, Reuniones; Etapa 1 y matriz postentrevista. | Diseño de zonas, reglas, expedientes y revisión humana. [Objetivos](02-cumplimiento-objetivos.md). | Incorporado al prototipo. Aceptación profesional pendiente. |
| Justificar expresamente las tecnologías seleccionadas | Profesor guía, reunión del 25 de septiembre. Informe Etapa 3, §11.1.1 y §11.2.5. | ADR y actualización de decisiones verificables. [Decisiones](04-decisiones-tecnicas.md). | Documentado. |
| Las simulaciones confundían montacargas con PALLET_JACK | Usuario desarrollador y contraste en la misma secuencia. | LEGACY_DUAL para simulaciones, commit `b8df62c`. [Reconocimiento](07-resultados-reconocimiento.md). | Corregida selección; persiste variabilidad de detección. |
| Las cámaras perdían cajas y se interrumpían en transiciones | Usuario, telemetría y recorridos de monitoreo. | Marcas por emisión, reuso de detector, estabilización y tarjetas persistentes. `62596bd`, `3dae80e`. | Verificación funcional; pausas y huecos medibles. |
| Fuentes cargaba reproducción y el asistente era difícil de completar | Usuario. | Fuentes a demanda, edición manual en referencia, reglas con campos aplicables y avisos, tutoriales por rol. `0614d7d`, `3dae80e`. | Verificado en Edge con la demo de Simulación C. |
| Indicadores deben reflejar el registro y la hora en Chile | Usuario. | Datos persistidos, agregación temporal y actualización comprobada. [Resultados funcionales](06-resultados-funcionales.md). | Verificado para el contrato implementado. |
| Demostración desde Mac con inferencia en escritorio | Usuario. | Firewall limitado, CSRF exacto y compatibilidad HTTP de IDs de borrador, `0202bba`. | Login remoto confirmado; reproducción visual del Mac pendiente. |
| Contextualizar la denominación de las condiciones y su vínculo con reglas | Revisión profesional del 1 de diciembre, Anexo H del acumulativo. | Se verificaron nombres históricos y se corrigió el enlace a historial para filtrar por identidad exacta de regla, `5932f52`. [Comprobación](../../engine/evidence/ETAPA4-FINAL-VALIDATION.md). | Ajuste posterior comprobado en QA. Acciones, celulares, EPP y caída de materiales permanecen como trabajo futuro. |

La entrevista de levantamiento del 31 de agosto y la revisión profesional del 1 de diciembre son actividades distintas. El visto bueno contextual corresponde al recorrido que se mostró en la reunión.
