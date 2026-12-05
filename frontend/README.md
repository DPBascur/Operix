# Operix Frontend

[Versión académica de Etapa 4, arquitectura y recorridos vigentes](../README.md).

Interfaz de Operix para análisis de video, revisión de eventos e histórico, con autenticación de Django y autorización por rol.

## Requisitos

- Node.js 24.2.0 (declarado en `.node-version`)
- pnpm 11.28.2 administrado mediante Corepack

## Instalación y ejecución

```bash
corepack enable pnpm
pnpm install --frozen-lockfile
pnpm dev
```

La aplicación queda disponible en `http://localhost:3000`.

Para usar la instancia Docker con datos reales, sigue la [guía de Compose](../deployment/docker/README.md). El siguiente recorrido corresponde al arranque nativo.

## Demo privada desde otro equipo por Tailscale (Windows con GPU)

Con Tailscale conectado en ambos equipos, los entornos nativos instalados y
`backend/.env` configurado (PostgreSQL local y pesos verificados fuera de Git),
ejecutar desde la raíz del repositorio:

```powershell
.\scripts\start-demo.ps1
```

El script comprueba CUDA/pesos, inicia PostgreSQL local si hace falta y existe su
instalación local, compila y levanta el frontend de producción en `0.0.0.0:13000`
y Django exclusivamente en `127.0.0.1:18000`, sin autoreload. No descarga pesos ni
dependencias. Detecta la IPv4 de Tailscale y muestra la URL para el otro equipo;
en el PC también funciona `http://localhost:13000`. Mantener la terminal abierta;
detener los análisis antes de cerrarla con Ctrl+C. Solo termina sus propios
procesos; conserva PostgreSQL y los datos existentes. Los logs quedan en el
directorio temporal de Windows, fuera de Git. No ejecutar simultáneamente otro
frontend/API en esos puertos. No modifica ni necesita levantar Docker.

Opciones: `-FrontendPort`, `-BackendPort`, `-TailnetAddress`, `-NodePath`,
`-PostgresBin`, `-PostgresData`. Usa Node 24.2.0 y los entornos Python existentes.
La configuración privada se carga solo en el proceso; no reescribe `.env`.

El navegador usa `/api/v1` del mismo origen. El rewrite opt-in de Next apunta a
`OPERIX_API_PROXY_TARGET` (solo servidor), sin incorporar `localhost` como URL
de API en el navegador. Carga de archivos, MJPEG, MP4 con Range y PNG pasan por
esa ruta. Los videos se suben al PC, donde Django lanza el Motor y la RTX 3070
ejecuta la inferencia; el Mac solo recibe la interfaz y los resultados. API y
PostgreSQL no necesitan puertos remotos. La ruta Docker existente permanece
intacta, incluidos nombres de servicios y red interna.

Antes de usar otro equipo, permitir en Windows Firewall **solo TCP del puerto
frontend**, con dirección local igual a la IPv4 Tailscale del PC y dirección
remota igual a la IPv4 Tailscale del equipo de la demo. No habilitar acceso por
LAN/Internet ni reglas generales para Node. En PowerShell como administrador:

```powershell
$pcTailnet = '<IPv4 Tailscale del PC>'
$peerTailnet = '<IPv4 Tailscale del Mac>'
New-NetFirewallRule -DisplayName 'Operix demo Tailscale' -Direction Inbound -Action Allow -Protocol TCP -LocalAddress $pcTailnet -LocalPort 13000 -RemoteAddress $peerTailnet -Profile Any
# Revertir únicamente esta autorización al terminar:
Remove-NetFirewallRule -DisplayName 'Operix demo Tailscale'
```

Comprobar que no haya permisos amplios preexistentes para Node; esta regla acotada
no los revoca. No abrir router, puertos de DB, túneles públicos ni Tailscale Funnel.
Cada persona necesita su cuenta de Operix. Restringir el acceso a los equipos autorizados de la tailnet.
Desde el Mac abrir la URL mostrada y comprobar `/api/v1/health/` en ese mismo
origen. Para observar uso de GPU en el PC durante un análisis: `nvidia-smi -l 1`.

## Scripts

- `pnpm dev`: servidor de desarrollo.
- `pnpm build`: build de producción.
- `pnpm start`: ejecuta el build de producción.
- `pnpm lint`: validación con ESLint.
- `pnpm typecheck`: validación de TypeScript.
- `pnpm test`: pruebas deterministas de los editores, consultas, acceso, reproductor y presentación de eventos. Se ejecutan sin GPU y usan fixtures cuando corresponde.
- `pnpm fixture:api`: API descartable de regresión UI en `127.0.0.1:8000`, sin Motor, modelos ni DB.
- `pnpm test:browser`: regresión Chromium contra esa API fixture y el frontend local; nunca contra la API operativa.
- `pnpm format`: aplica Prettier.
- `pnpm format:check`: comprueba el formato.

## Estructura

- `src/app`: App Router y rutas base.
- `src/components`: componentes técnicos mínimos.
- `src/features`: módulos funcionales aislados por dominio.
- `src/types`: contratos de dominio provisionales.
- `src/mocks`: datos exclusivos para desarrollo del frontend.
- `src/services`: servicios desacoplados y adaptador de datos activo.
- `src/config`: configuración pública del frontend.

Por defecto, el frontend usa `MockAdapter`; esos datos no provienen del Motor Python ni representan persistencia real. Para consultar los eventos y ejecutar análisis visual local, configurar `frontend/.env.local` con `NEXT_PUBLIC_DATA_SOURCE=api` y `NEXT_PUBLIC_API_BASE_URL=/api/v1` y `OPERIX_API_PROXY_TARGET=http://127.0.0.1:8000`, y reiniciar Next.js. `/events` consulta la API; `/analysis` usa sesiones temporales del Backend y requiere los pesos indicados en `backend/README.md`. Durante el análisis muestra MJPEG; al terminar cambia a un MP4 H.264 con reproducción, pausa y búsqueda. La fuente queda temporalmente disponible para editar la zona y volver a analizar sin subirla de nuevo. «Detener» conserva la fuente; «Limpiar sesión» borra fuente y resultado. El FPS del Motor indica procesamiento, no velocidad de reproducción. El histórico, indicadores y detalle consultan registros persistidos con un rol autorizado. Los fallos de API se muestran sin reemplazar silenciosamente datos reales por mock. El frontend nunca conecta directamente con el Motor.

En modo API, `/events` consulta PostgreSQL a través de los filtros del Backend `occurred_after`, `occurred_before` y `event_type`. Las fechas y horas se introducen en la hora local del navegador y se envían con zona horaria explícita; se admiten `zone_dwell` (permanencia en zona) y `person_forklift_proximity` (proximidad persona–montacargas). Se pueden aplicar y limpiar filtros sin recargar la aplicación. En modo mock se conserva la búsqueda y el filtro de zona locales de la maqueta.

Navegar fuera de Análisis no detiene ni elimina la sesión. En la misma pestaña se
conserva únicamente su identificador y se consulta el estado al volver, también
tras recargar. La retención sigue perteneciendo al Backend: si expira o se reinicia
el servicio, hay que preparar otra fuente. El almacenamiento bloqueado no impide
analizar, pero no permite recuperar la referencia después de navegar. Los borradores
de zona sin aplicar no se conservan. «Detener» cancela el procesamiento;
«Limpiar sesión» elimina la fuente y el resultado sin recrear una demo automáticamente.
Antes de cambiar de fuente durante un análisis, deténgalo.

La preparación puede mostrar progreso indeterminado. El porcentaje no llega a
100 % hasta `completed`; un fallo o cancelación no presenta el resultado como
completo. Los conteos de detecciones no representan personas o equipos únicos.
Para crear una zona sin puntero: «Editar zona» → «Nueva zona», introducir X/Y en
porcentaje y añadir cada vértice, cerrar el polígono y aplicar. Los vértices
existentes también se ajustan con flechas y Mayús. Esto no modifica reglas ni
umbrales del servidor.

En **Zonas, calibración y reglas**, **Guardar zona y continuar** guarda una
revisión de la fuente y abre Calibración. **Capturar imagen y detectar ArUco**
busca referencias en el primer fotograma original. Si faltan marcadores o
medidas físicas, se puede continuar con distancias normalizadas. La revisión
final muestra las reglas y las unidades antes de guardar.

## Regresión de navegador con fixture

Usar tres terminales de desarrollo: `pnpm fixture:api`, `pnpm dev` y
`pnpm test:browser`. El frontend debe estar en modo API, con
`NEXT_PUBLIC_DATA_SOURCE=api` y `NEXT_PUBLIC_API_BASE_URL=/api/v1` y `OPERIX_API_PROXY_TARGET=http://127.0.0.1:8000`.
Use el puerto de fixture únicamente si está libre; no detenga una API operativa
para reemplazarla. Para otros puertos se admiten `OPERIX_FIXTURE_PORT` en el
servidor, `OPERIX_FIXTURE_URL` y `OPERIX_BROWSER_BASE_URL` en el test y la dirección
correspondiente en el entorno público de Next, antes de iniciarlo.

La prueba requiere Chrome, Edge o Chromium instalado; `OPERIX_BROWSER_EXECUTABLE`
permite indicar su ejecutable. Abre un perfil headless desechable, usa CDP y el
transporte WebSocket incluido con la versión fijada de Next, sin instalar paquetes.
Algunos entornos Windows restringidos requieren autorización para lanzar Chromium.
El perfil y captura de prueba se eliminan al terminar; no se guardan en Git.

Se verifican recuperación sin DELETE al navegar, progreso/preparación, respuesta
atrasada después de detener, MP4/seek, creación por coordenadas, fallo/cancelación,
histórico, PNG y ausencia de overflow a 1440/1280/390 px en seis rutas. La API
simula los resultados y sirve el MP4 de demostración ya versionado; el PNG mínimo
es solo una fixture de disponibilidad, no evidencia del Motor. Este test verifica
la integración frontend y su contrato, no inferencia, precisión ni persistencia
real. Al terminar, detener ambos servidores y volver al entorno habitual.

## Vistas y procedencia

Resumen (`/`), Indicadores e Historial consultan exclusivamente registros persistidos. Resumen muestra totales y actividad reciente. Indicadores desglosa por día, hora, tipo, zona y procedencia, y enlaza al historial con los mismos filtros UTC. Las cargas manuales pueden ser ensayos. Los conteos representan condiciones configuradas satisfechas. `/dashboard` redirige a `/`. `/login` abre una sesión de Django y `/users` informa cómo administrar cuentas. `/analysis` y `/events` conservan su integración real; `/rules` mantiene contexto de desarrollo y `/zones` dirige al editor de Análisis. El estado global consulta salud de API/base de datos, no certifica modelos ni GPU.

## Design tokens

- Azul Operix — `--primary`: `#3767E8` en claro, `#2F6FDC` en oscuro; texto primario blanco.
- Superficies — `--background`, `--surface` y `--surface-muted`, con pares claro/oscuro existentes.
- Sidebar — `--sidebar`: `#171B21` en claro, `#0D0F12` en oscuro.
- Turquesa — `#2FD1C8`, reservado al contexto visual del análisis.
- Estados — `--success`, `--warning`, `--danger`; siempre acompañados de texto.

Los tokens se exponen mediante variables CSS y `@theme inline`, por ejemplo `bg-primary`, `text-foreground` y `border-border`. El refresh amplía los controles sin alterar la semántica del pipeline.

## Estado de integración

La [captura histórica de Etapa 3](../assets/demo/v0.2.0/README.md) corresponde al build de
producción con API real y base de demo aislada. No confundirla con la API fixture
de regresión browser; la revisión visual histórica se resume más abajo.

La [matriz de validación](../engine/evidence/ETAPA3-VALIDATION-MATRIX.md)
separa funcionalidad y validación. El detalle prioriza PNG, mediciones y tiempo del video;
la trazabilidad completa es desplegable. La fecha UTC proxy no se presenta como
fecha de grabación. La [guía Docker](../deployment/docker/README.md) ofrece una
ruta local alternativa con build standalone, sin sustituir el modo nativo.


## Acceso

El frontend usa el proxy de Next para que login, API, MP4 y evidencia compartan origen. Las cookies de sesión son HttpOnly. El formulario obtiene un token CSRF del servidor y lo envía con las operaciones de escritura. Una sesión expirada vuelve al login con la ruta de destino. Las cuentas se gestionan en [Django](../backend/README.md#acceso-y-despliegue).

El indicador de conexión consulta salud de API/DB cada 30 segundos con timeout
de 5 segundos; suspende consultas con el documento oculto y las libera al desmontar.
No certifica GPU, pesos ni disponibilidad de cámaras.

## Validación histórica de la interfaz

La revisión del refresh original precede al detalle y al contrato de frecuencias
actuales. Sus resultados no se atribuyen a cambios posteriores:

La revisión técnica detectó cinco problemas: retorno al ejemplo durante carga/error API, contraste del estado conectado, selección de una cuenta inactiva, acceso por teclado a los valores horarios y salto de línea de la comparación en tablet. Se corrigieron los cinco y la revisión de confirmación no dejó pendientes de esos hallazgos.

La revisión visual/UX aceptó la dirección y detectó pérdida potencial del borrador al abrir otra cuenta. El editor pasó a exigir guardar o cancelar antes de cambiar de cuenta. La confirmación validó ese arreglo; no constituye certificación integral de accesibilidad ni una nueva puntuación de toda la interfaz.

Se comprobó desconexión y recuperación del servicio: el histórico real muestra un error recuperable, el ejemplo permanece disponible y, al volver el servicio, reaparecen los registros API y el estado conectado. La regresión integrada de la muestra B completó 300/300 frames y produjo un MP4 de 1920×1080, 30 FPS y 300 frames, sin cambiar percepción ni configuración.

Las capturas se revisaron a 1920, 1366, 768 y 390 píxeles. Para Usuarios se utilizaron capturas nativas del viewport por una limitación de captura de página completa; no se presentan como capturas full-page. Las pruebas automatizadas y la inspección visual no sustituyen una revisión con lector de pantalla real.
