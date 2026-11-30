# Demostración académica de Operix

Esta demostración genera un evento de **permanencia en zona** con una simulación incluida en Operix. El registro indica que se cumplió una condición configurada y queda disponible para revisión humana.

## Preparar el escenario

1. Abre [Operix](http://127.0.0.1:13000) con una cuenta con acceso a Análisis.
2. En **Análisis → Simulaciones de prueba**, selecciona el **Perfil C · Recogida de cajas**. Confirma que el video es `warehouse_box_pickup.mp4`. Este perfil usa **LEGACY_DUAL**.
3. Abre **Zonas, calibración y reglas → Zonas → Añadir otra zona**. Escribe **Pasillo de validación académica** en Nombre. Mantén **Observación** como finalidad y la zona habilitada.
4. Con el video en **0:00**, pulsa **Capturar fotograma de referencia**. Dibuja los cuatro vértices del trapecio sobre el pasillo entre las estanterías, en el siguiente orden.

   | Vértice | Desde la izquierda | Desde arriba |
   | --- | ---: | ---: |
   | Superior izquierdo | 20 % | 37 % |
   | Superior derecho | 62 % | 37 % |
   | Inferior derecho | 95 % | 94 % |
   | Inferior izquierdo | 6 % | 94 % |

   Aplica las proporciones a la imagen capturada. Pulsa directamente sobre ella y comprueba que aparezca **4 vértices · Polígono válido**.

   ![Zona Pasillo de validación académica dibujada sobre el primer fotograma](demostracion/zona.jpg)

5. Pulsa **Guardar zona y continuar**. En **Calibración**, puedes pulsar **Capturar imagen y detectar ArUco** para comprobar que la simulación carece de las referencias requeridas. Pulsa **Continuar con distancias normalizadas**. La regla de esta demostración usa tiempo en segundos y pertenencia a una zona, así que prescinde de la distancia entre objetos.

## Crear y ejecutar la regla

1. En **Reglas**, pulsa **Crear regla** y configura estos campos.

   | Campo | Valor |
   | --- | --- |
   | Nombre de la regla | Permanencia en zona — Demostración académica |
   | ¿Qué quieres supervisar? | Permanencia en una zona |
   | Objeto | Persona |
   | Zona | Pasillo de validación académica |
   | Duración mínima (s) | 2 |

2. Pulsa **Guardar regla**. Si ya hay otra regla activa para esta simulación, puedes abrirla y desmarcar **Configuración avanzada → Habilitada** para aislar la demostración. Aplica ese cambio únicamente a la configuración que estás preparando.
3. Pulsa **Revisar configuración → Guardar configuración**. Cierra **Zonas, calibración y reglas** y pulsa **Iniciar análisis**. El reproductor muestra una vista previa muestreada durante el procesamiento y el MP4 anotado al terminar.
4. La prueba en Edge generó un evento en el **fotograma 60, a los 2,000 s del video**, después de observar a una persona en la zona durante 2 s. El punto exacto puede variar con el trazo de la zona y las observaciones del detector. Los 2 s son el valor de este ejemplo.

## Mostrar el evento

- Abre **Consultar histórico** desde el resultado o ve a **Eventos**. Filtra por **Permanencia en zona** y **Demo declarada**. Busca la fila reciente de **Pasillo de validación académica** y abre su expediente.
- En el expediente, abre **Fotograma** y **Clip**. En **Contexto del evento**, comprueba la zona, el nombre y versión de la regla y el parámetro de 2 s.

  ![Expediente de permanencia a los dos segundos de la simulación](demostracion/expediente.jpg)

- En **Resumen**, la actividad reciente muestra el evento y enlaza a su expediente. En **Indicadores**, filtra por el mes UTC de la ejecución, **Demo declarada** y **Permanencia en zona**. **Eventos por tipo** conserva la agrupación por condición. **Recurrencia por zona** y **Reglas con eventos** permiten abrir el historial filtrado por la zona o por la regla.
- Para repetir el recorrido, vuelve al resultado y pulsa **Volver a analizar**. Puedes editar la duración desde la regla guardada y guardar una nueva revisión antes de repetir.

## Recorrido para revisión profesional

1. **Archivo personalizado.** En **Análisis → Cambiar fuente**, elige la copia preparada de la grabación pública `7_te6` de [Önal y Dandıl](https://data.mendeley.com/datasets/xjmtb22pff/1). Espera **Video listo para analizar**. El botón de inicio se habilita al aplicar una zona válida.
2. **Zona y permanencia.** En **Zonas, calibración y reglas → Zonas**, edita la primera zona. Captura el fotograma inicial y marca un rectángulo con vértices `(4 %, 5 %)`, `(96 %, 5 %)`, `(96 %, 95 %)` y `(4 %, 95 %)`, medidos desde el borde superior izquierdo de la imagen. Guarda la zona y, en **Reglas**, selecciona **Permanencia en una zona**, el objeto **Persona** y duración de **2 s**.
3. **Proximidad.** Crea otra regla de **Proximidad entre persona y montacargas**, usa la misma zona y elige **Distancia normalizada en la imagen**, máximo **0,22** y duración **0,4 s**. Conserva la condición independiente del movimiento. En **Revisar configuración → Guardar configuración**, confirma el resumen y ejecuta el video. La unidad `norm.` expresa separación en la imagen, y los parámetros pertenecen al escenario de demostración.
4. **RTSP.** Con una cuenta administradora, abre **Gestión → Control de cámaras** y habilita el laboratorio. En **Monitoreo**, abre la Cámara 01. La lista comprobada reproduce W026 C02 y aplica proximidad con máximo **0,22 norm.** y duración **0,6 s**. Espera una observación sincronizada y usa la capa **Distancias**. La vista puede tardar en recuperar el video entre repeticiones cortas.
5. **Revisión.** En **Eventos** filtra **Carga manual** o **Cámara de laboratorio** según el recorrido. Abre el expediente para revisar la regla, duración, observaciones, fotograma y clip. En **Indicadores** conserva el mismo período y procedencia para contrastar el total.

El ensayo del 30 de noviembre de 2026 procesó 301 fotogramas del archivo personalizado con UNIFIED V7 en CUDA. Generó un evento de permanencia y cuatro de proximidad, cada uno con PNG y clip. El recorrido RTSP se comprobó por separado en la instancia principal con la Cámara 01.

La prueba usa material público o sintético. Un evento indica que Operix observó una condición configurada. La interpretación del contexto queda a cargo de quien revisa el expediente. Si la conexión remota falla, presenta el sitio desde el PC por loopback o reproduce las grabaciones, el video anotado y los clips exportados en la carpeta local de contingencia.
