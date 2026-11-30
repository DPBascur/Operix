# Operix

## Plataforma

Aplicación web para revisión preventiva de video industrial.

## Usuarios

El administrador gestiona cuentas y cámaras, además de operar el análisis. El responsable de seguridad configura reglas, analiza fuentes y revisa expedientes. El visualizador consulta cámaras y grabaciones autorizadas e indicadores compartidos. Django aplica los permisos de cada rol. [Matriz operativa](docs/cierre-academico/10-seguridad-y-persistencia.md).

## Propósito

Convertir observaciones de video y reglas explícitas en antecedentes revisables. La percepción estima qué objetos se observaron y cómo variaron en el tiempo. Las reglas evalúan la condición configurada. Un evento requiere interpretación humana y sus identificadores de seguimiento son temporales.

## Alcance del candidato

- Análisis de archivo y monitoreo RTSP con LL-HLS en el laboratorio. El sistema conserva configuración espacial y reglas por ejecución.
- Inicio y cierre de sesión respaldados por el servidor. Los expedientes, sus archivos y las señales requieren autorización. La identidad interna del Motor es independiente de la sesión del usuario.
- Historial, evidencia e indicadores basados en registros persistidos. Un expediente puede conservar su trazabilidad con evidencia parcial o ausente.
- Resultados obtenidos en escenarios controlados. La calidad depende de la visibilidad y la calibración vigente. La revisión profesional y la validación en terreno siguen pendientes.

## Interfaz

La navegación identifica el origen de los datos, la unidad de medida y las condiciones evaluadas. Las vistas de trabajo priorizan el video, la configuración efectiva y la evidencia. [Diseño visual](DESIGN.md).

[Trazabilidad de requisitos](docs/cierre-academico/02-cumplimiento-objetivos.md) · [Pruebas y escenarios](docs/cierre-academico/06-resultados-funcionales.md) · [Limitaciones](docs/cierre-academico/14-limitaciones-y-trabajo-futuro.md).
