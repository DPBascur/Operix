import struct
import zlib
import re
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone

from django.core.paginator import Paginator
from django.db import DatabaseError, connection, transaction
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils.timezone import now
from rest_framework import generics, status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from config.access import CanReviewEvents, HasOperixRole

from .clips import clip_directory, clip_info
from .models import Event
from .publication import require_event_publisher
from .serializers import EventFilterSerializer, EventHistorySerializer, EventSerializer


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return Response({"status": "degraded", "database": "unavailable"}, status=503)
    return Response({"status": "ok", "database": "ok"})


class PublisherWriteMixin:
    def get_authenticators(self):
        # POST pasa exclusivamente por require_event_publisher, incluso con cookie.
        if self.request.method == "POST":
            return []
        return super().get_authenticators()

    def get_permissions(self):
        return [AllowAny()] if self.request.method == "POST" else [CanReviewEvents()]


class EventListCreateView(PublisherWriteMixin, generics.ListCreateAPIView):
    serializer_class = EventSerializer
    queryset = Event.objects.all()

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.method != "GET":
            return queryset
        return filtered_events(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        if "page" not in request.query_params:
            return super().list(request, *args, **kwargs)

        params = request.query_params.copy()
        history = EventHistorySerializer(data={
            field: params.pop(field)[-1]
            for field in EventHistorySerializer().fields
            if field in params
        })
        history.is_valid(raise_exception=True)
        options = history.validated_data
        queryset = filtered_events(self.queryset.all(), params, include_lab=True)
        if stage := options.get("evidence_stage"):
            queryset = queryset.filter(evidence_stage="" if stage == "legacy" else stage)
        if search := options.get("search"):
            queryset = queryset.filter(
                Q(zone_id__icontains=search)
                | Q(rule_id__icontains=search)
                | Q(view_id__icontains=search)
                | Q(source__filename__icontains=search)
                | Q(source__camera_id__icontains=search)
            )
        if options["order"] == "oldest":
            queryset = queryset.reverse()

        paginator = Paginator(queryset, options["page_size"])
        page = paginator.get_page(options["page"])
        return Response({
            "count": paginator.count,
            "page": page.number,
            "page_size": paginator.per_page,
            "total_pages": paginator.num_pages,
            "results": self.get_serializer(page.object_list, many=True).data,
        })

    def create(self, request, *args, **kwargs):
        require_event_publisher(request)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = dict(serializer.validated_data)
        evidence_pending = values.pop("evidence_pending", False)
        source = values.get("source", {})
        if source.get("kind") == "lab":
            from apps.analysis.models import CameraRun

            run = CameraRun.objects.select_related("snapshot").filter(
                pk=values["analysis_run_id"], camera_id=source["camera_id"],
            ).first()
            if (
                run is None or source["config_sha256"] != run.snapshot.config_sha256
                or source["video_sha256"] != run.provenance.get("sha256")
                or values["view_id"] != run.camera_id
                or source.get("spatial_configuration") != run.snapshot.configuration
            ):
                raise ValidationError("El evento no corresponde al snapshot de cámara.")
            ground = values.get("observations", {}).get("ground")
            if ground and ground["calibration"] != run.snapshot.configuration.get("calibration"):
                raise ValidationError("La observación no usa la calibración confirmada de esta ejecución.")
        identity_fields = (
            "analysis_run_id", "view_id", "frame_index", "rule_id",
            "rule_version", "track_id", "class_name", "zone_id",
        )
        if values["event_type"] in {"person_forklift_proximity", "zone_coexistence"}:
            identity_fields = ("analysis_run_id", "view_id", "frame_index", "rule_id",
                               "rule_version", "pair_key", "zone_id")
        identity = {field: values[field] for field in identity_fields}
        defaults = {field: value for field, value in values.items() if field not in identity}
        initial = {"evidence_stage": Event.EvidenceStage.PENDING} if evidence_pending else {}
        event, created = Event.objects.get_or_create(defaults={**defaults, **initial}, **identity)
        if not created:
            # El reloj civil puede ser una ancla de análisis distinta en un retry;
            # la primera fecha persistida se conserva. El resto debe coincidir.
            if any(
                getattr(event, field) != value
                for field, value in defaults.items()
                if field != "occurred_at"
            ):
                return Response(
                    {"detail": "La identidad de evento ya existe con datos incompatibles."},
                    status=status.HTTP_409_CONFLICT,
                )
        data = self.get_serializer(event).data
        data["created"] = created
        return Response(data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class EventDetailView(generics.RetrieveAPIView):
    permission_classes = [CanReviewEvents]
    serializer_class = EventSerializer
    queryset = Event.objects.all()

    def retrieve(self, request, *args, **kwargs):
        event = self.get_object()
        clip = clip_info(event)
        serializer = self.get_serializer(event, context={**self.get_serializer_context(), "event_clip": clip})
        return Response({**serializer.data, "evidence_clip": clip})


class EventEvidenceStatusView(PublisherWriteMixin, APIView):
    def post(self, request, pk):
        require_event_publisher(request)
        # The worker reports that it finished. Read APIs derive availability from
        # the published artifacts, not from the worker-reported outcomes.
        updated = Event.objects.filter(
            pk=pk, evidence_stage__in=(Event.EvidenceStage.PENDING, Event.EvidenceStage.FINISHED),
        ).update(evidence_stage=Event.EvidenceStage.FINISHED)
        if not updated:
            raise Http404("Evento sin publicación de evidencia por etapas")
        return Response(status=status.HTTP_204_NO_CONTENT)


class EventClipView(APIView):
    permission_classes = [CanReviewEvents]

    def get(self, request, pk, run):
        from apps.analysis.views import _video_response

        event = get_object_or_404(Event, pk=pk, analysis_run_id=run)
        if clip_info(event) is None:
            raise Http404("Clip no disponible")
        return _video_response(request, clip_directory(event) / "clip.mp4", "operix-evidence.mp4")


def filtered_events(queryset, query_params, *, include_lab=False):
    """Comparte el contrato de filtros y sus límites inclusivos con la lista."""
    unknown = set(query_params) - {"event_type", "rule_id", "zone_id", "occurred_after", "occurred_before",
                                    "source_kind", "source_sha256", "camera_id"}
    if unknown:
        raise ValidationError({"filters": f"Parámetros desconocidos: {', '.join(sorted(unknown))}."})
    filters = EventFilterSerializer(data=query_params)
    filters.is_valid(raise_exception=True)
    data = filters.validated_data
    if "event_type" in data:
        queryset = queryset.filter(event_type=data["event_type"])
    if "rule_id" in data:
        queryset = queryset.filter(rule_id=data["rule_id"])
    if "zone_id" in data:
        queryset = queryset.filter(zone_id=data["zone_id"])
    if "occurred_after" in data:
        queryset = queryset.filter(occurred_at__gte=data["occurred_after"])
    if "occurred_before" in data:
        queryset = queryset.filter(occurred_at__lte=data["occurred_before"])
    if "camera_id" in data:
        queryset = queryset.filter(source__kind="lab", source__camera_id=data["camera_id"])
    elif not include_lab and "source_kind" not in data:
        # Lab runs cannot inflate operational aggregates through repetitive replay.
        queryset = queryset.filter(Q(source__kind__isnull=True) | ~Q(source__kind="lab"))
    if data.get("source_kind") == "unknown":
        known = Q(source__kind="demo") | Q(source__kind="manual") | Q(source__kind="lab")
        queryset = queryset.filter(Q(source__kind__isnull=True) | ~known)
    elif "source_kind" in data:
        queryset = queryset.filter(source__kind=data["source_kind"])
    if "source_sha256" in data:
        queryset = queryset.filter(source__video_sha256=data["source_sha256"])
    return queryset


class EventFrequencyView(APIView):
    """Frecuencias UTC de eventos persistidos, no indicadores de riesgo."""

    permission_classes = [CanReviewEvents]

    def get(self, request):
        queryset = filtered_events(Event.objects.all(), request.query_params)
        return Response(frequency_data(queryset))


class SharedIndicatorsView(APIView):
    permission_classes = [HasOperixRole]

    def get(self, request):
        filters = request.query_params
        if set(filters) - {"month", "event_type"}:
            raise ValidationError({"filters": "Solo se admite el mes UTC y el tipo de evento."})
        month = filters.get("month", now().strftime("%Y-%m"))
        if not re.fullmatch(r"[1-9][0-9]{3}-(?:0[1-9]|1[0-2])", month) or month > now().strftime("%Y-%m"):
            raise ValidationError({"month": "Seleccione un mes UTC válido."})
        year, number = map(int, month.split("-"))
        start = datetime(year, number, 1, tzinfo=timezone.utc)
        end = datetime(year + (number == 12), number % 12 + 1, 1, tzinfo=timezone.utc)
        # The deployment shares aggregate counts of manually uploaded sources.
        # Never allow source hashes, identifiers, zones, demos, or evidence here.
        queryset = Event.objects.filter(source__kind="manual", occurred_at__gte=start, occurred_at__lt=end)
        event_type = filters.get("event_type")
        return Response(frequency_data(filtered_events(queryset, {"event_type": event_type} if event_type else {})))


def frequency_data(queryset):
    grouped = queryset.annotate(day=TruncDate("occurred_at", tzinfo=timezone.utc)).values(
        "day", "event_type",
    ).order_by("day", "event_type").annotate(count=Count("id"))
    by_day, by_type = {}, {}
    for row in grouped:
        day, event_type, count = row["day"].isoformat(), row["event_type"], row["count"]
        by_day[day] = by_day.get(day, 0) + count
        by_type[event_type] = by_type.get(event_type, 0) + count
    return {
        "total": sum(by_day.values()), "timezone": "UTC", "period": "day",
        "by_period": [{"date": day, "count": count} for day, count in sorted(by_day.items())],
        "by_type": [{"event_type": name, "count": count} for name, count in sorted(by_type.items())],
    }


def validate_png(content):
    """Valida chunks y scanlines PNG con descompresión acotada, sin nuevas dependencias."""
    if len(content) > 2 * 1024 * 1024 or len(content) < 45:
        raise ValidationError({"image": "PNG vacío o superior a 2 MiB."})
    if not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValidationError({"image": "Se requiere PNG válido."})
    offset = 8
    seen_idat = False
    seen_end = False
    first = True
    compressed = []
    header = None
    palette = False
    while offset + 12 <= len(content):
        length = struct.unpack(">I", content[offset:offset + 4])[0]
        end = offset + 12 + length
        if end > len(content):
            break
        kind = content[offset + 4:offset + 8]
        body = content[offset + 8:offset + 8 + length]
        crc = struct.unpack(">I", content[end - 4:end])[0]
        if zlib.crc32(kind + body) != crc:
            break
        if first:
            if kind != b"IHDR" or length != 13:
                break
            width, height = struct.unpack(">II", body[:8])
            if not (0 < width <= 4096 and 0 < height <= 4096):
                break
            depth, color, compression, filtering, interlace = body[8:]
            allowed_depths = {0: {1, 2, 4, 8, 16}, 2: {8, 16},
                              3: {1, 2, 4, 8}, 4: {8, 16}, 6: {8, 16}}
            if (depth not in allowed_depths.get(color, set()) or compression != 0
                    or filtering != 0 or interlace not in (0, 1)):
                break
            header = (width, height, depth, color, interlace)
            first = False
        elif kind == b"IDAT":
            seen_idat = True
            compressed.append(body)
        elif kind == b"PLTE":
            palette = 0 < length <= 768 and length % 3 == 0
        elif kind == b"IHDR":
            break
        elif kind == b"IEND" and length == 0:
            seen_end = end == len(content)
            break
        offset = end
    if not (seen_idat and seen_end):
        raise ValidationError({"image": "Estructura PNG inválida."})
    width, height, depth, color, interlace = header
    if color == 3 and not palette:
        raise ValidationError({"image": "PNG indexado sin paleta válida."})
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color]
    # Adam7: dimensiones de cada pasada; no requiere reconstruir una imagen gigante.
    passes = ((0, 0, 1, 1),) if not interlace else (
        (0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
        (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2),
    )
    rows = []
    for x, y, dx, dy in passes:
        w, h = max(0, (width - x + dx - 1) // dx), max(0, (height - y + dy - 1) // dy)
        if w and h:
            rows.extend([1 + (w * channels * depth + 7) // 8] * h)
    expected = sum(rows)
    if expected > 64 * 1024 * 1024:
        raise ValidationError({"image": "PNG supera el límite de 64 MiB descomprimidos."})
    decoder = zlib.decompressobj()
    try:
        pixels = decoder.decompress(b"".join(compressed), expected + 1)
    except zlib.error:
        raise ValidationError({"image": "Datos de imagen PNG inválidos."}) from None
    if (len(pixels) != expected or not decoder.eof or decoder.unused_data
            or decoder.unconsumed_tail):
        raise ValidationError({"image": "Datos de imagen PNG incompletos o excesivos."})
    offset = 0
    for length in rows:
        if pixels[offset] > 4:
            raise ValidationError({"image": "Filtro de scanline PNG inválido."})
        offset += length


class EventEvidenceView(PublisherWriteMixin, APIView):
    parser_classes = (MultiPartParser,)

    def get(self, request, pk):
        event = get_object_or_404(Event, pk=pk)
        if not event.evidence_image:
            raise Http404("Evento sin evidencia")
        try:
            source = event.evidence_image.open("rb")
        except (FileNotFoundError, OSError):
            raise Http404("Evidencia no disponible")
        response = FileResponse(source, content_type="image/png")
        response["Cache-Control"] = "no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response

    def post(self, request, pk):
        require_event_publisher(request)
        event = get_object_or_404(Event, pk=pk)
        try:
            frame_index = int(request.data.get("frame_index", ""))
            timestamp = Decimal(str(request.data.get("video_timestamp_s", "")))
        except (TypeError, ValueError, InvalidOperation):
            raise ValidationError("frame_index o video_timestamp_s inválido.")
        if frame_index != event.frame_index or timestamp != event.video_timestamp_s:
            raise ValidationError("La evidencia no corresponde al frame y tiempo del evento.")
        image = request.FILES.get("image")
        if image is None or image.size > 2 * 1024 * 1024:
            raise ValidationError({"image": "Se requiere PNG de hasta 2 MiB."})
        content = image.read()
        validate_png(content)
        image.seek(0)
        written = None
        try:
            with transaction.atomic():
                event = Event.objects.select_for_update().get(pk=pk)
                if event.evidence_image and event.evidence_image.storage.exists(event.evidence_image.name):
                    return Response(
                        EventSerializer(event, context={"request": request}).data,
                        status=status.HTTP_200_OK,
                    )
                event.evidence_image.save("frame.png", image, save=False)
                written = event.evidence_image.name
                event.save(update_fields=["evidence_image"])
        except Exception:
            if written:
                event.evidence_image.storage.delete(written)
            raise
        return Response(EventSerializer(event, context={"request": request}).data, status=status.HTTP_201_CREATED)
