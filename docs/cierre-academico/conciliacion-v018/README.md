# Evidencias de conciliación de Etapa 4

Resultados del 4 de diciembre de 2026. Las nuevas pruebas de código se ejecutaron en el candidato funcional [`34cde81b7179433914f06bcef42396a96b7ea982`](https://github.com/DPBascur/Operix/tree/34cde81b7179433914f06bcef42396a96b7ea982). Los recibos de la regresión anterior corresponden a [`7f26862b8a6c6376c803c321f7abc99965570762`](https://github.com/DPBascur/Operix/tree/7f26862b8a6c6376c803c321f7abc99965570762). La incorporación de estos resultados es documental.

[Criterios literales y estado por actividad](matriz.md).

## OP-74 · Protocolo prospectivo PERSON v2

La investigación histórica evidenció una brecha de generalización del detector anterior y un intercambio entre recuperación y falsos positivos del modelo COCO. Se definen los datos y el protocolo de una comparación posterior. La conciliación no ejecutó entrenamiento, inferencia en la reserva ni promoción.

1. **Desarrollo.** [Ultralytics Construction-PPE, edición de noviembre de 2026](https://docs.ultralytics.com/datasets/detect/construction-ppe/), CC BY 4.0, clase PERSON (ID 5). La mezcla de imágenes capturadas y generadas exige estratificación. Sus 800/200 imágenes de entrenamiento y validación sirven para desarrollo y calibración. Agrupar por fuente o escena ante tomas relacionadas, cotejar duplicados exactos y visuales y congelar el manifiesto antes del ajuste. El conjunto de 200 imágenes ya se consultó en desarrollo.
2. **Reserva externa.** [Waurich, Täsch, Siedel y Wolny, Person Detection on Construction Sites v2](https://doi.org/10.5281/zenodo.14884208), CC BY-SA 4.0. Se comprobó la ficha original por MD5 `312a38c5a785f9ae5c368af8d16c39ba`. Contiene 136 registros de escena, 74 de taller industrial y 62 de construcción. Los [autores](https://doi.org/10.25368/2025.392) describen revisión humana de las cajas PERSON. Reservar toda la colección v2 fuera de entrenamiento y calibración y conservar agrupamiento por grabación de origen. Comparar sus fuentes y huellas con los manifiestos de desarrollo antes de ejecutar la evaluación. Esa verificación de solapamiento queda pendiente. El archivo de imágenes no se descargó para esta conciliación.
3. **Comparación.** Fijar el manifiesto, los pesos congelados y sus hashes, el preprocesamiento, NMS y el punto de operación de cada modelo en desarrollo. Comparar PERSON de LEGACY_DUAL y V7 con un futuro candidato, si se entrena. Ejecutar una vez por candidato el corte externo, con correspondencia por IoU de 0,50 uno a uno y TP, FP, FN, precisión, recall, F1 y AP. Desglosar por tamaño de persona, iluminación y entorno, conservando el agrupamiento por escena. Informar separadamente sobre el cambio de dominio entre taller, construcción y CCTV de almacén.

## OP-75 · ByteTrack con referencia temporal MOT17

Se usaron `MOT17-02-FRCNN` (plaza urbana, 600 cuadros, 30 FPS) y `MOT17-05-FRCNN` (calle, cámara móvil, 837 cuadros, 14 FPS), partición de entrenamiento de [MOTChallenge](https://motchallenge.net/data/MOT17/). El [archivo oficial MOT17Labels.zip](https://motchallenge.net/data/MOT17Labels.zip), CC BY-NC-SA 3.0, tiene SHA-256 `0aa79322e91583369f42f17c4d79a0b145380d8732487bba59272048dc82b2b9`. Incluye anotaciones de identidad por cuadro y detecciones FRCNN públicas. Se agregan solo resultados y scripts, que no incorporan imágenes, anotaciones originales ni trayectorias individuales.

El adaptador de Operix ejecutó Ultralytics 8.4.146, con umbrales alto y bajo 0,25 y 0,10, umbral para pista nueva 0,25, asociación 0,80, buffer de 30 cuadros y fusión de confianza. Se reinició por secuencia y se avanzó un paso por cuadro. El buffer se expresa en cuadros y las dos escenas tienen frecuencias distintas. Se evaluó la clase peatón con el preprocesamiento oficial y umbral IoU 0,50 en CLEAR e Identity. HOTA integra umbrales de localización. El combinado es la agregación de TrackEval. Las detecciones de entrada afectan los resultados, incluida la cantidad de falsos negativos. La prueba caracteriza esas dos escenas urbanas e informa sobre el seguimiento, con la evaluación industrial de extremo a extremo aún pendiente.

| Secuencia | Cuadros | HOTA | MOTA | IDF1 | Cambios de ID | Fragmentaciones |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MOT17-02 | 600 | 33,18 % | 32,55 % | 39,63 % | 58 | 106 |
| MOT17-05 | 837 | 42,82 % | 48,07 % | 54,44 % | 56 | 82 |
| Combinado | 1.437 | 36,15 % | 36,76 % | 43,98 % | 114 | 188 |

[Configuración original](mot-configuracion.txt) · [Consola de TrackEval](mot-trackeval.txt) · [CSV detallado](mot-detalle.csv) · [Script](mot_eval.py).

Para reproducir, usar el entorno del Motor del candidato con Python 3.12 y sus dependencias, incluido Ultralytics 8.4.146. En un directorio externo `WORK`, colocar el ZIP oficial y extraer [TrackEval fijado](https://github.com/JonathonLuiten/TrackEval/tree/12c8791b303e0a0b50f753af204249e622d0281a) en `WORK/TrackEval-12c8791b303e0a0b50f753af204249e622d0281a`. Con `engine/src` en `PYTHONPATH`, ejecutar `python docs/cierre-academico/conciliacion-v018/mot_eval.py track WORK` desde la raíz. Para puntuar, ejecutar el mismo script con `score WORK` y dependencias aisladas (NumPy 2.4.0, SciPy 1.15.3 y dependencias de importación de TrackEval). El script restaura dos alias históricos de NumPy localmente para la puntuación. El aviso sobre `pycocotools` corresponde al benchmark BURST, que no se utilizó.

## OP-76 · Ocupación y terceros

Las cinco pruebas de `engine/tests/test_occupants.py` pasaron. El contraejemplo etiqueta por construcción dos escenas físicas que entregan idénticas cajas y movimiento al Motor: ocupante del vehículo propio y peatón adyacente proyectado en la cabina. En ambas el Motor entrega un candidato con exclusión desactivada y cero con la opción activada, con razón `possible_occupant`. Este caso acredita un falso negativo para el tercero bajo la opción experimental. La exclusión sigue desactivada por defecto.

Reproducción desde la raíz del candidato, con `engine/src` en `PYTHONPATH`: `python docs/cierre-academico/conciliacion-v018/ocupacion.py`. [Salida](ocupacion-resultado.txt).

## OP-77 · Permisos tras retención

Se ejecutó Django 5.2.18 y PostgreSQL 17.11 en un clúster vacío desechable con loopback, base y medios propios. Se usó autenticación por sesión real con CSRF y publicación separada por token interno. El PNG y el expediente preservaron sus datos antes y después de expirar el clip RTSP simulado. Con retención en cero se conservó el clip. Con un día y un clip modificado dos días antes, expiró un clip elegible sin error. Se verificó la matriz de acceso al expediente, PNG y clip tanto antes como después de expirar. La revisión por responsables sigue pendiente.

Con un PostgreSQL de QA desechable y las variables de Django apuntando a esa instancia, incluir `backend`, `engine/src` y este directorio en `PYTHONPATH` y ejecutar `python backend/manage.py test retencion_qa.RetentionPermissionsQA.test_permissions_survive_retention --noinput --verbosity 2`. [Caso de prueba](retencion_qa.py) · [Recibo](retencion-resultado.txt).
