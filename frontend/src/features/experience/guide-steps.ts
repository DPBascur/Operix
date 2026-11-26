import type { OperixUser } from "@/services/browser-session";

export type GuideKind = "overview" | "analysis";
export type GuideStep = {
  route: string;
  target: string;
  title: string;
  description: string;
  optional?: string;
  matchPrefix?: boolean;
};

const sources: GuideStep = {
  route: "/sources",
  target:
    '.source-card a[href*="profile="], .source-card a[href*="source=manual"]',
  title: "Selecciona una fuente",
  description:
    "Consulta las cámaras configuradas o abre una demo o archivo propio en Análisis. La vista previa de una cámara se solicita cuando la abres.",
};
const monitoring: GuideStep = {
  route: "/monitoring",
  target: 'a[href="/monitoring/display"]',
  title: "Supervisa las señales",
  description: "Monitoreo muestra las cámaras activas. Abre la pantalla de vigilancia en otra pestaña para dejar un mosaico a pantalla completa. Cada tarjeta permanece visible si la señal cambia o se interrumpe.",
};
const analysis: GuideStep = {
  route: "/analysis",
  target:
    'nav[aria-label="Colección de Análisis"]',
  title: "Elige grabaciones o simulaciones",
  description:
    "Elige Grabaciones reales o Simulaciones de prueba y selecciona el perfil A, B o C. Si trabajas con un archivo propio, usa Cambiar fuente.",
};
const events: GuideStep = {
  route: "/events",
  target: ".event-ledger select",
  title: "Revisa los eventos",
  description:
    "Consulta los registros y usa los filtros para acotar la revisión. Abre un evento disponible para continuar en su dossier.",
};
const evidence: GuideStep = {
  route: "/events",
  matchPrefix: true,
  target:
    'figure[aria-labelledby="evidence-title"] a, figure[aria-labelledby="evidence-title"] video, .event-ledger a[href^="/events/"]',
  title: "Abre la evidencia",
  description:
    "El dossier reúne PNG, clip cuando existe, regla y contexto. Un evento indica una condición configurada satisfecha y requiere revisión humana.",
  optional:
    "Abre un evento del historial para ver su evidencia. Si todavía no hay registros, puedes terminar la guía.",
};

const calibration: GuideStep = {
  route: "/analysis",
  target: '[data-guide="calibration"]',
  title: "Decide si necesitas calibración",
  description:
    "Captura el fotograma para buscar ArUco. Sin marcadores, marca sobre la imagen un rectángulo medido en Calibración asistida o manual. Si no conoces medidas físicas, continúa con distancia normalizada.",
  optional:
    "Abre Zonas, calibración y reglas para localizar Calibración del suelo.",
};

export function guideSteps(
  kind: GuideKind,
  role: OperixUser["role"],
): GuideStep[] {
  if (role === "viewer") {
    return [
      monitoring,
      {
        route: "/sources",
        target: ".source-card video[controls], #laboratorio-camaras a[href='/monitoring']",
        title: "Reproduce fuentes autorizadas",
        description: "En Fuentes puedes reproducir las grabaciones disponibles y consultar el estado de las cámaras. Selecciona Centro de monitoreo para ver las señales en vivo.",
      },
      {
        route: "/indicators",
        target: "#shared-indicator-month",
        title: "Consulta indicadores",
        description:
          "Elige un mes para ver el total y la distribución de los eventos compartidos.",
      },
      {
        route: "/account",
        target: "#current",
        title: "Cuenta y seguridad",
        description: "Consulta tu rol o cambia tu contraseña.",
      },
    ];
  }
  if (kind === "overview") {
    return [
      {
        route: "/",
        target: 'main a[href^="/indicators"]',
        title: "Resumen de Operix",
        description:
          "Consulta la actividad registrada y abre los indicadores o el historial desde esta vista.",
      },
      sources,
      monitoring,
      analysis,
      {
        route: "/zones",
        target: 'main a[href="/analysis"]',
        title: "Encuentra las zonas",
        description:
          "Las zonas se trazan sobre la fuente que se va a analizar. Desde esta página puedes volver al editor de Análisis.",
      },
      calibration,
      {
        route: "/rules",
        target: 'main a[href="/analysis"]',
        title: "Consulta las reglas",
        description:
          "Revisa qué reglas están habilitadas por perfil. Para cambiar la configuración de una fuente, usa el editor de Análisis.",
      },
      events,
      evidence,
      {
        route: "/indicators",
        target: ".history-controls select",
        title: "Consulta indicadores",
        description:
          "Filtra por período, condición, zona o video. Selecciona Cámara de laboratorio para revisar eventos por cámara y abre el historial desde un gráfico.",
      },
      ...(role === "administrator" ? [
        {
          route: "/admin/camera-lab",
          target: '#incorporar-camara, main button',
          title: "Administra el laboratorio RTSP",
          description: "Activa el laboratorio para transmitir las grabaciones autorizadas. Edita la lista de cada cámara para ordenar los videos y decidir si se repiten.",
        },
        {
          route: "/users",
          target: "main form, main table",
          title: "Gestiona usuarios",
          description: "Asigna el rol apropiado para cada cuenta. El visualizador puede reproducir señales autorizadas y consultar indicadores compartidos.",
        },
      ] : []),
      {
        route: "/account",
        target: "#current",
        title: "Cuenta y seguridad",
        description:
          "Puedes cambiar tu contraseña desde Mi cuenta. Usa el menú de tu cuenta para volver al trabajo o cerrar sesión.",
      },
    ];
  }

  return [
    sources,
    analysis,
    {
      route: "/analysis",
      target:
        '[aria-label="Zona seleccionada"], [aria-label="Configuración espacial"] > button',
      title: "Delimita una zona",
      description:
        "Abre Zonas, calibración y reglas. Traza un polígono sobre el suelo de la fuente actual y revisa sus vértices.",
      optional: "Prepara una demo o un video para habilitar el editor.",
    },
    calibration,
    {
      route: "/analysis",
      target: '[data-guide="rules"]',
      title: "Prepara una regla",
      description:
        "Elige Crear regla y dale un nombre. Selecciona qué observar, los objetos y la zona. Completa las medidas solicitadas y revisa la descripción antes de guardar.",
      optional: "Abre Zonas, calibración y reglas para localizar Reglas.",
    },
    {
      route: "/analysis",
      target: "#analysis-inspector-trigger",
      title: "Revisa la configuración efectiva",
      description:
        "Abre Detalles y comprueba qué zona, regla y parámetros se utilizarán en la próxima ejecución.",
    },
    {
      route: "/analysis",
      target: '[data-guide="start"]',
      title: "Inicia el análisis cuando estés listo",
      description:
        "Pulsa Iniciar análisis si quieres procesar el video. La guía deja esa decisión en tus manos.",
      optional:
        "Si la fuente expiró, elige otra demo o un archivo. Si el editor está abierto, revisa los cambios y ciérralo antes de iniciar.",
    },
    {
      route: "/analysis",
      target: "#analysis-inspector-trigger",
      title: "Interpreta el progreso",
      description:
        "Durante el proceso se muestran fotogramas muestreados. Al terminar, reproduce el MP4 anotado. Una caja identifica una detección y el símbolo ≈ indica una posición estimada en monitoreo.",
      optional: "Las métricas aparecen cuando hay una sesión de análisis.",
    },
    events,
    evidence,
  ];
}
