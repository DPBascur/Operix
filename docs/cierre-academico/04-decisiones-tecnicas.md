# Decisiones de cierre

| Decisión | Motivo y evidencia | Límite |
| --- | --- | --- |
| Núcleo de percepción separado de reglas | Versionar reglas sin reentrenar y conservar la interpretación contextual del evento. ADR-01, ADR-02, ADR-03. | Detectar un objeto no demuestra una condición. |
| ByteTrack y épocas | Aprovecha continuidad bajo observaciones suficientes; el replay verifica separación de continuidad visual y temporal. [Tracking](08-resultados-tracking.md). | Las identidades no cruzan emisiones o discontinuidades incompatibles. |
| V7 y recuperación dual | ONNX CUDA en RTSP y material real, detección dual en simulaciones por la confusión de clase de V7 en Simulación C. [Reconocimiento](07-resultados-reconocimiento.md). | V7 tiene fallos conocidos en cámaras elevadas y maquinaria fija. |
| Worker por cámara y baja latencia por LL-HLS | Aislamiento entre fuentes, medición local separada de presentación y sincronización por marcas compartidas. [Rendimiento](09-resultados-rendimiento.md). | La cadencia de análisis puede ser distinta de la de video. |
| Geometría por revisión | Homografía de plano solo con medidas verificadas, comparando encuadre y referencias; fallback informativo `norm.` y suspensión cuando corresponde. | Oclusión, perspectiva y error de contacto afectan la medición. |
| Medios protegidos en mismo origen | Cookies de sesión HttpOnly y SameSite, CSRF y permisos en Django. El Motor publica por identidad interna. [Seguridad](10-seguridad-y-persistencia.md). | La protección Tailscale se apoya en firewall y en la red privada. |
