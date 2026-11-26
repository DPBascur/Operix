import assert from "node:assert/strict";
import test from "node:test";
import {
  parseHistory,
  summarizeHistory,
  formatHistoryTime,
  historyError,
  monthUtcBounds,
  parseFrequency,
  summarizeApiHistory,
  historyHref,
  eventSpatialName,
} from "../src/features/dashboard/history-model.ts";

test("nombres del snapshot se muestran sin cambiar los IDs usados al filtrar", () => {
  const source = { camera_id: "lab-cam-02", spatial_configuration: {
    zones: [{ zone_id: "a", name: "Pasillo" }],
    rules: [{ rule_id: "r", name: "Permanencia académica" }],
  }};
  const summary = summarizeHistory([
    { id: "1", occurred_at: "2026-11-04T02:00:00Z", event_type: "zone_dwell", zone_id: "a", rule_id: "r", source },
  ], "2026-11");
  assert.deepEqual(summary.zones, [{ label: "a", name: "Pasillo", count: 1 }]);
  assert.deepEqual(summary.rules, [{ label: "r", name: "Permanencia académica", count: 1 }]);
  assert.deepEqual(summary.cameras, [{ label: "lab-cam-02", count: 1 }]);
  assert.equal(eventSpatialName(undefined, "zone", "histórica"), "histórica");
});
test("errores de conexión, timeout y JSON usan mensajes recuperables", () => {
  assert.match(
    historyError(new TypeError("Failed to fetch")),
    /Revise el servicio/,
  );
  assert.match(
    historyError(new DOMException("aborted", "AbortError")),
    /tardó demasiado/,
  );
  assert.match(
    historyError(new SyntaxError("JSON token")),
    /respuesta inválida/,
  );
});

test("agrupa archivos por huella, ejecuciones por ID y no clasifica históricos como operacionales", () => {
  const sha = "a".repeat(64);
  const timestamp = "2026-10-31T23:59:59.999999Z";
  const summary = summarizeHistory(
    [
      {
        ...event("1", timestamp),
        analysis_run_id: "run-1",
        source: { kind: "demo", filename: "a.mp4", video_sha256: sha },
      },
      {
        ...event("2", timestamp),
        analysis_run_id: "run-1",
        source: {
          kind: "manual",
          filename: "renombrado.mp4",
          video_sha256: sha,
        },
      },
      event("3", timestamp),
    ],
    "2026-10",
  );
  assert.equal(summary.runsWithEvents, 1);
  assert.deepEqual(summary.videos, [{ sha, name: "a.mp4", count: 2 }]);
  assert.deepEqual(
    summary.sources.map(({ label }) => label),
    ["demo", "manual", "unknown"],
  );
  const query = new URLSearchParams({
    occurred_before: timestamp,
    event_type: "zone_dwell",
  });
  const url = new URL(
    historyHref(query, { source_sha256: sha }),
    "http://localhost",
  );
  assert.equal(url.searchParams.get("occurred_before"), timestamp);
  assert.equal(url.searchParams.get("event_type"), "zone_dwell");
  assert.equal(url.searchParams.get("source_sha256"), sha);
});
import { historyDemo } from "../src/services/demo/history-demo.ts";
const event = (id, date, zone = "A") => ({
  id,
  occurred_at: date,
  event_type: "zone_dwell",
  zone_id: zone,
});
test("formato UTC no depende de locale ni introduce espacios ICU", () => {
  assert.equal(formatHistoryTime("2026-10-23T12:56:00Z"), "23/10 · 12:56 UTC");
  assert.equal(
    formatHistoryTime("2026-10-01T00:00:00-03:00"),
    "01/10 · 03:00 UTC",
  );
});
test("conteos del ejemplo coinciden con un conteo independiente", () => {
  const s = summarizeHistory(historyDemo, "2026-10");
  assert.equal(s.total, 64);
  assert.equal(s.previousCount, 82);
  assert.equal(
    s.days.reduce((a, d) => a + d.count, 0),
    64,
  );
  assert.equal(
    s.hours.reduce((a, d) => a + d.count, 0),
    64,
  );
  assert.equal(
    s.zones.reduce((a, d) => a + d.count, 0),
    64,
  );
  assert.equal(
    s.types.reduce((a, d) => a + d.count, 0),
    64,
  );
});
test("límites mensuales y zona horaria se interpretan en UTC", () => {
  const data = [
    event("1", "2026-10-01T00:00:00Z"),
    event("2", "2026-10-31T23:59:59Z"),
    event("3", "2026-11-01T00:00:00Z"),
    event("4", "2026-09-30T23:00:00-03:00"),
  ];
  assert.equal(summarizeHistory(data, "2026-10").total, 3);
});
test("agrupa por hora de Santiago con horario de verano e invierno", () => {
  for (const [month, expectedHours] of [
    ["2026-11", [0, 23]],
    ["2026-07", [22, 23]],
  ]) {
    const events = [
      event("1", `${month}-13T02:45:00Z`),
      event("2", `${month}-13T03:45:00Z`),
    ];
    const result = summarizeHistory(events, month);
    assert.deepEqual(
      result.hours.filter(({ count }) => count).map(({ hour }) => hour),
      expectedHours,
    );
    assert.equal(result.days[12].count, 2);
  }
});
test("vacío no inventa porcentaje ni zona de mayor recurrencia", () => {
  const s = summarizeHistory([], "2026-02");
  assert.equal(s.total, 0);
  assert.equal(s.change, null);
  assert.equal(s.days.length, 28);
  assert.deepEqual(s.zones, []);
});
test("rechaza payload inválido y deduplica identidad de registros", () => {
  assert.throws(() => parseHistory({ results: [] }));
  assert.throws(() => parseHistory([event("1", "invalid")]));
  const e = event("1", "2026-10-02T00:00:00Z");
  assert.equal(parseHistory([e, e]).length, 1);
});
test("ordena actividad, conserva meses e impide períodos inválidos", () => {
  assert.throws(() => summarizeHistory([], "2026-13"));
  const s = summarizeHistory(
    [event("a", "2026-10-02T00:00:00Z"), event("b", "2026-10-03T00:00:00Z")],
    "2026-10",
  );
  assert.equal(s.recent[0].id, "b");
  assert.equal(s.days.length, 31);
});

test("OP-41 usa límites UTC inclusivos sin perder fracciones del último segundo", () => {
  assert.deepEqual(monthUtcBounds("2026-10"), {
    start: "2026-10-01T00:00:00.000Z",
    previous: "2026-09-01T00:00:00.000Z",
    end: "2026-10-31T23:59:59.999999Z",
  });
  assert.equal(monthUtcBounds("2026-02").end, "2026-02-28T23:59:59.999999Z");
  assert.throws(() => monthUtcBounds("2026-13"));
});

test("OP-41 reconcilia agregados API con eventos del período", () => {
  const events = [
    event("1", "2026-10-01T00:00:00Z"),
    event("2", "2026-10-31T23:59:59Z"),
  ];
  const current = parseFrequency({
    total: 2,
    timezone: "UTC",
    period: "day",
    by_period: [
      { date: "2026-10-01", count: 1 },
      { date: "2026-10-31", count: 1 },
    ],
    by_type: [{ event_type: "zone_dwell", count: 2 }],
  });
  const previous = parseFrequency({
    total: 1,
    timezone: "UTC",
    period: "day",
    by_period: [{ date: "2026-09-30", count: 1 }],
    by_type: [{ event_type: "zone_dwell", count: 1 }],
  });
  const summary = summarizeApiHistory(events, "2026-10", current, previous);
  assert.equal(summary.total, 2);
  assert.equal(summary.previousCount, 1);
  assert.equal(summary.change, 100);
  assert.equal(summary.days[30].count, 1);
  assert.deepEqual(summary.types, [{ label: "zone_dwell", count: 2 }]);
  assert.throws(
    () => summarizeApiHistory([], "2026-10", current, previous),
    /reconciliar/,
  );
});

test("OP-41 vacío no fabrica días, tipos ni porcentaje de comparación", () => {
  const empty = parseFrequency({
    total: 0,
    timezone: "UTC",
    period: "day",
    by_period: [],
    by_type: [],
  });
  const summary = summarizeApiHistory([], "2026-10", empty, empty);
  assert.equal(summary.total, 0);
  assert.equal(summary.change, null);
  assert.deepEqual(summary.types, []);
  assert.equal(
    summary.days.reduce((total, day) => total + day.count, 0),
    0,
  );
  assert.throws(() => parseFrequency({ ...empty, total: 1 }), /coinciden/);
  assert.throws(
    () => parseFrequency({ ...empty, timezone: "America/Santiago" }),
    /válidas/,
  );
});

test("ordena los tipos por frecuencia aunque la API los entregue por identificador", () => {
  const timestamp = "2026-11-02T02:30:00Z";
  const rows = [
    { ...event("one", timestamp), event_type: "zone_dwell" },
    { ...event("two", timestamp), event_type: "zone_dwell" },
    { ...event("three", timestamp), event_type: "person_forklift_proximity" },
  ];
  const current = {
    total: 3,
    timezone: "UTC",
    period: "day",
    by_period: [{ date: "2026-11-02", count: 3 }],
    by_type: [
      { event_type: "person_forklift_proximity", count: 1 },
      { event_type: "zone_dwell", count: 2 },
    ],
  };
  const previous = { ...current, total: 0, by_period: [], by_type: [] };
  const summary = summarizeApiHistory(rows, "2026-11", current, previous);
  assert.deepEqual(summary.types, [
    { label: "zone_dwell", count: 2 },
    { label: "person_forklift_proximity", count: 1 },
  ]);
});
