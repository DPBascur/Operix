# Avisos factuales de terceros

Este documento identifica materiales y dependencias usados por el prototipo;
**no emite conclusiones jurídicas**. El código fuente propio de Operix académico
se distribuye bajo [AGPL-3.0-or-later](LICENSE); ello no relicencia los
materiales de terceros descritos aquí.

## Material visual de la demostración actual

| Material | Fuente y licencia | Modificaciones |
| --- | --- | --- |
| [Análisis de archivo](assets/demo/current/analisis-extracto.webp), captura de Análisis y fotogramas industriales de expedientes | Oğuzhan Önal y Emre Dandıl (2024), *Video Dataset for Safe and Unsafe Behaviours*, Mendeley Data V1, DOI `10.17632/xjmtb22pff.1`, [ficha original](https://data.mendeley.com/datasets/xjmtb22pff/1?download=1), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). El extracto usa `7_te6`. | Operix añade cajas, zonas y mediciones. Para el README se recortó el tiempo del extracto, se redujeron tamaño y cadencia, y se exportó a WebP sin audio. |
| [Evidencia RTSP](assets/demo/current/rtsp-extracto.webp) y grabaciones NVIDIA visibles en Monitoreo | NVIDIA, [PhysicalAI SmartSpaces](https://huggingface.co/datasets/nvidia/PhysicalAI-SmartSpaces), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). El extracto usa Warehouse 026, Camera 0002, reproducida por RTSP en el laboratorio. | Operix añadió las anotaciones y seleccionó la ventana del evento. Para el README se redujeron tamaño y cadencia, y se exportó a WebP sin audio. |
| [Zona de Simulación C](docs/demostracion/zona.jpg) y demás capturas del recorrido sintético | NVIDIA PhysicalAI WorldModel Synthetic Warehouse Operations Scenes, [OpenMDW-1.1 y avisos de origen](third_party/nvidia-warehouse-dataset/NOTICE.md). | Capturas de la interfaz y anotaciones de Operix sobre material sintético. |

Las capturas de la interfaz reflejan ejecuciones de demostración. Los nombres de cuenta se ocultaron en las capturas revisadas. Cuando aparecen grabaciones de Önal y Dandıl en el resumen o mosaico, se aplica la atribución de la primera fila.

## Videos sintéticos NVIDIA

Los dos clips de entrada y el material visual subyacente de la salida anotada
en [`assets/demo/`](assets/demo/README.md) proceden de **NVIDIA PhysicalAI
WorldModel Synthetic Warehouse Operations Scenes**, revisión
`d5b88d3abcf659f304a107f4336b71b4e2159133`. El proveedor identifica la
licencia **OpenMDW-1.1**. El [NOTICE](third_party/nvidia-warehouse-dataset/NOTICE.md)
incluye los tres archivos, origen, hashes y enlaces al
[dataset](https://huggingface.co/datasets/nvidia/PhysicalAI-WorldModel-Synthetic-Warehouse-Operations-Scenes)
y al [texto de licencia](https://openmdw.ai/license/1-1/). Operix no reclama
titularidad sobre las imágenes originales; la salida anotada añade únicamente
superposiciones técnicas al clip NVIDIA.

Los tres MP4 conservan los términos **OpenMDW-1.1** y los avisos de origen
aplicables; no se relicencian bajo AGPL-3.0-or-later.

## Ultralytics y pesos YOLO11

El Motor declara la dependencia `ultralytics` en
[`engine/pyproject.toml`](engine/pyproject.toml) y fija la versión validada
**8.4.146** en el [lock Windows/CUDA](engine/requirements.windows-cu130.lock.txt)
empleado en las evidencias experimentales. Una instalación genérica no fijada
puede resolver otra versión compatible; la prueba limpia en CPU resolvió
**8.4.166** y aprobó 126 pruebas, con 2 omisiones opcionales. Este resultado
no altera las evidencias históricas del entorno Windows/CUDA.

La biblioteca se instala como dependencia: **no está vendorizada** aquí.
La distribución utilizada declara **AGPL-3.0**. Operix utiliza `YOLO` desde
`ultralytics` y `BYTETracker` desde
`ultralytics.trackers.byte_tracker.BYTETracker`; no utiliza como dependencia
directa el repositorio independiente de ByteTrack publicado bajo MIT.
Ultralytics [documenta su licencia AGPL-3.0 y opción Enterprise](https://docs.ultralytics.com/help/contributing/).
La línea base experimental usó los pesos oficiales `yolo11n.pt` para detección
COCO. Los pesos **no están redistribuidos** en este repositorio. La
[evidencia OP-34](engine/evidence/OP-34-yolo11-detection.md) registra su SHA-256
y la [documentación oficial de YOLO11](https://docs.ultralytics.com/models/yolo11/)
describe el modelo y las licencias de los modelos/pesos. El Motor requiere una
copia local de los pesos y no los incluye en Git.

## Dependencias adicionales

El entorno Windows/CUDA validado fija `ultralytics-thop==2.1.6` en el
[lock](engine/requirements.windows-cu130.lock.txt). Su distribución instalada
declara **AGPL-3.0**; se instala como paquete externo, no como código
vendorizado de Operix. Las demás dependencias se instalan externamente según
el [proyecto Python](engine/pyproject.toml) y el lock; sus licencias no se
sustituyen por la licencia del código propio de Operix.

## Escena 3D de «Cómo funciona Operix»

La bodega, las estanterías, la persona, el montacargas y la cámara son modelos
originales de Operix. Se distribuyen junto con su fuente de generación
[`build_warehouse.py`](frontend/tools/build_warehouse.py) y el GLB de la
aplicación bajo la licencia del repositorio. Blender se usa como herramienta
de autoría y exportación. El visor servido por Operix no incluye Blender.

El visor utiliza [React Three Fiber](https://github.com/pmndrs/react-three-fiber/blob/master/LICENSE)
9.8.0, [Three.js](https://github.com/mrdoob/three.js/blob/dev/LICENSE) 0.183.2
y el decodificador [meshoptimizer](https://github.com/zeux/meshoptimizer/blob/master/LICENSE)
1.0 distribuido por Three.js. Los tres usan MIT.

- Copyright (c) 2019-2025 Poimandres
- Copyright © 2010-2026 three.js authors
- Copyright (C) 2016-2025 Arseny Kapoulkine

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

## Reproductor de cámaras

El reproductor web utiliza [hls.js](https://github.com/video-dev/hls.js)
1.7.4, Copyright (c) 2017 Dailymotion, bajo Apache-2.0. La imagen del
Frontend conserva el aviso de la distribución en `/licenses/hls.js.txt` y la
[licencia Apache 2.0](frontend/public/licenses/Apache-2.0.txt).

El lector opcional de marcas RTSP usa [PyAV 19.0.2](https://pypi.org/project/av/19.0.2/),
BSD-3-Clause, instalado como wheel externo. Su distribución incluye las
bibliotecas FFmpeg y los avisos de los componentes de la distribución.
