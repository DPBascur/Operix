# Limitaciones para la entrega

1. Reconocimiento. Persisten omisiones de PERSON o FORKLIFT según oclusión, escala, iluminación y vista, y falsos positivos sobre maquinaria fija. PALLET_JACK sigue siendo experimental. No hay suficiente referencia independiente para promover otro detector ni excluir ocupantes.
2. Tracking. Los IDs son temporales y la cobertura cambia por tramos. No se mide exactitud MOT formal. Un salto, una reconexión, una nueva época o una playlist pueden interrumpir la observación.
3. Calibración. OpenCV, ArUco y referencias manuales estiman homografía de suelo. Fuera del plano, con encuadre incompatible, oclusión o referencias insuficientes se suspende la interpretación métrica. El error sintético no cuantifica error físico.
4. Evidencia. La instancia principal tiene cuota saturada. La corrida de 30 minutos registró 246 condiciones y cero evidencias nuevas. La demostración con una nueva evidencia en esa instancia requiere decidir archivado/retención o ajustar un presupuesto autorizado con el original respaldado. Los expedientes y medios previos permanecen disponibles.
5. Recuperación y escala. Los datos persistidos se restauran. La recuperación exacta de un offline activo requiere validación adicional. Tres cámaras de laboratorio no equivalen a capacidad de terreno o a una SLA.
6. Validación profesional. Pendientes la reunión, el contexto de parámetros y la revisión de la presentación final. Los conteos de condiciones no permiten inferir eficacia preventiva ni accidentalidad.
