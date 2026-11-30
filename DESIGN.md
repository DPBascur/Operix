---
name: Operix
description: Espacio de revisión preventiva, industrial y analítico
colors:
  primary: "#3767e8"
  primary-dark-theme: "#2f6fdc"
  surface: "#ffffff"
  background: "#f7f8fa"
  foreground: "#17191d"
  sidebar: "#171b21"
  background-dark-theme: "#050607"
  background-secondary-dark-theme: "#0a0c0e"
  sidebar-dark-theme: "#0d0f12"
  surface-dark-theme: "#111418"
  surface-muted-dark-theme: "#171b20"
  foreground-dark-theme: "#f3f5f7"
  border: "#dde1e6"
  analysis-teal: "#2fd1c8"
typography:
  headline:
    fontFamily: "Segoe UI Variable, Segoe UI, system-ui, sans-serif"
    fontSize: "clamp(1.65rem, 2.7vw, 2.25rem)"
    fontWeight: 650
    lineHeight: 1.2
    letterSpacing: "-0.03em"
  body:
    fontFamily: "Segoe UI Variable, Segoe UI, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.6
rounded:
  button: "pill light / pill dark"
  panel: "8px dark / 1rem light"
  pill: "999px"
spacing:
  compact: "0.5rem"
  control: "1rem"
  panel: "1.5rem"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.surface}"
    rounded: "{rounded.button}"
    padding: "0.65rem 1rem"
  panel:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.panel}"
    padding: "{spacing.panel}"
---

# Design System: Operix

## Overview

La interfaz usa la identidad azul y grafito de Operix. La historia 3D del acceso ilustra el pipeline; las pantallas de trabajo priorizan la legibilidad del video, los formularios y la evidencia. Los [estilos base](frontend/src/app/globals.css) y los estilos de cada vista reflejan los valores efectivos.

## Colors

El azul identifica acciones, selección y datos destacados; el turquesa permanece vinculado al análisis visual. El modo oscuro usa una escala neutra: fondo `#050607`, shell `#0a0c0e`, sidebar `#0d0f12`, superficie `#111418` y elevación `#171b20`. Divisores `#232830`, texto principal `#f3f5f7` y acento `#3b82f6`. El login comparte esta familia en ambos lados. El botón primario usa texto blanco sobre un azul ligeramente más profundo (`#2f6fdc`) para conservar contraste de lectura; los campos tienen un borde funcional más visible que los divisores pasivos. El estado de conexión muestra texto y símbolo, no solo color.

## Typography

Tipografía de trabajo heredada, sin nuevas fuentes descargadas. Títulos de peso medio/alto, tracking contenido y cifras tabulares en resúmenes. La información de procedencia debe seguir siendo legible; los tamaños auxiliares pequeños de pantallas heredadas no se convierten en un objetivo para nuevas vistas.

## Layout

Desde 1200 px, la sidebar puede pasar de 15 rem a 4,625 rem. Conserva la preferencia y ofrece etiquetas accesibles para los iconos en modo compacto. Por debajo de 1200 px se usa el menú móvil. Las gráficas y controles se reorganizan según el ancho disponible. En Monitoreo se puede pasar del mosaico a una cámara principal o a la pantalla de vigilancia.

## Elevation & Depth

Paneles analíticos abiertos con separadores finos. En dark la navegación mantiene su posición, pero usa una superficie neutra sólida y bordes sutiles; no se apoya en glow, gradientes ni sombras decorativas. El modo claro conserva su tratamiento anterior.

## Shapes

Los botones comparten la silueta de píldora en claro y oscuro mediante `--radius-button`. Su geometría no depende del tema. En dark los inputs y paneles mantienen 8px y el shell conserva un radio moderado; estos componentes no heredan el radio de Button.

## Components

Botones primary, secondary, ghost, outline y destructive; tamaños default, icon y small. Hover, foco, active y disabled distinguibles. Inputs con etiqueta persistente, ayuda y error en el contexto del formulario. Indicador API con estado real de salud, no una declaración de disponibilidad GPU. Gráficas con valores textuales alternativos.

Motion (`motion/react`) se usa en la navegación, los menús y las transiciones de componentes, con soporte para movimiento reducido. Los cambios de color y foco se resuelven con CSS. Los overlays de cámara se sincronizan con el video presentado; las transiciones de interfaz quedan fuera de esa sincronización.

## Do's and Don'ts

- Do conservar procedencia y límites junto a los datos.
- Do mantener cancelación, foco y alternativa de teclado.
- Do separar estados demo de registros reales y errores.
- Don't presentar una cuenta demo como autorización del servidor.
- Don't convertir eventos de reglas en incidentes confirmados.
- Don't cambiar geometría, percepción o reglas para favorecer una composición visual.
