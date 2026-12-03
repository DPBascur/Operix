"use client";
import { EventCount } from "@/components/motion/event-count";
import { PageTitle } from "@/components/layout/page-title";
import { apiFetch } from "@/services/browser-session";
import { useEffect, useMemo, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import Link from "next/link";
import {
  ArrowDownRight,
  ArrowUpRight,
  ArrowRight,
  RefreshCw,
} from "lucide-react";
import { OperixScanLoader } from "@/components/ui/operix-scan-loader";
import { Button } from "@/components/ui/button";
import { environment } from "@/config/environment";
import { eventTypeName } from "@/services/event-contract";
import { cameraLabService } from "@/services/camera-lab.service";
import { useCameraData } from "@/features/sources/camera-overview";
import { usePageVisible } from "@/features/sources/camera-visibility";
import {
  enterTransition,
  sectionTransition,
  revealVariants,
  sectionEntrance,
} from "@/lib/motion/presets";
import {
  historyHref,
  eventSpatialName,
  sourceNames,
  parseHistory,
  parseFrequency,
  formatHistoryTime,
  historyError,
  monthUtcBounds,
  summarizeApiHistory,
  summarizeHistory,
  type EventFrequency,
  type HistoryEvent,
} from "./history-model";

import {
  DailyEvents,
  HeatLegend,
  SpatialHeatmap,
  TemporalHeatmap,
} from "./analytics-charts";
import { IndicatorMetrics, IndicatorRanking } from "./indicator-board";
import { spatialHistory } from "./spatial-history";
import styles from "./analytics-charts.module.css";

const eventName = eventTypeName;
const chartDraw = { ...enterTransition, duration: 0.85 };
const barVariants = { empty: { scaleX: 0 }, filled: { scaleX: 1 } };

export function HistoricalDashboard({
  overview = false,
  initialMonth,
  initialType = "",
  initialSource = "",
}: {
  overview?: boolean;
  initialMonth?: string;
  initialType?: string;
  initialSource?: string;
}) {
  const reduceMotion = useReducedMotion();
  const visible = usePageVisible();
  const cameraData = useCameraData(cameraLabService.list, 5000);
  const currentMonth = new Date().toISOString().slice(0, 7);
  const [month, setMonth] = useState(initialMonth ?? currentMonth);
  const anchor = new Date(`${currentMonth}-01T00:00:00Z`);
  const periods = Array.from({ length: 12 }, (_, i) =>
    new Date(Date.UTC(anchor.getUTCFullYear(), anchor.getUTCMonth() - i, 1))
      .toISOString()
      .slice(0, 7),
  );
  if (initialMonth && !periods.includes(initialMonth))
    periods.push(initialMonth);
  const [type, setType] = useState(initialType);
  const [source, setSource] = useState(initialSource);
  const [zone, setZone] = useState("");
  const [video, setVideo] = useState("");
  const [facets, setFacets] = useState<{
    zones: { label: string; name: string }[];
    videos: { sha: string; name: string }[];
  }>({ zones: [], videos: [] });
  function resetFacets() {
    setZone("");
    setVideo("");
    setFacets({ zones: [], videos: [] });
  }
  const applied = useMemo(() => {
    const bounds = monthUtcBounds(month);
    const params = new URLSearchParams({
      occurred_after: bounds.start,
      occurred_before: bounds.end,
    });
    if (type) params.set("event_type", type);
    if (source) params.set("source_kind", source);
    if (zone) params.set("zone_id", zone);
    if (video) params.set("source_sha256", video);
    return params;
  }, [month, type, source, zone, video]);
  const queryKey = applied.toString();
  const [records, setRecords] = useState<HistoryEvent[]>([]);
  const [frequencies, setFrequencies] = useState<{
    key: string;
    current: EventFrequency;
    previous: EventFrequency;
    zones: number;
    analyses: number;
    prior?: { total: number; zones: number; analyses: number };
    animateRecent: boolean;
    hasRecent: boolean;
  } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    if (!visible) return;
    let active = true;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    let last: string | undefined;
    async function load() {
      if (!last) setLoading(true);
      try {
        if (!environment.apiBaseUrl)
          throw new Error(
            "Configure la dirección de la API para consultar el histórico real.",
          );
        const base = environment.apiBaseUrl.replace(/\/$/, "");
        const bounds = monthUtcBounds(month);
        const previous = new URLSearchParams(applied);
        previous.set("occurred_after", bounds.previous);
        previous.set(
          "occurred_before",
          monthUtcBounds(bounds.previous.slice(0, 7)).end,
        );
        const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(15_000)]);
        const get = async (path: string) => {
          const response = await apiFetch(`${base}${path}`, { cache: "no-store", signal });
          if (!response.ok) throw new Error("No fue posible consultar los registros. Revisa la conexión.");
          return response.json();
        };
        const currentPayload = await get(`/events/frequencies/?${applied}`);
        const signature = JSON.stringify(currentPayload);
        if (signature === last) {
          if (active) setError(null);
          return;
        }
        const [eventsPayload, previousPayload] = await Promise.all([
          get(`/events/?${applied}`), get(`/events/frequencies/?${previous}`),
        ]);
        const data = parseHistory(eventsPayload);
        const current = parseFrequency(currentPayload);
        const previousFrequency = parseFrequency(previousPayload);
        const summary = summarizeApiHistory(
          data,
          month,
          current,
          previousFrequency,
        );
        if (active) {
          last = signature;
          setError(null);
          setRecords(data);
          if (!zone && !video)
            setFacets({ zones: summary.zones, videos: summary.videos });
          setFrequencies((last) => ({
            key: queryKey,
            current,
            previous: previousFrequency,
            zones: summary.zones.length,
            analyses: summary.runsWithEvents,
            prior:
              (last && {
                total: last.current.total,
                zones: last.zones,
                analyses: last.analyses,
              }) ||
              undefined,
            animateRecent: !last?.hasRecent && summary.recent.length > 0,
            hasRecent: Boolean(last?.hasRecent || summary.recent.length),
          }));
        }
      } catch (cause) {
        if (active) setError(historyError(cause));
      } finally {
        if (active) {
          setLoading(false);
          timer = setTimeout(() => void load(), 8000);
        }
      }
    }
    void load();
    return () => {
      active = false;
      clearTimeout(timer);
      controller.abort();
    };
  }, [applied, queryKey, month, revision, zone, video, visible]);
  const summary = useMemo(
    () =>
      frequencies?.key === queryKey
        ? summarizeApiHistory(
            records,
            month,
            frequencies.current,
            frequencies.previous,
          )
        : summarizeHistory([], month),
    [queryKey, records, frequencies, month],
  );
  const groups = useMemo(
    () => (overview ? [] : spatialHistory(records)),
    [overview, records],
  );
  const currentLabel = new Intl.DateTimeFormat("es-CL", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${month}-01T00:00:00Z`));
  const busiest = summary.hours.reduce(
    (best, h) => (h.count > best.count ? h : best),
    summary.hours[0],
  );
  return (
    <div
      className={`insights-page market-dashboard${overview ? " dashboard-overview" : ` ${styles.indicators}`}`}
    >
      <header className="insights-heading app-page-heading">
        <div>
          <PageTitle animate={overview}>
            {overview ? "Resumen de eventos" : "Indicadores de eventos"}
          </PageTitle>
          <p>Actividad operacional · {currentLabel}</p>
        </div>
        <Link
          href={
            overview
              ? `/indicators?${new URLSearchParams({ month, type, source })}`
              : historyHref(applied)
          }
          className="button button-primary"
        >
          {overview ? "Ver indicadores" : "Ver historial filtrado"}{" "}
          <ArrowRight size={16} />
        </Link>
      </header>
      <div className="history-controls">
        <label className="month-control">
          Período UTC
          <select
            value={month}
            onChange={(e) => {
              setMonth(e.target.value);
              resetFacets();
            }}
          >
            {periods.map((value) => {
              const d = new Date(`${value}-01T00:00:00Z`);
              return (
                <option key={value} value={value}>
                  {d.toLocaleDateString("es-CL", {
                    month: "long",
                    year: "numeric",
                    timeZone: "UTC",
                  })}
                </option>
              );
            })}
          </select>
        </label>
        <label className="month-control">
          Tipo de evento
          <select
            value={type}
            onChange={(e) => {
              setType(e.target.value);
              resetFacets();
            }}
          >
            <option value="">Todos</option>
            <option value="zone_entry">Ingreso observado</option>
            <option value="zone_coexistence">Presencia simultánea</option>
            <option value="zone_dwell">Permanencia en zona</option>
            <option value="person_forklift_proximity">
              Proximidad persona–montacargas
            </option>
          </select>
        </label>
        <label className="month-control">
          Procedencia
          <select
            value={source}
            onChange={(e) => {
              setSource(e.target.value);
              resetFacets();
            }}
          >
            <option value="">Fuentes, salvo laboratorio</option>
            {Object.entries(sourceNames).map(([key, name]) => (
              <option key={key} value={key}>
                {name}
              </option>
            ))}
          </select>
        </label>
        {!overview && (
          <>
            <label className="month-control">
              Zona
              <select
                value={zone}
                onChange={(event) => setZone(event.target.value)}
              >
                <option value="">Todas las zonas</option>
                {facets.zones.map(({ label, name }) => (
                  <option key={label} value={label}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
            <label className="month-control">
              Video identificado
              <select
                value={video}
                onChange={(event) => setVideo(event.target.value)}
              >
                <option value="">Todos los videos</option>
                {facets.videos.map(({ sha, name }) => (
                  <option key={sha} value={sha}>
                    {name} · {sha.slice(0, 8)}
                  </option>
                ))}
              </select>
            </label>
          </>
        )}
        <Button
          variant="outline"
          loading={loading && frequencies?.key === queryKey}
          disabled={loading}
          onClick={() => setRevision((r) => r + 1)}
        >
          {!(loading && frequencies?.key === queryKey) && (
            <RefreshCw size={15} />
          )}
          {loading && frequencies?.key === queryKey
            ? "Actualizando…"
            : "Actualizar"}
        </Button>
      </div>
      <p className="history-source-caption">
        Eventos registrados en el período UTC seleccionado. Cada evento indica
        una condición configurada satisfecha. Una carga manual puede ser un
        ensayo.{!source && " Para incluir eventos de cámaras, selecciona Cámara de laboratorio."}
      </p>
      {!error && frequencies?.key !== queryKey ? (
        <OperixScanLoader
          className={`dashboard-loading ${overview ? "" : styles.boardLoading}`}
          variant="panel"
          message={
            overview ? "Consultando el histórico…" : "Cargando indicadores…"
          }
        />
      ) : error ? (
        <div className="feedback-panel" role="alert">
          <h3>No se pudo cargar el histórico</h3>
          <p>{error}</p>
          <Button onClick={() => setRevision((r) => r + 1)}>
            Reintentar consulta
          </Button>
        </div>
      ) : (
        <>
          {overview && (
            <motion.section
              className="kpi-strip"
              aria-label="Estadísticas del período"
              initial={reduceMotion || frequencies?.prior ? false : "hidden"}
              animate="visible"
              transition={{ staggerChildren: reduceMotion ? 0 : 0.045 }}
            >
              <motion.div
                variants={revealVariants}
                transition={enterTransition}
              >
                <span>Eventos del período</span>
                <strong>
                  <EventCount
                    value={summary.total}
                    from={frequencies?.prior?.total}
                  />
                </strong>
                <small>{currentLabel}</small>
              </motion.div>
              <motion.div
                variants={revealVariants}
                transition={enterTransition}
              >
                <span>Frente al mes anterior</span>
                <strong className="comparison-value">
                  {summary.change === null
                    ? "—"
                    : `${summary.change > 0 ? "+" : ""}${summary.change.toFixed(1)} %`}
                  {summary.change !== null &&
                    (summary.change <= 0 ? (
                      <ArrowDownRight size={23} />
                    ) : (
                      <ArrowUpRight size={23} />
                    ))}
                </strong>
                <small>
                  {summary.previousCount} registros anteriores
                  {summary.previousCount === 0
                    ? " · sin base de comparación"
                    : ""}
                </small>
              </motion.div>
              <motion.div
                variants={revealVariants}
                transition={enterTransition}
              >
                <span>Zonas con registros</span>
                <strong>
                  <EventCount
                    value={summary.zones.length}
                    from={frequencies?.prior?.zones}
                  />
                </strong>
                <small>Ubicaciones en el período</small>
              </motion.div>
              <motion.div
                variants={revealVariants}
                transition={enterTransition}
              >
                <span>Análisis con eventos</span>
                <strong>
                  <EventCount
                    value={summary.runsWithEvents}
                    from={frequencies?.prior?.analyses}
                  />
                </strong>
                <small>Análisis distintos entre estos registros</small>
              </motion.div>
            </motion.section>
          )}
          {!overview && (
            <IndicatorMetrics
              summary={summary}
              busiest={busiest}
              period={currentLabel}
              previousTotal={frequencies?.prior?.total}
              loading={loading}
              filters={applied}
            />
          )}
          {summary.total === 0 ? (
            <motion.div
              className="feedback-panel"
              initial={
                reduceMotion || frequencies?.prior
                  ? false
                  : { opacity: 0.8, filter: "blur(2px)" }
              }
              animate={{ opacity: 1, filter: "blur(0px)" }}
              transition={enterTransition}
            >
              <h3>No existen registros para este período</h3>
              <p>Pruebe otro mes o amplíe los filtros.</p>
            </motion.div>
          ) : (
            <>
              {!overview && (
                <div className={styles.patterns}>
                  <DailyEvents
                    month={month}
                    days={summary.days}
                    filters={applied}
                    queryKey={queryKey}
                  />
                  <section className={`insight-panel ${styles.zones}`}>
                    <div className="panel-heading">
                      <div>
                        <h3>Recurrencia por zona</h3>
                        <p>
                          {summary.zones[0].name} reúne{" "}
                          {summary.zones[0].count} de {summary.total} registros
                          del período.
                        </p>
                      </div>
                    </div>
                    <div className={styles.zoneShare} aria-hidden="true">
                      {summary.zones.map(({ label, count }) => (
                        <span key={label} style={{ flexGrow: count }} />
                      ))}
                    </div>
                    <ol className="zone-ranking">
                      {summary.zones.map((z, i) => (
                        <motion.li
                          key={`${queryKey}-${z.label}`}
                          initial={reduceMotion ? false : "empty"}
                          animate="filled"
                        >
                          <div>
                            <Link
                              className="text-link"
                              href={historyHref(applied, {
                                zone_id: z.label,
                              })}
                            >
                              {z.name}
                            </Link>
                            <b>{z.count}</b>
                          </div>
                          <span
                            className="zone-frequency-track"
                            role="meter"
                            aria-valuemin={0}
                            aria-valuemax={summary.total}
                            aria-valuenow={z.count}
                            aria-label={z.name}
                          >
                            <motion.span
                              className="zone-frequency-fill"
                              style={{
                                width: `${(100 * z.count) / summary.total}%`,
                              }}
                              variants={barVariants}
                              transition={
                                reduceMotion
                                  ? { duration: 0 }
                                  : {
                                      ...chartDraw,
                                      delay: Math.min(i, 5) * 0.045,
                                    }
                              }
                            />
                          </span>
                        </motion.li>
                      ))}
                    </ol>
                  </section>
                  <TemporalHeatmap matrix={summary.timeMatrix} />
                  <section className={`insight-panel ${styles.hours}`}>
                    <div className="panel-heading">
                      <div>
                        <h3>Distribución horaria</h3>
                        <p>Frecuencia por hora de Santiago de Chile.</p>
                      </div>
                    </div>
                    <HeatLegend max={busiest.count} />
                    <div className="hour-heatmap">
                      {summary.hours.map((h) => (
                        <div key={h.hour}>
                          <span>{String(h.hour).padStart(2, "0")}</span>
                          <motion.span
                            key={queryKey}
                            className="heat-cell"
                            initial={reduceMotion ? false : { opacity: 0.2 }}
                            animate={{ opacity: 1 }}
                            transition={
                              reduceMotion
                                ? { duration: 0 }
                                : {
                                    ...enterTransition,
                                    delay: h.hour * 0.018,
                                  }
                            }
                            style={{
                              backgroundColor: `color-mix(in srgb, var(--primary) ${h.count ? 16 + (30 * h.count) / Math.max(1, busiest.count) : 0}%, var(--surface-muted))`,
                            }}
                            title={`${String(h.hour).padStart(2, "0")}:00 en Santiago · ${h.count} eventos`}
                            aria-label={`${String(h.hour).padStart(2, "0")}:00 en Santiago, ${h.count} eventos`}
                          />
                        </div>
                      ))}
                    </div>
                    <details className="chart-data">
                      <summary>Ver valores horarios</summary>
                      <div className="daily-data">
                        {summary.hours.map((h) => (
                          <span key={h.hour}>
                            {String(h.hour).padStart(2, "0")}:00 ·{" "}
                            <b>{h.count}</b>
                          </span>
                        ))}
                      </div>
                    </details>
                  </section>
                  <IndicatorRanking
                    title="Eventos por tipo"
                    rows={summary.types.map(({ label, count }) => ({
                      key: label,
                      label: eventName(label),
                      count,
                      href: historyHref(applied, { event_type: label }),
                    }))}
                    total={summary.total}
                  />
                  {summary.cameras.length > 0 && <IndicatorRanking
                    title="Eventos por cámara"
                    rows={summary.cameras.map(({ label, count }) => ({
                      key: label, count, label: cameraData.data?.cameras.find(({ id }) => id === label)?.name ?? label,
                      href: historyHref(applied, { camera_id: label }),
                    }))}
                    total={summary.total}
                  />}
                  {summary.rules.length > 0 && <IndicatorRanking
                    title="Reglas con eventos"
                    rows={summary.rules.slice(0, 10).map(({ label, name, count }) => ({
                      key: label, label: name, count, href: historyHref(applied, { rule_id: label }),
                    }))}
                    total={summary.total}
                  />}
                  <IndicatorRanking
                    title="Eventos por procedencia"
                    appearance="shares"
                    rows={summary.sources.map(({ label, count }) => ({
                      key: label,
                      label: sourceNames[label as keyof typeof sourceNames],
                      count,
                      href: historyHref(applied, { source_kind: label }),
                    }))}
                    total={summary.total}
                  />
                  <IndicatorRanking
                    title="Videos con más registros"
                    appearance="files"
                    rows={summary.videos
                      .slice(0, 10)
                      .map(({ sha, name, count }) => ({
                        key: sha,
                        label: name,
                        detail: sha.slice(0, 8),
                        count,
                        href: historyHref(applied, { source_sha256: sha }),
                      }))}
                    total={summary.total}
                    caption={
                      summary.videos.length > 10
                        ? `10 de ${summary.videos.length} videos identificados.`
                        : undefined
                    }
                    empty="No hay videos con huella registrada."
                  />
                  <SpatialHeatmap
                    groups={groups}
                    total={summary.total}
                    back={historyHref(applied)}
                  />
                </div>
              )}
              {overview && (
                <section className="insight-panel dashboard-recent">
                  <div className="panel-heading">
                    <div>
                      <h3>Actividad reciente</h3>
                      <p>Últimos eventos del período</p>
                    </div>
                    <Link href={historyHref(applied)} className="text-link">
                      Ver historial filtrado <ArrowRight size={14} />
                    </Link>
                  </div>
                  <motion.ol
                    className="activity-ledger"
                    initial={
                      reduceMotion || !frequencies?.animateRecent
                        ? false
                        : "hidden"
                    }
                    animate="visible"
                    variants={{
                      visible: { transition: { staggerChildren: 0.045 } },
                    }}
                  >
                    {summary.recent.map((e) => (
                      <motion.li
                        key={e.id}
                        variants={sectionEntrance}
                        transition={sectionTransition}
                      >
                        <span className="activity-dot" />
                        <div>
                          <Link
                            href={`/events/${encodeURIComponent(e.id)}`}
                            className="text-link"
                          >
                            {eventName(e.event_type)}
                          </Link>
                          <span>{eventSpatialName(e.source, "zone", e.zone_id)}</span>
                          {e.rule_id && eventSpatialName(e.source, "rule", e.rule_id) !== e.rule_id &&
                            <span>{eventSpatialName(e.source, "rule", e.rule_id)}</span>}
                        </div>
                        <time dateTime={e.occurred_at}>
                          {formatHistoryTime(e.occurred_at)}
                        </time>
                      </motion.li>
                    ))}
                  </motion.ol>
                </section>
              )}
            </>
          )}
        </>
      )}
    </div>
  );
}
