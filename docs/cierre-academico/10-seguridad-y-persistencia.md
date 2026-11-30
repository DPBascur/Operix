# Seguridad, retención y recuperación

| Rol | Acceso |
| --- | --- |
| Administrador | Análisis y revisión, reglas, control de cámaras y cuentas. |
| Responsable de seguridad | Análisis, reglas y revisión de eventos; administración de cuentas y control global del laboratorio restringidos. |
| Visualizador | Cámaras y grabaciones autorizadas e indicadores compartidos. Backend deniega análisis, reglas, observaciones operacionales y expedientes. |

Django verifica sesión y CSRF. Cookies de la instancia HTTP son HttpOnly y SameSite=Lax. La publicación del Motor usa un token interno independiente. No se incluyen sesiones, contraseñas, dumps ni rutas privadas de reproducción en el ZIP.

En Windows, 13000 respondió en loopback y por Tailscale tras volver a vincular el proxy a la interfaz privada. Las reglas de firewall habilitan el equipo autorizado y bloquean otros orígenes en ese puerto. TCP directo a PostgreSQL, MediaMTX y Motor sigue fuera de la exposición. La sesión iniciada desde el Mac se comprobó el 26 de noviembre. Tras la recuperación del 30 de noviembre, las comprobaciones HTTP ejecutadas desde Windows confirmaron login, salud y rechazo del historial sin sesión por la URL privada. Queda pendiente corroborar desde el Mac el acceso en este corte y la reproducción visual.

El respaldo de PostgreSQL se restauró con `pg_restore --exit-on-error` en un contenedor aislado sin red. Contiene eventos, revisiones, playlists, usuarios, grupos y sesiones Django. Se verificó el medio referenciado y se restauró una muestra PNG/clip. El volumen de sesiones de procesamiento activas estaba cambiando durante la captura y no se certificó como punto de recuperación. Tras reiniciar Docker regresaron las tres cámaras gestionadas con ejecuciones nuevas. La reanudación exacta de un análisis offline interrumpido no se da por validada. La deduplicación de candidatos y el registro idempotente están cubiertos por pruebas de Django y del Motor.

## Evidencia histórica y cuota del candidato

En la corrida del 29 de noviembre, el presupuesto de 512 MiB para clips y la cuota de PNG del laboratorio agotaron el margen para medios nuevos. Los workers contabilizaron 241 omisiones por cuota en runs completos. PostgreSQL conservó las condiciones registradas. En el candidato se configuraron **4 GiB para clips compartidos y 4 GiB para PNG RTSP** en la instancia de demostración y se verificaron nuevos expedientes con sus dos medios. Los valores predeterminados siguen limitados. [Ensayo sostenido](09-resultados-rendimiento.md#corrida-final-del-29-de-noviembre) · [Variables de presupuesto](../../deployment/rtsp-lab/README.md#event-limits-and-retention).

El respaldo del 30 de noviembre se restauró en PostgreSQL aislado. Se compararon después los **5.790 expedientes respaldados** y los hashes de sus archivos con la instancia actualizada. Al cierre se contaron **855 expedientes con ambos medios, 1.406 con solo clip, uno con solo PNG y 3.601 sin ambos**. Se encontraron cero PNG referenciados ausentes y cero inconsistencias entre clips y sus metadatos en las rutas esperadas. Los respaldos y manifiestos privados siguen fuera de Git.

En Edge, los expedientes con medios ausentes mostraron el estado de la pestaña sin solicitar un recurso inexistente. Cuando faltan ambos, el mensaje «Falló la preparación de evidencia» es genérico: no distingue cuota, política de generación ni fallo técnico. El inventario acredita la conservación desde el respaldo, y los contadores acreditan una causa para el ensayo registrado. No existe un journal completo para determinar la causa individual de todas las ausencias anteriores.

## Simulación de limpieza del 29 de noviembre

El corte anterior restaurado contiene 4.637 registros (4.580 laboratorio, 50 demo y 7 manuales). De ellos, 3.808 no tenían PNG adjunto. Ningún PNG referenciado faltó. Se verificaron 2.234 clips y quedaron 2.403 sin archivo esperado. Se identificaron cero archivos candidatos a huérfanos según la correspondencia de rutas del corte. En esa fecha, el límite compartido de clips era de 512 MiB.

El cotejo conservó los 863 IDs de referencia, con los mismos 829 PNG y 861 clips. Se verificaron también los 406 IDs del corte anterior. El inventario restaurado encontró cero duplicados por la clave técnica disponible; las condiciones legítimamente repetidas en runs distintos siguen siendo registros distintos. [Inventario sin identificadores personales](resultados/inventario-restaurado.json) · [Desglose por procedencia y tipo](tablas/inventario-procedencias.csv).

Se propone mantener todos los expedientes de demostración y manuales con verificación de procedencia, las referencias académicas y los resultados con evidencia que se seleccionen para revisión. Simular una vista que excluya los 4.580 registros de laboratorio deja 57 y reduciría el total mostrado en 98,8 % respecto del corte. Esto se obtiene con filtro de origen, sin borrar ni presentar ese resultado como mejora del modelo. Candidatos de archivo requieren revisar antes si pertenecen a un ensayo reproducible o a una referencia académica. No hay candidatos autorizados para eliminación en este cierre.

Se identificaron 2.402 expedientes de laboratorio sin ninguno de los dos medios. Son candidatos a revisión de archivo, conservando metadatos y evidencia de campañas. Si exclusivamente ese conjunto quedara fuera de la vista de trabajo, el corte mostraría 2.235 expedientes. La decisión requiere revisión por regla y fuente porque cambia la lectura de los indicadores.

Para cualquier limpieza futura, congelar el corte, restaurar el dump y los medios en QA aislado, ejecutar la selección exacta, cotejar conteos y hashes, preparar la aprobación y conservar el plan de restauración validado. OP-77 permanece parcial hasta acordar política, responsabilidades y plazo de retención.

## Procedimiento de recuperación comprobado

1. Verificar SHA-256 del dump, los archivos de medios, las definiciones Compose y los modelos contra el manifiesto privado.
2. Crear una base desechable con PostgreSQL 17.11 y el rol de restauración correspondiente. Mantenerla dentro de un contenedor sin puertos publicados. Montar el respaldo como solo lectura.
3. Ejecutar `pg_restore --exit-on-error` sobre esa base vacía. Contar eventos, grupos, membresías, revisiones, sesiones y playlists. Comparar los agregados con el inventario del mismo corte.
4. Extraer los medios a un volumen de QA dedicado. Cotejar los PNG con las rutas del dump y los clips con su par evento/run, versión, frame, hashes y tamaño. Validar una muestra por la API protegida.
5. Si se necesita recuperar producción, coordinar la detención de escrituras, conservar el original y validar en QA antes de volver a enlazar volúmenes. El procedimiento de restauración aislada no requiere borrar volúmenes del producto.
