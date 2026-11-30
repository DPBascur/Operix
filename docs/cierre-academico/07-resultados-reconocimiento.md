# Reconocimiento y selección de perfiles

V7 es un YOLO11m unificado que se ajustó desde V3. El ONNX FP32 utiliza entrada 384 × 640, CUDA, NMS 0,45 y confianzas PERSON 0,25, FORKLIFT 0,20 y PALLET_JACK 0,10. PALLET_JACK se muestra como categoría experimental y queda excluida de canales operacionales sin validación. Se conserva la clasificación de origen y UNKNOWN cuando la motorización carece de respaldo.

| Candidato | Aporte y límite |
| --- | --- |
| LEGACY_DUAL | YOLO11m PERSON más especialista FORKLIFT v2. Reconoce el montacargas de Simulación C en 418/418 fotogramas del diagnóstico; V7 clasificó PALLET_JACK en 418 y FORKLIFT en 5. En W027 C03 el dual llega a marcar un gabinete como montacargas. |
| V1 y V2 | Primeros YOLO11 unificados, ensayos s/m, congelación parcial, entrenamiento diferenciado y pruebas de paridad. Las restricciones de clases anotadas y fidelidad impidieron sustituir el dual durante esos cortes. |
| V3 | Replay de ejemplos y validación por conjuntos. Buena recuperación de FORKLIFT en Vidal. En la evaluación visual omitió PERSON parcialmente oculto en W027 C04 junto con V7. |
| V4 | Variante de desarrollo con recortes/replay revisada antes de V5. Persistieron dos omisiones FORKLIFT y dos falsos positivos de maquinaria en las vistas consultadas durante desarrollo. No se promovió. |
| V5 / V6 | Controles de destilación, corpus más amplio y enfoque especializado. Se observaron límites por distribución, errores de etiquetas y entornos de entrenamiento. |
| V7 | Menos FP de FORKLIFT que el dual en Vidal; ONNX CUDA con despliegue sostenido. Omisiones en instalaciones, tamaños y traslaciones pequeñas. Principal para grabaciones reales y cámaras. |
| V8 | Ensayo exploratorio sin promoción. En TalTech 48 cuadros, FORKLIFT pasó de 26/20/13 (TP/FP/FN) a 21/17/18. En PPE 200 imágenes pasó de 60/8/13 a 58/17/15. Los conjuntos no forman una sola métrica. |

Sobre las 33 imágenes Vidal (14 FORKLIFT), con inferencia a 640 × 640 y umbrales fijados por candidato:

| Modelo | TP | FP | FN | F1 |
| --- | ---: | ---: | ---: | ---: |
| LEGACY_DUAL | 9 | 13 | 5 | 0,500 |
| V3 con replay | 11 | 3 | 3 | 0,786 |
| V7 | 10 | 1 | 4 | 0,800 |

La [tabla Vidal](tablas/reconocimiento-vidal.csv) incluye precision, recall, AP50 y AP50–95. No hay supervisión PERSON ni montacargas pequeños en esa muestra y la instalación es única. Ya fue consultada durante el desarrollo. El [diagnóstico por perfil](tablas/cobertura-diagnostica.csv) cuenta presencia de cajas, no aciertos verificados. Las [cuentas V7/V8](tablas/reconocimiento-v7-v8.csv) mantienen conjuntos y clases separados.

Fuentes. [LOCO](https://github.com/tum-fml/loco) se usó con su licencia CC0 y no aporta anotación PERSON. [Construction-PPE](https://docs.ultralytics.com/datasets/detect/construction-ppe/) es CC BY 4.0 y contiene mezcla de material, sin PALLET_JACK anotado en el subconjunto preparado. [Önal y Dandıl](https://data.mendeley.com/datasets/xjmtb22pff/1) y [NVIDIA PhysicalAI SmartSpaces](https://huggingface.co/datasets/nvidia/PhysicalAI-SmartSpaces) se usan para pruebas autorizadas, con atribución por recurso. Las 33 imágenes publicadas por [Vidal et al.](https://www.ijcte.org/vol18/IJCTE-V18N1-1387.pdf) fueron inventariadas y verificadas; el paquete distribuye solo las métricas. Se excluyen material interno, imágenes, etiquetas y pesos. [Campañas V1–V7 y análisis de procedencia](../../engine/evidence/ETAPA4-TECHNICAL-AUDIT.md).
