# Validación funcional del candidato

| Área | Comprobación y resultado |
| --- | --- |
| Infraestructura | PostgreSQL y MediaMTX saludables en Docker Desktop. Migraciones al día. 13000 respondió desde loopback y por la dirección Tailscale del equipo en la comprobación de Windows. |
| Fuentes | Edge con cuatro pruebas específicas verificó carga bajo demanda, catálogo sin video activo, playlist persistida y recuperación de solicitudes. Los archivos de los seis perfiles admitieron rangos autenticados HTTP 206. |
| Análisis | Seis fuentes disponibles en 13000 y reprocesadas con detectores reales en Docker QA. Simulación A: 277 cuadros, B: 300 y C: 418 con LEGACY_DUAL. Grabaciones reales A: 301, B: 167 y C: 900 con V7. En QA persistieron diez eventos con PNG y clip y cero fallos de persistencia. El perfil real C termina sin evento y muestra una detección de equipo en el último cuadro. [Resultados por perfil](tablas/seis-perfiles-qa.csv). |
| Demostración C | Se repitió el recorrido en Edge sobre Docker QA del corte actual. Se dibujaron cuatro vértices, se guardó la zona y se avanzó a calibración. La regla de permanencia de 2 s con geometría normalizada produjo su expediente con PNG y clip. La repetición con 2,2 s creó otra versión y actualizó Indicadores sin recargar. [Resultado final](resultados/demostracion-final.json) · [Recorrido exacto](../demostracion-academica.md). |
| Calibración | Comprobación anterior en Edge del dibujo y guardado de puntos en fuente real, más ausencia de ArUco en la simulación y prueba automatizada de homografía en plano sintético. Error máximo en los escenarios sintéticos de la suite 0,001862 m. El número describe un ensayo geométrico con contactos controlados. |
| Eventos | Embonor conservado; PNG 200 y clip 206 para sesión autorizada. Sin sesión, API de historial, indicadores, reglas, análisis, LL-HLS, observaciones y medios respondió 401. Se verificaron hashes del corte restaurado. |
| Roles | Pruebas de Django y Edge distinguieron administrador, responsable de seguridad y visualizador. Pruebas de permisos, cookies, cierre de sesión y acceso directo forman parte de [seguridad](10-seguridad-y-persistencia.md). |

Los casos E03–E07 han sido contrastados por separado con muestras reales, replay o fixtures. Las expectativas del protocolo no se convierten automáticamente en observaciones de campo. La ausencia de evento requiere comprobar si los objetos estuvieron observados durante la ventana.

## Candidato congelado del 30 de noviembre

- **Archivo real en Edge y Docker QA.** El clip autorizado `7_te6` procesó 301 fotogramas con UNIFIED V7 en ONNX Runtime CUDA. La zona dibujada, la permanencia de 2 s y la proximidad de 0,22 norm. durante 0,4 s produjeron un expediente de permanencia y cuatro de proximidad. Los cinco tuvieron PNG y clip. [Recorrido y valores exactos](../demostracion-academica.md#recorrido-para-revisión-profesional).
- **RTSP en la instancia local.** LL-HLS y observaciones de Cámara 01 en Edge, expediente nuevo de proximidad, PNG y clip protegidos. El laboratorio quedó en espera tras el ensayo. La comprobación funcional incluyó expedientes con solo PNG, solo clip y sin medios, además de la navegación desde el historial. [Integridad del corte](10-seguridad-y-persistencia.md).
- **Motor.** En Windows se descubrieron 616 pruebas, 613 aprobadas y tres omitidas. La comprobación de permisos y limpieza de socket POSIX pasó por separado en Docker Linux. Permanecen pendientes los casos optativos que requieren YOLO11 y las muestras OP-18 de detección y OP-35 de tracking.
- **Backend.** En PostgreSQL de QA, 262 casos ejecutados y aprobados. Django reportó una omisión de la clase `MotorPersistenceIntegrationTests`, que contiene cuatro casos. Los cuatro pasaron al indicar el intérprete Linux mediante `OPERIX_TEST_ENGINE_PYTHON`. La comprobación total fue de 266 casos en dos corridas.
- **Frontend.** Se mantuvieron 118 pruebas aprobadas y las comprobaciones de lint, TypeScript, build y Edge del corte web anterior. El ajuste de cuota no cambió el código del Frontend.

## Regresión del corte del 29 de noviembre

- Motor en Windows. 615 descubiertas, 612 aprobadas, tres omitidas. Dos integraciones precisan muestras/pesos explícitos, y una necesita socket POSIX.
- Backend Django con PostgreSQL de QA. La primera corrida heredó valores de perfiles industriales y reloj de emisión. La regresión se repitió con el entorno base de los fixtures y reportó 262 casos ejecutados sin fallos y la omisión de la clase de integración Motor–Backend. La clase se ejecutó por separado el 30 de noviembre.
- Frontend. 118 aprobadas. Lint, TypeScript y build Docker completos; el build con caché reprodujo la configuración de imagen desplegada.
- Edge. Cinco pruebas aprobadas al reunir el grupo de cámaras 4/4 y el recorrido largo 1/1. El último recorrido detectó expectativas antiguas sobre la vista previa en Fuentes y la página de entrada del visualizador. El commit `4f3b67b` alinea el fixture y comprueba carga bajo demanda, redirección a Monitoreo, catálogo autorizado y bloqueo de análisis. El recorrido incluyó progreso, cancelación, recuperación, filtros, expediente y 36 combinaciones de ruta, viewport y tema sobre fixtures.

Para el filtro de permanencia de demo entre 13 y 17 de noviembre UTC, los tres conteos dieron 13. [Consulta conciliada entre PostgreSQL, historial e indicadores](resultados/conciliacion-indicadores.json) · [Status HTTP de los seis perfiles y de recursos protegidos](resultados/acceso-perfiles.json) · [ArUco y homografía sintética](resultados/geometria-arUco-sintetica.json).

QA alcanzó el límite de sesiones temporales después de procesar los seis perfiles. Se cerraron dos sesiones completadas identificadas por el run de esta prueba para repetir Simulación C. Los expedientes persistidos se conservaron en QA y la instancia principal siguió sin cambios de datos ni configuración.

## Reproducir las suites

Desde la raíz del repositorio, con los entornos fijados por las guías de instalación:

```powershell
$env:PYTHONPATH = (Resolve-Path engine/src).Path
& engine/.venv/Scripts/python.exe -m unittest discover -s engine/tests -v
docker exec -e OPERIX_DETECTOR_PROFILE=legacy-dual -e OPERIX_RTSP_LAB_REUSE_WORKER=0 -e OPERIX_CAMERA_LAB_THIRD_SLOT=0 -e OPERIX_INDUSTRIAL_DEMO_DIR= -e OPERIX_CAMERA_LAB_FRAME_CLOCK=0 operix-qualification-qa-backend-1 python manage.py test --noinput
```

Desde `frontend/`, ejecutar `pnpm test`, `pnpm lint`, `pnpm typecheck` y `pnpm build`. Para la suite Edge, utilizar el [procedimiento con API fixture](../../frontend/README.md#regresión-de-navegador-con-fixture) en dos puertos libres de loopback. Las comprobaciones con modelos reales deben ejecutarse en QA y el corte de rendimiento en las tres cámaras existentes, conservando sus listas.
