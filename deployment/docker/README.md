# Operix local: Docker como alternativa al modo nativo

El Compose base levanta PostgreSQL, Django y Next.js. Django lanza los workers del Motor en su contenedor y Next.js sirve el proxy web de mismo origen. El [laboratorio RTSP](../rtsp-lab/README.md) añade MediaMTX y emisores FFmpeg con sobrecapas. La ruta nativa figura en las guías del Backend, Frontend y Motor.

## Requisitos

Docker Desktop con contenedores Linux y Compose. Para análisis real en Windows:
backend WSL2 y driver NVIDIA compatible; comprobar GPU passthrough antes de usar
modelos. [Docker documenta GPU en Windows exclusivamente con WSL2](https://docs.docker.com/desktop/features/gpu/).
La imagen conserva Python 3.12.10, Node 24.2.0, pnpm 11.28.2 y los pins Python
existentes; las dependencias CUDA de Linux provienen del wheel PyTorch cu130.
El runtime Linux completo queda fijado en `requirements.linux-cu130.lock.txt`,
sin reemplazar ni modificar el lock nativo Windows/CUDA.
No instalar un driver NVIDIA Linux dentro de la imagen.

### Preparar un host Linux con NVIDIA

Instala Docker Engine, el complemento Compose, un driver NVIDIA compatible
con CUDA 13 y NVIDIA Container Toolkit en el host. Para Docker con
privilegios, configura el runtime con `sudo nvidia-ctk runtime configure
--runtime=docker` y reinicia el daemon en una ventana de mantenimiento.
Para Docker rootless, sigue el procedimiento separado de NVIDIA.
Consulta la [guía oficial de NVIDIA](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html).

Usa rutas absolutas del host en `.env` para los pesos, los videos autorizados
y los modelos ONNX. Conserva sus montajes de solo lectura. Comprueba el acceso
de los usuarios efectivos del Backend (UID 10001) y de los emisores (UID 65534).
En hosts con SELinux, verifica también las etiquetas de los montajes
compartidos. Concede acceso solamente a los archivos necesarios.

Desde la raíz del repositorio, usa un proyecto aislado y un `.env` propio
para la primera comprobación.

```bash
test -f .env || cp .env.docker.example .env
# Completar secretos propios y rutas absolutas en .env antes de continuar.
gpu=(docker compose --env-file .env -p operix-linux-check -f compose.yaml -f compose.gpu.yaml)
"${gpu[@]}" config --quiet
docker run --rm --gpus all nvidia/cuda:13.0.2-base-ubuntu24.04 nvidia-smi
"${gpu[@]}" up -d --build --wait
"${gpu[@]}" exec -T backend python -m pip check
"${gpu[@]}" exec -T backend python /app/deployment/docker/codec_smoke.py
"${gpu[@]}" exec -T backend python /app/engine/scripts/check_environment.py --require-cuda
```

Para RTSP, aplica los archivos Compose en el orden indicado en la
[guía del laboratorio](../rtsp-lab/README.md). Además de la prueba CUDA,
ejecuta una inferencia real con el perfil ONNX CUDA estricto y comprueba
en el navegador el recorrido desde LL-HLS hasta el expediente y sus
evidencias. Registra versiones, latencia y descartes en ese host. La
validación existente de contenedores Linux sobre WSL2 no cubre esta
comprobación en Linux nativo.

## Inicio de infraestructura, sin reservar GPU

Desde la raíz del repositorio:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.docker.example .env }
# Editar .env: contraseñas y DJANGO_SECRET_KEY propias, no las del modo nativo.
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec backend python manage.py createsuperuser
docker compose ps
```

Frontend: `http://localhost:13000`; API: `http://localhost:18000/api/v1/health/`.
Los puertos de host se pueden cambiar en `.env`. El Frontend de Compose llama a `/api/v1` en el mismo origen y usa `http://backend:8000` solo desde el servidor. Usa el puerto elegido al configurar los orígenes CSRF y conserva el proxy de mismo origen.
PostgreSQL solo escucha en la red de Compose; no publica puerto al host.
History, filtros y frecuencias no requieren GPU. El análisis real sí: no hay
fallback CPU inventado para el worker CUDA actual. Sin pesos, iniciar análisis
devuelve el error de configuración existente, no descarga un checkpoint.

## GPU y perfiles del Motor

```powershell
docker run --rm --gpus all nvidia/cuda:13.0.2-base-ubuntu24.04 nvidia-smi
# En .env configurar los dos archivos de pesos y un directorio exclusivo de demos.
docker compose -f compose.yaml -f compose.gpu.yaml up -d --build
docker compose -f compose.yaml -f compose.gpu.yaml exec backend python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

`OPERIX_PERSON_WEIGHTS_HOST` y `OPERIX_FORKLIFT_WEIGHTS_HOST` son archivos
individuales existentes, montados read-only como `/data/weights/person.pt` y
`/data/weights/forklift.pt`. No se crean rutas ausentes automáticamente.
PERSON operacional es YOLO11M_COCO_PERSON (`yolo11m.pt`), SHA
`d5ffc1a674953a08e11a8d21e022781b1b23a19b730afc309290bd9fb5305b95`,
640 / 0,10 / NMS 0,70, filtro `person`, batch 1 y FP32 en CUDA:0.
Es selección para análisis diferido basada en datos de desarrollo, no validación
independiente final. YOLO11N_COCO_PERSON se conserva como configuración histórica.
El checkpoint adaptado anterior se conserva
como PRE_EVALUATION_PRIMARY_PERSON con sus resultados históricos. FORKLIFT v2
conserva SHA `1465105ea80737ddc65d72e97d6dc24fc253995a98d6d4eea9b377fe3a8edce6`,
640 / 0,45 / NMS 0,55. No se cambia ByteTrack ni reglas.
Para actualizar una instalación existente, apuntar OPERIX_PERSON_WEIGHTS_HOST al
archivo COCO verificado, reconstruir Backend y recrearlo. Los recibos Docker
anteriores describen el modelo de aquella fecha y no se modifican.

### Perfil V7 en Docker

El Compose GPU anterior monta los pesos para LEGACY_DUAL. Para V7, añade `compose.unified-v7.yaml`, configura `OPERIX_UNIFIED_V7_HOST` y usa el [perfil congelado](../../engine/config/unified-v7.json). Esa sobrecapa selecciona el perfil y monta el modelo. La imagen que ejecuta el Backend también necesita ONNX Runtime GPU y sus dependencias fijadas en [la capa CUDA](../../engine/rtsp-lab-onnx.Dockerfile).

En una instalación QA nueva, construye primero la imagen base de la misma revisión. Usa una etiqueta propia de QA para `backend.image` al generar esa base. Desde la raíz construye la segunda imagen con `docker build -f engine/rtsp-lab-onnx.Dockerfile --build-arg BASE_IMAGE=operix-backend:qa-base -t operix-backend:qa-v7 .`. Selecciona después `operix-backend:qa-v7` como `backend.image` en la última sobrecapa local. Construye el Frontend aparte y usa `up --no-build` para conservar la imagen V7 preparada. Comprueba el arranque de CUDA con una inferencia y revisa el proveedor efectivo.

Sigue el orden de las sobrecapas y los montajes de la [guía RTSP](../rtsp-lab/README.md). La aplicación selecciona LEGACY_DUAL para las simulaciones cuando se habilita `compose.simulation-demos.yaml`.

`OPERIX_INPUT_HOST` apunta solo a demos autorizadas. El valor predeterminado es `assets/demo`.
No montar `Operix-experiments`, PERSON_FINAL_HOLDOUT_V2, TEST2, REAL_HOLDOUT_V2
ni sus directorios padre. No se copia ningún video o peso al contexto/imagen.
Para habilitar los perfiles reales A, B y C, prepara el [catálogo autorizado](../rtsp-lab/README.md#perfiles-de-análisis-con-grabaciones-reales) y agrega `compose.industrial-demos.yaml` después de las sobrecapas del laboratorio. Para las simulaciones A, B y C, usa `compose.simulation-demos.yaml` y las [fuentes sintéticas](../../assets/demo/README.md). El Compose base inicia sin archivos de demostración configurados.

## Persistencia y límites

- `postgres_data`: base Docker independiente; no importa ni comparte datos nativos.
- `media` conserva PNG, clips con metadatos y outbox. Respáldalo junto con PostgreSQL.
- `sessions`: archivos temporales/resultados del análisis. Los archivos sobreviven
  al reinicio, pero el registro de sesiones es memoria del Backend y no se restaura.
  No se promete reanudar sesiones ni conservar su API tras reiniciar Django.
- `cache`: configuración/cachés de librerías; nunca pesos automáticos.

```powershell
docker compose down
docker compose up -d
```

Si se utilizó el override GPU, conservar ambos `-f` en las operaciones:
`docker compose -f compose.yaml -f compose.gpu.yaml down` y
`docker compose -f compose.yaml -f compose.gpu.yaml up -d`.

`down` conserva volúmenes y, por tanto, histórico y evidencia persistida. **`docker
compose down -v` elimina los volúmenes y sus datos**; no usarlo sin respaldo y una
decisión expresa. Las pruebas deben usar otro nombre de proyecto (`-p`) y una DB
nueva; no apuntar a PostgreSQL nativo ni a volúmenes ajenos.

Startup: espera conexión DB, aplica migraciones pendientes no destructivamente,
ejecuta `Django check` y arranca un único proceso Django con threads, sin autoreload.
Así conserva las sesiones en memoria y los callbacks HTTP del worker a
`127.0.0.1:8000` dentro del mismo contenedor. Es servidor de prototipo local, no
despliegue industrial. No se cargan datos demo falsos automáticamente.

## Codec y build

El worker exige H.264/`avc1`. El wheel público Linux de OpenCV 5.0.0.93 no ofreció
un encoder utilizable en la prueba sintética. El build compila **esa misma versión**
contra FFmpeg Debian; herramientas de compilación quedan en un stage separado.
La imagen debe pasar `codec_smoke.py` (tres frames sintéticos encode/decode) antes
de aceptarse. No se cambia el Motor, los codecs solicitados ni su lógica.
El primer build es más lento y la imagen Backend incluye el runtime CUDA del
wheel PyTorch, incluso cuando se usa solo infraestructura sin GPU reservada.

No se promete reconstrucción bit a bit: apt, registries y dependencias específicas
de plataforma requieren disponibilidad. Registrar identidades de imágenes y
versiones efectivas en la evidencia de validación. La ruta Windows/cu130 nativa
y su lock permanecen intactos.

## Comprobaciones

```powershell
docker compose config --quiet
docker compose exec backend python -m pip check
docker compose exec backend python manage.py check
docker compose exec backend python manage.py makemigrations --check --dry-run
docker compose exec -e OPERIX_TEST_ENGINE_PYTHON=/usr/local/bin/python backend python manage.py test --noinput
docker compose exec backend python -c "import cv2, torch, operix_engine; print(cv2.__version__, torch.__version__)"
```

Para acceso privado desde otro equipo, conserva el puerto Docker del Frontend en loopback. En Windows se verificó un relay TCP limitado a la dirección Tailscale del servidor, con el puerto acotado y una regla de Firewall para el equipo autorizado. Define el origen exacto del Frontend en `CSRF_TRUSTED_ORIGINS` y usa una cuenta de Operix. Mantén PostgreSQL, MediaMTX y la API interna fuera de esa publicación. Si el relay deja de responder tras reiniciar Windows, verifica la asignación y las reglas de Firewall con una cuenta administradora antes de volver a vincular la escucha privada. [Alcance de la validación](../../docs/cierre-academico/10-seguridad-y-persistencia.md).

Mantener secretos solo en `.env` local ignorado. Backend y Frontend corren con
usuarios sin privilegios; no se monta socket Docker ni se usa `privileged`.
No exponer API/media sin autenticación fuera de loopback. No ejecutar limpieza
global de Docker; CVAT y otros proyectos son independientes.
