# Estado del candidato académico

Operix integra una web autenticada, análisis de archivos y monitoreo de tres cámaras de laboratorio, con reglas configurables, expedientes, PNG, clips e indicadores de PostgreSQL. El laboratorio reproduce archivos autorizados por RTSP y LL-HLS. La inferencia CUDA ocurre en el equipo de escritorio.

La instancia 13000 volvió a quedar saludable después de iniciar Docker Desktop. El proxy de Tailscale conservaba su asignación en Windows, pero faltaba la escucha. Se verificaron las reglas existentes y se volvió a vincular únicamente la IPv4 privada y el puerto 13000 a loopback. Se comprobó HTTP 200 desde Windows por ambos accesos. Véanse las diferencias entre plataformas en [seguridad](10-seguridad-y-persistencia.md).

En el punto de respaldo PostgreSQL se contaron 4.637 expedientes, 829 PNG y 2.234 clips verificados. Los valores de 863/829/861 pertenecen a un corte anterior. Monitoreo continuo agregó registros después. Una comprobación posterior a la ventana sostenida contó 4.961 expedientes y tres runs activos de cámaras distintas. El expediente reservado de Embonor permanece con su PNG y clip en el respaldo restaurado.

El corte activo tiene listas repetidas con un elemento por cámara. C01 reproduce W026 C02, C02 W027 C05 y C03 Önal 7_tr21. La configuración de demostración cargable descrita en el README es otra preset. Se preservaron las asignaciones del usuario; 7_tr21 conserva su limitación conocida sobre maquinaria fija.

Se congela el alcance funcional. LEGACY_DUAL permanece para las simulaciones A, B y C y como retorno operativo. UNIFIED V7 permanece para grabaciones reales y RTSP. La infraestructura, modelos y controles permanecen como prototipo académico.
