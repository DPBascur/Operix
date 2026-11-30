# Estado del candidato académico

Operix integra una web autenticada, análisis de archivos y monitoreo de tres cámaras de laboratorio, con reglas configurables, expedientes, PNG, clips e indicadores de PostgreSQL. El laboratorio reproduce archivos autorizados por RTSP y LL-HLS. La inferencia CUDA ocurre en el equipo de escritorio.

La instancia 13000 volvió a quedar saludable después de iniciar Docker Desktop. El proxy de Tailscale conservaba su asignación en Windows, pero faltaba la escucha. Se verificaron las reglas existentes y se volvió a vincular únicamente la IPv4 privada y el puerto 13000 a loopback. Se comprobó HTTP 200 desde Windows por ambos accesos. Véanse las diferencias entre plataformas en [seguridad](10-seguridad-y-persistencia.md).

El corte del 29 de noviembre conservó 4.637 expedientes, 829 PNG y 2.234 clips. El 30 de noviembre, el despliegue de la cuota configurable partió de un respaldo verificado de **5.790 expedientes** y confirmó sus IDs y hashes en la instancia actualizada. Al dejar el laboratorio en espera, la instancia contenía **5.863 expedientes, 856 PNG y 2.261 clips**. Los inventarios anteriores se conservan como cortes separados. [Seguridad, integridad y recuperación](10-seguridad-y-persistencia.md).

El laboratorio quedó deshabilitado, con cero ejecuciones activas y las tres listas guardadas. Las listas de un elemento del ensayo sostenido usaron W026 C02, W027 C05 y Önal 7_tr21. La selección configurable de demostración es independiente de las asignaciones guardadas. En 7_tr21 se observó una detección de montacargas sobre maquinaria fija.

Se congela el alcance funcional. LEGACY_DUAL permanece para las simulaciones A, B y C y como retorno operativo. UNIFIED V7 permanece para grabaciones reales y RTSP. La infraestructura, modelos y controles permanecen como prototipo académico.
