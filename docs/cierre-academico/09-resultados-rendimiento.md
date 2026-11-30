# Rendimiento y estabilidad

Equipo de referencia. AMD Ryzen 5 5500, NVIDIA RTX 3070 de 8 GiB, 32 GiB de RAM, Windows, Docker Desktop con WSL2. La prueba final usa las tres playlists ya activas en el puerto 13000. Se mantuvo UNIFIED V7 con ONNX Runtime CUDA. No se cambiaron los ajustes ni las tasas de los emisores.

## Significado de las medidas

- FPS de entrada son los de la fuente configurada, o los recibidos efectivos cuando lo indica la columna. FPS analizados se derivan del contador del Motor en ventanas de 5 s activas. FPS visibles se calculan con callbacks de presentación en Edge sobre toda la ventana, incluidas transiciones.
- Los p50/p95 locales van de la llegada registrada en el worker a un resultado. Se resume el percentil entregado por las muestras activas, sin combinar los histogramas de corridas diferentes.
- El retraso de presentación LL-HLS respecto a su borde disponible es otra métrica. Sin una marca de emisión y reloj contrastados entre extremos, no se presenta como latencia de cámara a usuario.
- El evento registrado y el medio final tienen momentos distintos. El clip requiere generar el contexto posterior. Los percentiles de publicación usan los eventos registrados y su clock definido, no la salida del navegador.
- Los cuadros descartados al desconectar, las omisiones deliberadas por muestreo y los descartes de inferencia se informan por separado. Los tracks pueden reiniciarse varias veces durante una playlist.

## Antecedentes

Los resultados del [piloto RTSP](../../engine/evidence/ETAPA4-RTSP-PILOT.md), el [benchmark OP-43](../../engine/evidence/OP-43-performance.md) y la [calificación V7](../../engine/evidence/ETAPA4-TECHNICAL-AUDIT.md#calificación-operacional-de-v3-y-v7) utilizaron configuraciones distintas. La referencia de 2 × 15 FPS con ONNX pertenece al estudio de capacidad. La comparación de detección de Vidal no evalúa rendimiento RTSP.

## Corrida final del 29 de noviembre

Ventanas de 1.810 s en la API (363 muestras) y 1.802,36 s en Edge. La entrada fue 960 × 540 a 15 FPS. Las cámaras repitieron W026 C02, W027 C05 y Önal 7_tr21, respectivamente. El equipo conservó sus cargas habituales y QA ejecutó pruebas CPU/fixture durante parte del intervalo. Esta prueba caracteriza el puesto de demostración.

| Cámara | FPS entrada efectiva | FPS analizados activos | FPS visibles con transiciones | p50 / p95 local típico (ms) | Procesados / omisiones de muestreo / descartes del Motor |
| --- | ---: | ---: | ---: | ---: | ---: |
| 01 | 15,00 | 12,00 | 13,60 | 29,60 / 53,27 | 19.374 / 4.887 / 173 |
| 02 | 15,00 | 12,00 | 13,56 | 29,00 / 51,69 | 18.772 / 4.734 / 158 |
| 03 | 15,01 | 10,20 | 9,50 | 30,44 / 47,37 | 13.809 / 3.603 / 581 |

Los contadores de frames se sumaron en runs completos dentro de la ventana PostgreSQL. En total se decodificaron 66.091 y procesaron 51.955, con 13.224 omisiones deliberadas de cadencia y 912 descartes. De estos últimos, 850 ocurrieron al cerrar la captura y cero se atribuyeron a inferencia. Los p95 locales máximos reportados por muestras activas llegaron a 443,94, 471,05 y 569,35 ms, respectivamente. No hubo errores en las consultas de telemetría.

Los 184 runs completos terminaron por fin de medio esperado (28, 27 y 129). El p95 entre término e inicio de runs en PostgreSQL fue 1,94, 1,88 y 1,73 s. El máximo entre callbacks visibles en Edge fue de 19,38, 20,55 y 20,34 s. Miden extremos distintos. El límite de cobertura de Cámara 03 coincide con un video mucho más corto y con transiciones muy frecuentes. Edge mantuvo una instancia de reproductor por cámara. Los contadores acumulados de descarte del navegador en cámaras 02 y 03 tuvieron reinicios y valores incompatibles con los callbacks presentados; quedan como diagnóstico bruto en el JSON. La cadencia visible se calcula solo con esos callbacks.

En 61 muestras de recursos, la GPU tuvo 37 % de uso mediano y 66 % máximo muestreado; VRAM 2.987–3.247 MiB (mediana a máximo). Backend usó 213,19 % de CPU mediana en Docker, donde 100 % equivale a un núcleo lógico, y 5.407,74 MiB de RAM mediana. El JSON conserva máximos y servicios separados.

PostgreSQL registró 246 condiciones (58/29/159). No se adjuntó PNG ni apareció clip nuevo durante ese intervalo. En runs completos, los workers informaron 241 omisiones de PNG y de clip por cuota. No se puede informar una latencia de entrega de clip para esa corrida. La publicación del evento sí funcionó. Los p95 locales típicos de llegada al worker a registro fueron 114,86, 82,17 y 89,91 ms; excluyen emisión de cámara y presentación en el cliente.

[CSV por cámara](tablas/rendimiento-camaras.csv) · [Resultado JSON](resultados/rendimiento-final.json) · [Gráfico](graficos/rendimiento-tres-camaras.png).
