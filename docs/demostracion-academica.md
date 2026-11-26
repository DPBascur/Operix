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
