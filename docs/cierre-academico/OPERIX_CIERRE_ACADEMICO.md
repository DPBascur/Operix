# Operix — insumos para el cierre académico

**Trabajo de Título, Ingeniería Civil en Informática, Universidad Católica de Temuco.** Profesor guía Luis Alberto Caro. Fecha de entrega prevista 4 de diciembre de 2026. Candidato funcional `ef281a3`. Las pruebas y capturas anteriores conservan su corte de origen indicado en el [índice de evidencias](00-indice-evidencias.md).

## Problema, objetivos y evolución

El proyecto estudia cómo revisar interacciones entre personas, equipos móviles y zonas mediante visión artificial y reglas operacionales configurables. Los objetivos originales son diseñar la arquitectura, implementar el prototipo para el escenario prioritario y evaluar sus capacidades y límites. Véanse [objetivos y enunciados de referencia](02-cumplimiento-objetivos.md), [requisitos](tablas/objetivos-requisitos.csv) y [backlog](tablas/backlog-v015.csv).

| Etapa | Evidencia que conviene citar |
| --- | --- |
| Investigación preliminar y Etapa 1 | Problema, alcance, escenarios prioritarios y matriz postentrevista. Los antecedentes dieron origen a RF-01–08, RNF-01/02, R-01–03 y PV-01/02. |
| Etapa 2 | Diseño y decisiones C4, ADR-01 a ADR-05. La revisión del profesor pidió justificar las tecnologías. |
| Etapa 3 | Hito de implementación y extracciones de evidencia, con limitaciones de detección, tracking, acceso y recuperación. Comparar con la matriz histórica y el backlog V0.15. |
| Etapa 4 | Flujos web verificados, roles, recuperación, calibración por revisión, seguimiento de cámaras RTSP/LL-HLS, detector V7 para material real, dual para simulaciones, pruebas de hardware y repertorio de evidencia. |

## Producto y arquitectura

Aplicación Next.js/React/TypeScript, API Django REST, PostgreSQL, Docker Desktop/WSL2, FFmpeg, MediaMTX, Python/OpenCV, YOLO11, ONNX Runtime CUDA y ByteTrack. En contexto actual, el emisor entrega marcas, la UI presenta el video y sincroniza observaciones, y el Motor aplica reglas a objetos observados dentro de su época. El catálogo está separado de los expedientes. Roles y permisos se validan en Backend. La calibración ArUco y manual usa el plano del suelo y las referencias físicas confirmadas. Las distancias `norm.` tienen escala de imagen y la distancia métrica requiere calibración vigente.

Versiones verificadas. Next.js 16.4.5, React 19.3.0, TypeScript 6.0.2 (lockfile), Node 24.2.0, Python 3.12.10, Django 5.2.18, Django REST Framework 3.18.3, PostgreSQL 17.11, OpenCV 5.0.0, Ultralytics 8.4.146, ONNX Runtime GPU 1.27.0, MediaMTX 1.21.4 y FFmpeg 5.1.9 en el contenedor del Backend. Docker Engine 29.7.2.

[Arquitectura, modelo de datos y flujos](03-arquitectura-final.md) · [decisiones y desviaciones](04-decisiones-tecnicas.md) · [diagramas editables](diagramas/README.md) · [estado del candidato](01-estado-final.md).

## Resultados reutilizables

- [Pruebas funcionales y regresiones del corte](06-resultados-funcionales.md). [Protocolo con escenarios positivos y negativos](05-protocolo-validacion.md). [Guía de Simulación C](../demostracion-academica.md).
- [Evolución de detectores, procedencia, TP/FP/FN y AP](07-resultados-reconocimiento.md). V7 consigue F1 0,800 frente a 0,500 del dual en 33 imágenes Vidal. Simulación C muestra la situación opuesta en el diagnóstico por cuadro. Analizar cada conjunto y tipo de evidencia por separado.
- [Seguimiento y continuidad](08-resultados-tracking.md). El replay distingue eventos observables de intervalos perdidos. No se calculó MOT formal sobre verdad independiente.
- [Rendimiento por cámara](09-resultados-rendimiento.md). La corrida simultánea final mantuvo 12/12/10,2 FPS de análisis activo mediano y 13,60/13,56/9,50 FPS visibles en Edge. Se registraron 246 condiciones sin medios nuevos en la ventana debido a la cuota saturada. La latencia local de análisis, la disponibilidad del evento y la experiencia del reproductor tienen orígenes temporales distintos.
- [Seguridad, retención y restauración](10-seguridad-y-persistencia.md). Se restauró el respaldo de 5.790 expedientes del 30 de noviembre y se comprobó su conservación tras configurar la cuota de evidencia. Los conteos anteriores corresponden a otros cortes.
- [Retroalimentación incorporada](12-retroalimentacion.md) y [registro de revisión profesional del 1 de diciembre](13-validacion-profesional-pendiente.md). [Cierre técnico del 3 de diciembre y síntesis para los informes](../../engine/evidence/ETAPA4-FINAL-VALIDATION.md).
- [Figuras](15-inventario-capturas.md) y [versión](16-cierre-version.md).

## Afirmaciones permitidas y cuestiones abiertas

El prototipo registra condiciones definidas que se satisfacen en observaciones disponibles. Los expedientes permiten revisar una situación. El conteo no mide prevalencia de incidentes. La validación técnica se realizó en escenarios controlados y la revisión profesional fue favorable al recorrido demostrado. Continúan pendientes la exactitud física en terreno, el seguimiento MOT formal, la mejora de generalización y la política de retención. [Limitaciones y líneas de trabajo](14-limitaciones-y-trabajo-futuro.md).

## Fuentes para la redacción

Pauta y Rúbrica del Trabajo de Título; Investigación Preliminar; informes de Etapas 1, 2 y 3, con los objetivos y requisitos de las secciones 3 y 6; matriz postentrevista; Product Backlog V0.15; repositorio Operix y ADR históricos. Son antecedentes que ya existen. Las fuentes de datos y licencias figuran en [Reconocimiento](07-resultados-reconocimiento.md), y los archivos cuantitativos y visuales en el [índice de evidencias](00-indice-evidencias.md).
