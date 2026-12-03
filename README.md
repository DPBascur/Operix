# Operix

**Análisis preventivo de video industrial para revisión humana.** Operix ayuda a revisar interacciones entre personas, montacargas y zonas de trabajo sin tener que recorrer manualmente toda una grabación. Es un prototipo de Trabajo de Título de Ingeniería Civil en Informática de la Universidad Católica de Temuco.

La **percepción** detecta objetos, los sigue y obtiene observaciones de posición, movimiento y tiempo. La **regla operacional** evalúa esas observaciones contra una condición configurada, como proximidad o permanencia. Si se satisface la condición, Operix registra un evento con su contexto y la evidencia disponible. La interpretación de lo ocurrido corresponde a quien revisa el expediente.

![Resumen operativo de Operix con eventos persistidos y filtros de procedencia](assets/demo/current/dashboard.jpg)

## Demostraciones

| Recorrido | Qué muestra |
| --- | --- |
| **Análisis de archivo** | Selección de grabación o carga manual, zona y regla, vista previa durante el procesamiento y MP4 anotado al completar. [Recorrido reproducible](docs/demostracion-academica.md). |
| **Monitoreo RTSP** | Reproducción de grabaciones autorizadas como cámaras de laboratorio, observaciones sincronizadas con LL-HLS y consulta de un evento con PNG y clip. [Preparación del laboratorio](deployment/rtsp-lab/README.md#recorrido-de-demostración). |

<details>
<summary>Ver extracto de análisis de archivo · grabación real de Önal y Dandıl</summary>

![Extracto anotado de una grabación industrial con una persona, un montacargas y una distancia en unidades normalizadas](assets/demo/current/analisis-extracto.webp)

Salida del análisis de `7_te6`. El azul delimita la zona y la distancia `norm.` se calcula en coordenadas de imagen. [Önal y Dandıl, Mendeley Data V1, CC BY 4.0](https://data.mendeley.com/datasets/xjmtb22pff/1?download=1).

</details>

<details>
<summary>Ver extracto de evidencia RTSP · grabación de laboratorio de NVIDIA SmartSpaces</summary>

![Clip del expediente generado en el laboratorio RTSP con una zona de acceso y una pareja persona-montacargas observada](assets/demo/current/rtsp-extracto.webp)

Extracto del clip de un evento de Cámara 01, emitida en el laboratorio a partir de Warehouse 026, cámara 0002. [NVIDIA PhysicalAI SmartSpaces, CC BY 4.0](https://huggingface.co/datasets/nvidia/PhysicalAI-SmartSpaces).

</details>

<details>
<summary>Ver capturas de Análisis, Monitoreo, zonas, reglas, expediente e indicadores</summary>

**Análisis de grabación real**

![Selector de perfiles y resultado anotado con cajas y distancia normalizada](assets/demo/current/analisis.jpg)

**Monitoreo de laboratorio**

![Mosaico de tres emisiones de laboratorio con capas de detección y distancia](assets/demo/current/monitoreo.jpg)

**Zona de Simulación C y configuración de reglas**

![Editor de una zona dibujada sobre un fotograma sintético](docs/demostracion/zona.jpg)
![Editor de plantillas de reglas operacionales](docs/cierre-academico/capturas/07-reglas.jpg)

**Expediente e indicadores**

![Expediente de ingreso a zona con fotograma anotado y pestaña de clip](assets/demo/current/expediente.jpg)
![Indicadores con filtros, frecuencia y recurrencia basados en registros](docs/cierre-academico/capturas/08-indicadores.jpg)

</details>

Las capturas proceden de Edge en la instancia local o QA. Los conteos corresponden al corte de cada captura. Las grabaciones de las simulaciones A/B/C son sintéticas; las grabaciones industriales del catálogo tienen procedencia independiente. [Créditos y modificaciones del material visual](THIRD_PARTY_NOTICES.md#material-visual-de-la-demostración-actual).

## Qué incluye

- **Detección y seguimiento** de personas y equipos con identificadores temporales por ejecución. Variables de posición, duración, movimiento y distancia. El asistente admite referencias manuales y ArUco para calibrar un plano del suelo.
- **Zonas y reglas versionadas** por fuente, para permanencia, proximidad, ingreso observado y coexistencia. El evento conserva la configuración efectiva y observaciones de su ejecución.
- **Expedientes** con PNG y clip cuando están disponibles. El historial paginado y los indicadores se consultan en PostgreSQL y pueden filtrarse por período, tipo y procedencia.
- **Fuentes, cámaras y acceso** con catálogo autorizado, playlists de laboratorio y sesiones de usuario. Django aplica permisos de administrador, responsable de seguridad y visualizador. [Permisos y recuperación](docs/cierre-academico/10-seguridad-y-persistencia.md).

## Arquitectura implementada

| Componente | Papel |
| --- | --- |
| **Next.js, React, TypeScript** | Interfaz, reproductor y proxy de mismo origen para API y medios protegidos. |
| **Django REST y PostgreSQL** | Identidad, permisos, sesiones, configuración y eventos. Los PNG y clips se guardan en un volumen privado. |
| **Motor Python, OpenCV, ByteTrack** | Decodifica, ejecuta inferencia y tracking, evalúa geometría y reglas, y publica los eventos. El candidato usa **UNIFIED V7 con ONNX Runtime CUDA** para grabaciones reales y RTSP, y **LEGACY_DUAL con PyTorch** para simulaciones. |
| **FFmpeg y MediaMTX** | Emiten videos del catálogo por RTSP y distribuyen LL-HLS. El navegador alinea las observaciones del Motor con la emisión y el fotograma presentado. |

[Arquitectura implementada y diagramas](docs/cierre-academico/03-arquitectura-final.md) · [Arquitectura conceptual y ADR históricos](docs/architecture/README.md).

## Instalar y ejecutar

El estado funcional de referencia es [`ef281a3`](https://github.com/DPBascur/Operix/commit/ef281a32c7fbc9c4379a19e5ed8adc0165b08b7d). Para una instalación nueva, usa Docker con Compose. En Windows, la ruta validada con GPU usa Docker Desktop, WSL2 y un controlador NVIDIA compatible con CUDA 13. La RTX 3070 de 8 GiB y el Ryzen 5 5500 son el equipo medido.

```powershell
git clone https://github.com/DPBascur/Operix.git
cd Operix
git switch dev
Copy-Item .env.docker.example .env
# Editar .env con una contraseña de PostgreSQL y una DJANGO_SECRET_KEY propias.
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec backend python manage.py createsuperuser
```

Abre [Operix local](http://127.0.0.1:13000) e inicia sesión. El Compose base permite verificar infraestructura y acceso sin reservar GPU. Para ejecutar análisis desde la web se requiere la sobrecapa GPU y los pesos autorizados fuera de Git. LEGACY_DUAL necesita los checkpoints PERSON y FORKLIFT; V7 requiere además su conjunto de artefactos ONNX verificados. Se montan en solo lectura.

- [Docker, GPU, pesos y comprobaciones](deployment/docker/README.md).
- [RTSP, catálogo, sobrecapas y retorno a LEGACY_DUAL](deployment/rtsp-lab/README.md).
- [Ejecución nativa del Motor](engine/README.md#entorno-local), [Backend](backend/README.md#requisitos-y-configuración) y [Frontend](frontend/README.md#instalación-y-ejecución).

PostgreSQL, los medios y las configuraciones persistentes se respaldan juntos. Las sesiones de análisis de archivo son temporales. Conserva los volúmenes de una instalación existente. El acceso remoto de demostración usa una red privada y el mismo origen web, con autenticación y permisos; PostgreSQL y MediaMTX quedan fuera de la exposición remota. [Despliegue y seguridad](deployment/docker/README.md).

## Evidencia y límites del candidato

| Tipo de validación | Resultado |
| --- | --- |
| **Funcional** | Cierre del 3 de diciembre en QA nativo: Motor **614 aprobadas y 3 omitidas**, Backend **267/267** con PostgreSQL, Frontend **118/118** y navegador con fixture **5/5**. Pasaron lint, TypeScript y build. Las omisiones del Motor corresponden a dos muestras optativas y una prueba POSIX. [Pruebas y reproducción](engine/evidence/ETAPA4-FINAL-VALIDATION.md#regresión-y-evidencia-reproducible). |
| **CUDA y persistencia** | Archivo autorizado: **301 fotogramas y 9 expedientes con PNG y clip** en QA nativo el 3 de diciembre. El Backend recuperó los expedientes tras un corte. La sesión de análisis interrumpida devolvió 404. [Archivo y recuperación](engine/evidence/ETAPA4-FINAL-VALIDATION.md#recorridos-reales-y-recuperación) · [Respaldo histórico](docs/cierre-academico/10-seguridad-y-persistencia.md). |
| **Rendimiento de laboratorio** | Corrida de 30 min, tres fuentes grabadas de 540p a 15 FPS. Medianas de análisis activo **12 / 12 / 10,2 FPS** por cámara. El p95 local típico fue **53,27 / 51,69 / 47,37 ms**, de llegada al worker a resultado. La presentación LL-HLS, los descartes y las transiciones se midieron por separado. [Método y resultados](docs/cierre-academico/09-resultados-rendimiento.md). |
| **Percepción y validación contextual** | La detección depende de la escala, el encuadre y la oclusión. Se conocen omisiones y falsos positivos sobre maquinaria fija; PALLET_JACK es experimental. La revisión del **1 de diciembre de 2026** fue favorable al prototipo demostrado. La validación en terreno y la aprobación de umbrales siguen pendientes. [Revisión profesional](docs/cierre-academico/13-validacion-profesional-pendiente.md) · [Evaluación por muestra](docs/cierre-academico/07-resultados-reconocimiento.md). |

`norm.` representa distancia de imagen. Los metros aproximados requieren una calibración física válida. Las cajas interpoladas sirven para visualización; las reglas usan observaciones del Motor. Los indicadores cuentan condiciones registradas. Los resultados de laboratorio tienen el alcance del equipo, la configuración y las fuentes ensayadas.

## Documentación y licencias

[Producto](PRODUCT.md) · [Diseño](DESIGN.md) · [Notas de versión](RELEASE_NOTES.md) · [Cierre académico](docs/cierre-academico/00-indice-evidencias.md) · [Evidencia técnica e hitos](engine/evidence/README.md) · [PoC v0.1.0](assets/demo/README.md).

Código de Operix bajo **AGPL-3.0-or-later**. Los materiales de terceros mantienen sus licencias: **CC BY 4.0** para los dos extractos actuales y **OpenMDW-1.1** para el material sintético NVIDIA del PoC. [Licencia](LICENSE) · [Atribuciones](THIRD_PARTY_NOTICES.md) · [Aviso del material sintético](third_party/nvidia-warehouse-dataset/NOTICE.md).

**El candidato de cierre sigue en `dev`.** La promoción a `main` y la release final requieren autorización expresa. [Cierre técnico y conciliación](engine/evidence/ETAPA4-FINAL-VALIDATION.md).
