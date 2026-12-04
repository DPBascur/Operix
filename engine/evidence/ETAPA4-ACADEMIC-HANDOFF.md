# Transferencia académica de Etapa 4

## Conciliación aprobada del 4 de diciembre de 2026

El cierre académico V0.18 acredita **7/11 actividades de Etapa 4 (63,64 %)** y **15/18 criterios de implementación (83,33 %)**. Se completan OP-74, OP-75 y OP-84. Permanecen en progreso OP-76, OP-77, OP-78 y OP-82. Los recuentos y propuestas del 3 de diciembre que figuran más abajo corresponden al corte anterior.

El candidato funcional sigue en `34cde81b7179433914f06bcef42396a96b7ea982`. Se ejecutaron con ese código ByteTrack sobre MOT17, el contraejemplo de ocupación y la comprobación de acceso y retención con PostgreSQL aislado. El registro de la regresión anterior conserva `7f26862` como revisión de ejecución. La actualización de diciembre 4 agrega evidencias y documentación.

- OP-74 define un protocolo prospectivo con Construction-PPE para desarrollo y BAuA v2 como reserva externa para PERSON. Falta comprobar el solapamiento antes de ejecutar. Los detectores congelados se conservaron.
- OP-75 reporta HOTA 36,15 %, MOTA 36,76 % e IDF1 43,98 % combinados, con 114 cambios de ID y 188 fragmentaciones. Se usaron dos escenas urbanas, GT temporal anotado y detecciones FRCNN. Sigue pendiente medir tracking industrial con detectores propios.
- OP-76 conserva el filtro desactivado por defecto. Con exclusión activa, el contraejemplo de un tercero con las mismas observaciones 2D de un ocupante pierde su candidato.
- OP-77 conserva expediente, PNG y límites de acceso tras expirar un clip RTSP elegible. La revisión por responsables continúa pendiente. El mismo ID activo sigue sin recuperarse en OP-78. OP-82 mantiene pendiente la aprobación previa del protocolo completo.
- OP-84 acredita la redacción revisada con la pauta. Los datos de comisión, firmas y evaluación siguen sujetos a confirmación institucional.

[Evidencias, datos y reproducción](../../docs/cierre-academico/conciliacion-v018/README.md) · [Matriz con criterios literales](../../docs/cierre-academico/conciliacion-v018/matriz.md).

La rama `dev` conserva el candidato inicial `8c1cca558f54d68105efdbe0cedbfcca61df5099`. La revisión de regresión de esta fase es `7f26862b8a6c6376c803c321f7abc99965570762`. El cambio de código posterior a la base es una prueba Django de expiración de clips. La actualización de la guía Docker precisa cómo preparar la imagen de V7. La revisión documental que contiene esta transferencia es el corte para entrega. El sistema de demostración y sus datos quedan fuera de la intervención.

El prototipo procesa video, aplica reglas configurables y conserva los resultados respaldados por medios protegidos. La precisión de episodios se estima dentro del ensayo controlado. Faltan anotaciones independientes para estimarla en grabaciones operacionales. La revisión profesional del 1 de diciembre dio un visto bueno al prototipo mostrado. La aprobación de umbrales, responsabilidades de retención y un eventual piloto de terreno siguen siendo decisiones separadas.

## Resultados que se pueden incorporar

| Evidencia | Resultado y alcance |
| --- | --- |
| Eventos con referencia controlada | 13 TP, 0 FP, 0 FN evaluables, 0 duplicaciones y 3 episodios con observación insuficiente. Precisión, recall y F1 de 1,00 sobre los 13 episodios observables. Cobertura de 55/56 fotogramas y de 13/16 episodios de referencia en estos fixtures. |
| Seguimiento con ByteTrack | 60/60 referencias visibles asociadas en continuidad. En el hueco breve, 57/57 visibles y el mismo ID tras tres cuadros sin observación. En oclusión prolongada, 139/140 visibles, 40 cuadros de un objeto sin observación, un cambio de ID y un visible adicional sin asociación. |
| Análisis en Edge con V7 CUDA y PostgreSQL | `7_te6` procesado completo, 301 fotogramas, 9 expedientes (4 permanencias y 5 proximidades), 9 PNG y 9 clips. El equipo de la muestra incluye una atribución sobre maquinaria que requiere revisión. Sin referencia independiente de episodios para este archivo. |
| Permisos | Historial, expediente, PNG y clip devolvieron 200 para administrador y responsable de seguridad, 403 para visualizador y 401 para anónimo en la prueba de archivo. El publicador interno autentica las escrituras. |
| Retención | Prueba nueva con PostgreSQL y medios temporales. Con 0 días el clip antiguo quedó disponible. Con un día se retiró únicamente el clip etiquetado, el expediente pasó a disponibilidad parcial, su PNG conservó los mismos bytes y el enlace anterior de clip devolvió 404. |
| Recuperación de sesión | Al interrumpir una ejecución de análisis en estado `processing`, el mismo ID devolvió 404 tras reiniciar Django. Los nueve expedientes previos y los medios muestreados siguieron accesibles. OP-78 continúa abierto. |
| Compose | Preflight con Compose 5.5.1, siete servicios, ocho volúmenes con prefijo propio, dos redes propias, RTSP interno, puertos loopback y montajes de host de solo lectura. Docker Desktop apagado. Construcción, inicio y ejecución CUDA en contenedor pendientes. |
| Regresión de `7f26862` | Backend **268/268**, Motor **614 aprobadas y 3 omitidas** por recursos optativos o plataforma, Frontend **118/118**, Edge fixture **5/5**. Lint, typecheck, build y verificación de migraciones aprobados. El recorrido real de archivo y la comprobación de recuperación también se repitieron. |
| Tres fuentes RTSP en Windows | Workers V7 CUDA durante **1.800 s cada uno**, 540p y 15 FPS de entrada. 11,86 / 11,85 / 11,61 FPS analizados en la ventana completa. Edge presentó 14,96 FPS en cada fuente. Los p95 locales típicos fueron 36,20 / 37,27 / 57,29 ms. Se registraron 525 expedientes, con 523 PNG y 523 clips, y se comprobaron las tres reconexiones. |

El ensayo multicámara separa 16.091 omisiones de muestreo de 788 descartes de 80.450 cuadros decodificados. Dos expedientes quedaron sin medios por contención del almacenamiento. Los 525 corresponden a la cámara y snapshot que los originaron, y los 523 clips disponibles coinciden con el hash publicado en sus metadatos. La prueba usa reproducción de grabaciones y workers directos. Los resultados de playlists gestionadas, autenticación de la señal y sincronización de overlays se citan según su propio entorno y fecha. [Recibo técnico y definición de las métricas](ETAPA4-FINAL-VALIDATION.md#resultados-sostenidos-de-tres-fuentes).

La unidad del ensayo controlado es el **episodio por escenario, regla e identidad** de persona o par persona–equipo. Para las reglas temporales, el episodio es una condición continua que alcanza su umbral. Para ingreso, requiere una transición observada desde fuera a dentro. Los cuadros esperados y los IDs del fixture se fijaron antes de ejecutar el evaluador. Una predicción se asocia a una sola referencia compatible dentro de ±1 cuadro a 10 FPS. Un término sin predicción asociada es FN si hubo cobertura suficiente. Una predicción sin referencia compatible se cuenta como FP. Una emisión repetida sobre una referencia ya asignada también se cuenta como FP y se desglosa como duplicación. Los tres episodios insuficientemente observados se excluyen del denominador evaluable y se informan como cobertura.

| Regla | TP | FP | FN observables | No evaluables | Precisión / recall / F1 |
| --- | ---: | ---: | ---: | ---: | --- |
| Proximidad | 3 | 0 | 0 | 1 | 1,00 / 1,00 / 1,00 |
| Coexistencia | 3 | 0 | 0 | 1 | 1,00 / 1,00 / 1,00 |
| Permanencia | 4 | 0 | 0 | 1 | 1,00 / 1,00 / 1,00 |
| Ingreso observado | 3 | 0 | 0 | 0 | 1,00 / 1,00 / 1,00 |

Para evaluación de percepción, conserva separados los resultados por imagen del [estudio de reconocimiento](../../docs/cierre-academico/07-resultados-reconocimiento.md). El ensayo controlado omite el detector, el recorrido de Edge valida integración y el ensayo RTSP mide comportamiento temporal y publicación bajo una carga determinada. Los tres tipos de prueba responden preguntas distintas.

## Contexto operacional y trazabilidad

Ejemplo reproducible de la recomendación profesional del 1 de diciembre. Guarda una regla de tipo **Ingreso observado** con ID `ingreso` y nombre **Cruce peatonal**. Registra el evento con revisión 1 y registra otro con el mismo ID tras renombrarla a **Cruce sector carga** en revisión 2. Agrega un evento con una regla separada `ingreso-norte` y utiliza en el fixture un nombre de archivo que también contenga `ingreso`. El indicador agrupa por identidad de regla. Su enlace con `rule_id=ingreso` abre únicamente los dos expedientes de esa regla y la consulta de frecuencias devuelve dos. Cada expediente conserva el nombre de su revisión efectiva, además del tipo técnico. El filtro se probó contra PostgreSQL y su enlace se probó en el Frontend. La prueba de archivo también contrastó los IDs obtenidos por el filtro con los expedientes persistidos. [Prueba de historial y frecuencias](../../backend/apps/events/test_history_pagination.py) · [Recorrido real de archivo](../../docs/cierre-academico/resultados/20261203-archivo-qa.json).

## Matriz de requisitos para la transferencia

Las definiciones originales completas, las pruebas y los límites se conservan en la [matriz técnica de requisitos](ETAPA4-FINAL-VALIDATION.md#matriz-final-de-requisitos).

| IDs | Acreditado en esta entrega | Alcance que sigue abierto |
| --- | --- | --- |
| RF-01 y RF-02 | Procesamiento completo de archivo con el detector V7 en RTX 3070 y sesiones concurrentes de laboratorio con las clases configuradas. | Generalización de PERSON y equipos ante oclusiones, escalas, ángulos e iluminación fuera de las muestras. |
| RF-03 | Seguimiento real ByteTrack con identidades sintéticas y tratamiento de discontinuidades en el pipeline RTSP. | MOT operacional por escena con identidades independientes. |
| RF-04 y RF-05 | Edición de zona y configuración de reglas en Edge. Cuatro tipos con episodios controlados y exclusión de ocupantes comprobada con fixtures. | Calibración física, umbrales de campo y representatividad para ocupantes. |
| RF-06 | Eventos, PNG, clips y expedientes persistidos. Prueba de retención limitada de clips RTSP. | Política institucional que cubra todos los tipos de evidencia. |
| RF-07 y RF-08 | Historial, indicadores por tipo y navegación por identidad de regla con nombres históricos. | Interpretación profesional de los agregados según la cobertura de la fuente. |
| RNF-01 | Trazabilidad de configuración y evento, reenvíos idempotentes y medios con acceso protegido. | Reanudación de una sesión de archivo con el mismo ID y estado de tracking. |
| RNF-02 | Rendimiento por fase y fuente con FPS, descartes y latencia local identificada. | Latencia en terreno y repetición Docker de esta revisión. |
| R-01, R-02 y R-03 | Medios públicos autorizados o sintéticos, permisos específicos y revisión humana de condiciones observadas. | Aprobación y aplicación de un procedimiento de privacidad y retención en la organización. |
| PV-01 y PV-02 | Parámetros versionados, roles comprobados y revisión profesional cualitativa. | Umbrales y roles acordados para operación y aprobación institucional de un piloto. |

## Conciliación de las once actividades de Etapa 4

Fuente oficial en `Operix-TT-Informe`, `a33fd7af40dcf8556ce8a053b20e4a71e2f2fb4b`, hoja **Backlog General**, columnas J/K, fila 50 y filas de Etapa 4 entre 78–89. Blob del XLSM `c5783b60998006e8a2f729934d69be813d96e6ac`, SHA-256 `cdcabb9682bc050ad82e9ad7d3a6efcd58e66955bcbc9629e5ab995c5794cd44`. La copia oficial se conserva intacta. [Revisión académica de referencia](https://github.com/DPBascur/Operix-TT-Informe/tree/a33fd7af40dcf8556ce8a053b20e4a71e2f2fb4b).

| ID | Criterio de aceptación literal | Estado anterior | Implementación comprobada y evidencia histórica | Evidencia del cierre | Propuesta | Límite y justificación |
| --- | --- | --- | --- | --- | --- | --- |
| OP-46 | La revisión registra participante, material revisado, observaciones, decisiones y cambios derivados. | Completado | Demostración a la contraparte de SSO y observaciones fechadas. Acumulativo §13.4 y Anexo H, tesis §3.7 y Apéndice E. | Documentación del ejemplo Indicadores → Historial con nombre y revisión. | Completado | Visto bueno contextual al prototipo. Una prueba en terreno requiere autorización propia. |
| OP-74 | Protocolo nuevo, datos apropiados y evaluación independiente quedan definidos antes de entrenar/promover un modelo. | Pendiente | Diagnóstico de generalización PERSON. Acumulativo §13.3.2, tesis §§3.3–3.4. | Material localizado no cubre la evaluación independiente requerida. Se aplicó el perfil congelado. | Pendiente | Diferimiento justificado hasta definir datos y reserva independiente para PERSON v2. |
| OP-75 | Se reportan métricas MOT sobre datos etiquetados y sus límites por escena, percepción y configuración. | Pendiente | Replay de continuidad y revisión visual. Acumulativo §13.3.3, tesis §3.5.2. | Asociaciones visibles, cambio de ID y fragmentación cuantificados con ByteTrack y referencias sintéticas. | Pendiente | Faltan tracks anotados independientes para reportar métricas MOT representativas. |
| OP-76 | La regla distingue ocupante y terceros bajo casos etiquetados sin ocultar relaciones de proximidad relevantes. | Pendiente | Proximidad base en OP-62 y exclusión optativa. Acumulativo §§13.2.2 y 13.3.3, tesis §4.2.1. | Cinco pruebas con cabina, terceros, ambigüedad, oclusión, equipo estacionario y cambio de ID. | En progreso | El fixture demuestra el comportamiento programado. Falta verificarlo en grabaciones representativas etiquetadas. |
| OP-77 | Política y controles son revisados por responsables; pruebas demuestran acceso autorizado y retención aplicada. | En progreso | Roles, reproducción protegida y límite de almacenamiento. Acumulativo §§13.2.3 y 13.3.6, tesis §§3.2.4 y 3.6.2. | Expiración optativa de clip RTSP demostrada entre Motor, PostgreSQL y API. El PNG permanece. | En progreso | Pendiente revisión por responsables y política integral para PNG, clips y registros del publicador. |
| OP-78 | Una sesión activa se recupera tras recrear Backend y mantiene estado coherente con eventos persistidos. | En progreso | Eventos conservados y recuperación de monitoreo mediante nuevas ejecuciones. Acumulativo §13.3.6, tesis §§3.6.2 y 4.2.3. | 404 reproducido para el mismo ID de archivo tras reinicio, con eventos conservados. Causa identificada en el registro de procesos de Django. | En progreso | Reanudar exige persistir identidad, estado temporal, progreso y publicación de forma coherente. |
| OP-81 | Cada observación recibida queda trazada a un cambio verificable o justificación documentada. | Completado | Feedback de Etapa 3 consignado en acumulativo §13.1 y tesis §2.7.2. | Se conserva el registro y se distingue del feedback de la profesional. | Completado | El requisito se refiere a Etapa 3. |
| OP-82 | Protocolo aprobado identifica datos, cobertura, métricas, umbrales contextuales, limitaciones y responsables antes de ejecutar. | En progreso | Diseño de validación del acumulativo §§13.3.1 y 13.4, tesis §2.7. | Protocolo técnico congelado antes de observar predicciones; condiciones y cobertura publicadas. | En progreso | La aprobación contextual previa y los umbrales de operación siguen pendientes. |
| OP-83 | Informe final reúne datos cuantitativos y cualitativos, gráficos/tablas, cumplimiento por requisito y límites observados. | Completado | Síntesis histórica del acumulativo §§13.3–13.6 y tesis capítulos 3–5. | Tablas de episodios, evidencia técnica y cualitativa y matriz actualizadas. | Completado | El análisis final documentado puede completarse con límites explícitos. |
| OP-84 | Documento final revisado contra pauta y evidencia, con gráficos, tablas, referencias y distinción entre validación técnica y experta. | En progreso | Tesis revisada y registro del 3 de diciembre. | Paquete para incorporar los resultados y revisar afirmaciones sobre OE-3. | En progreso | Confirmar portada, comisión, profesor informante, grados, evaluaciones, fechas y firmas exigidas. |
| OP-85 | Conclusiones indican evidencia y alcance de cada objetivo; recomendaciones derivan de resultados, limitaciones y revisión experta. | Completado | Acumulativo §13.6, tesis capítulo 5 y §4.2. | Balance por objetivo y texto propuesto con nuevo alcance de OE-3. | Completado | Conservar trabajo futuro fuera del MVP y el alcance parcial de la evaluación operacional. |

El corte vigente es **4/11 (36,36 %)** de Etapa 4 y **15/18 (83,33 %)** de criterios de implementación completos. La única transición propuesta es OP-76 a **En progreso**. Con ella quedarían 4 completadas, 5 en progreso y 2 pendientes. El cambio debe revisarse antes de aplicarlo al libro.

## Dónde actualizar los informes

| Documento | Sección | Actualización |
| --- | --- | --- |
| Acumulativo | §13.2, implementación y registro | Añadir el ejemplo de nombre operacional versionado y retención probada. |
| Acumulativo | §13.3, validación técnica y operacional | Agregar tabla de episodios, método de correspondencia, cobertura, resultados de archivo y RTSP separados. Dejar el seguimiento anotado como pendiente. |
| Acumulativo | §13.4 y Anexo H | Vincular el ejemplo por regla con la observación profesional. Conservar alcance y fecha de la sesión. |
| Acumulativo | §§13.5–13.6 | Conciliar las once actividades y actualizar balance de objetivos y limitaciones. |
| Tesis | §2.7, método de validación | Añadir unidad de episodio, reglas, referencia independiente de las predicciones y condiciones no evaluables. |
| Tesis | Capítulo 3, resultados técnicos y funcionales | Añadir TP/FP/FN por regla, ByteTrack, recorrido PostgreSQL con evidencias y latencias por prueba. |
| Tesis | Capítulos 4 y 5, discusión y conclusiones, Apéndice E | Precisar validez interna, límites de generalización, separación de revisión técnica y experta, y recuperación incompleta. |

## Texto propuesto para los informes

**OE-1.** Se diseñó y comprobó una arquitectura que separa percepción, seguimiento, reglas y persistencia. El Motor produce observaciones, evalúa condiciones configuradas y publica eventos con el identificador de ejecución y la configuración aplicada. El Backend conserva los expedientes y controla el acceso a sus medios.

**OE-2.** En un ensayo de archivo autorizado, el prototipo procesó 301 fotogramas mediante V7 con ONNX Runtime CUDA. PostgreSQL conservó nueve expedientes con PNG y clip. Los roles con permiso pudieron consultar los medios. Los eventos se interpretaron como condiciones configuradas que requieren revisión humana. La persistencia del expediente se comprobó ante reinicio; la recuperación de la sesión activa queda pendiente.

**OE-3.** Se evaluaron cuatro reglas mediante episodios de referencia definidos a partir de secuencias sintéticas, antes de observar las predicciones. Los 13 episodios observables fueron detectados sin falsos positivos, falsos negativos evaluables ni duplicaciones, con precisión, recall y F1 de 1,00 en ese ensayo. Tres episodios quedaron fuera del denominador evaluable por observación insuficiente. El recorrido con video real acreditó integración y las mediciones RTSP caracterizaron rendimiento en el laboratorio. Para estimar precisión, recall y generalización en terreno se requieren grabaciones con episodios e identidades anotados independientemente.

**Retroalimentación profesional.** La revisión del 1 de diciembre de 2026 entregó un visto bueno al prototipo mostrado. La interfaz permite contextualizar la condición técnica con un nombre operacional y conservar el nombre de la revisión efectiva en el expediente. La evaluación profesional orienta el vocabulario y los pasos siguientes. Las métricas de terreno, la aprobación de umbrales y la autorización de uso operacional son comprobaciones separadas.

## Evidencia reproducible

- [Protocolo congelado y episodios de referencia](../../docs/cierre-academico/17-protocolo-cierre-tecnico.md).
- [Resultados por escena, regla y fotograma](../../docs/cierre-academico/resultados/20261203-controlado.json).
- [Recibo de archivo, evidencia, autorización y recuperación](../../docs/cierre-academico/resultados/20261203-archivo-qa.json).
- [Recibo de estabilización, Compose, regresión y tres fuentes](../../docs/cierre-academico/resultados/20261203-estabilizacion-qa.json).
- [Referencia histórica multicámara del 29 de noviembre](../../docs/cierre-academico/09-resultados-rendimiento.md).
- [Informe técnico, resultados de QA y alcance de las regresiones](ETAPA4-FINAL-VALIDATION.md).

Para acompañar la entrega, utiliza el SHA publicado de `dev` y el SHA de la revisión ensayada al identificar cada resultado. Mantén el corte de demostración disponible hasta verificar la cadena Docker en QA y revisar el alcance declarado con el profesor guía. La promoción de `main` y un eventual tag `v1.0.0` requieren una decisión posterior.
