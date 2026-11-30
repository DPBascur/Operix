# Protocolo para reproducir la validación

Cotejar primero `HEAD`, imágenes, salud, migraciones y fuente autorizada. Los casos con fallos inducidos se ejecutan en QA. Fijar detector, regla, versión, polígonos y umbral antes de observar resultados. Registrar observación del objeto, ID, pertenencia y cobertura además del evento.

| Caso | Entrada y condición esperada | Verificación y limitación |
| --- | --- | --- |
| F01 | Tres simulaciones con LEGACY_DUAL y tres grabaciones reales con V7. Seleccionar, preparar, iniciar, observar avance y terminar. | Revisar identidad de fuente, 100 % de progreso y detector del resultado. En QA cancelar, recuperar y repetir sin recargar. |
| F02 | Tres cámaras en sus listas, una pestaña Monitoreo y pantalla de vigilancia. | Confirmar tres señales, tarjetas persistentes, un único run activo por cámara, transición de época, recuperación y clip. Abrir Fuentes sin señal activa hasta solicitar vista previa. |
| F03 | Filtrar por período, procedencia, tipo, regla y zona. | Comparar el filtro con PostgreSQL, verificar enlace al dossier, versión, PNG y clip autorizados. |
| E01 | Simulación C, `warehouse_box_pickup.mp4`, zona de cuatro vértices y PERSON, permanencia ≥ 2 s. | Debe producir un episodio observable alrededor de 2 s con PNG/clip. Repetir tras cambiar a 2,2 s y verificar versión y actividad. [Guía exacta](../demostracion-academica.md). |
| E02 | Fotograma con referencias suficientes medidas y referencia degenerada/insuficiente. | La primera permite propuesta validada; las segundas suspenden medida métrica. Validar con patrón sintético y asistente, dejando el terreno pendiente. |
| E03 | W026 C02, escena de acceso al pasillo, plantilla de proximidad de la demo. | Verificar la pareja observada y distancia normalizada frente al umbral de la revisión. Un tramo sin personas o montacargas observados es no concluyente. |
| E04 | W027 C05 y revisión de ingreso observado. | Una transición exterior→interior permite evento. Snapshot debe demostrar que la persona inicialmente dentro no cumple por sí sola. |
| E05 | W027 C06, revisión de control de proximidad. | Verificar que se observen los objetos y que la condición configurada permanezca incumplida. Si uno no se detecta, clasificar aparte la falta de cobertura. |
| E06 | Replay 12 FPS con interrupción y salto aislado. | Cuatro condiciones observables; los dos episodios sin observación suficiente no se contabilizan como detectados. [Resultado](resultados/replay-continuidad-historico.json). |
| E07 | Dos geometrías distintas de la misma cámara o encuadre inválido. | Una revisión de otra fuente no habilita metros ni reglas dependientes. Una nueva revisión conserva el snapshot anterior. |
| S01 / R01 | Sesión válida y anónima, tres roles, reinicio y respaldo. | Probar rutas y API con permisos reales. Restaurar una copia aislada y verificar eventos, medios, configuración y playlists. |
| P01–P03 | Detección, tracking y rendimiento | Separar GT humano, observación diagnóstica y métricas de transporte. Usar la misma muestra/configuración para comparaciones directas. |

Las revisiones y el significado de los eventos de las grabaciones públicas se documentan en la [guía del laboratorio](../../deployment/rtsp-lab/README.md). La matriz es técnica; la aprobación contextual se obtiene por separado.

[Resultados históricos y parámetros exactos](resultados/reglas-y-encuadre-historicos.json). En Simulación A se observó ingreso de PERSON en el cuadro 213. En Simulación B la proximidad sin condición de movimiento se observó en el cuadro 197 y la variante con movimiento en el 199. La medición de 5 m usada en ese fixture dependía de una referencia controlada. Ante un encuadre desplazado la evaluación espacial se suspendió desde el cuadro 152, pasó a INVALID en el 168 y no registró condiciones. Con fondo sin textura pasó a UNAVAILABLE desde el cuadro 8. Las reglas y esperas son las de cada prueba, sin extrapolar umbrales de seguridad.
