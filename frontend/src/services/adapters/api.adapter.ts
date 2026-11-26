import { apiFetch } from "@/services/browser-session";
import { environment } from "@/config/environment";
import { eventSpatialName, sourceKind, sourceNames } from "@/features/dashboard/history-model";
import { eventEvidence } from "@/features/events/event-detail-model";
import type {
  AnalysisOverview,
  DashboardSummary,
  EventCandidate,
  EventListItem,
  OperationalRule,
  Zone,
} from "@/types/operix";

import {
  eventQueryParams,
  type EventQuery,
  type FrontendDataAdapter,
} from "./frontend-data.adapter";
import { MockAdapter } from "./mock.adapter";
import {
  isOperationalEvent,
  eventSubjects,
  eventTypeName,
} from "../event-contract";

export class ApiAdapter implements FrontendDataAdapter {
  private readonly mock = new MockAdapter();

  async listEvents(filters: EventQuery = {}): Promise<EventListItem[]> {
    if (!environment.apiBaseUrl) {
      throw new Error("Falta NEXT_PUBLIC_API_BASE_URL para consultar la API.");
    }
    const url = `${environment.apiBaseUrl.replace(/\/$/, "")}/events/`;
    const params = eventQueryParams(filters);
    const response = await apiFetch(`${url}?${params}`, {
      cache: "no-store",
      signal: AbortSignal.timeout(15000),
    });
    if (!response.ok) {
      throw new Error(`La API respondió con estado ${response.status}.`);
    }
    const payload: unknown = await response.json();
    if (!Array.isArray(payload) || !payload.every(isOperationalEvent)) {
      throw new Error("La API devolvió una lista de eventos inválida.");
    }
    return payload.map((event) => ({
      id: event.id,
      title: eventTypeName(event.event_type),
      zone: eventSpatialName(event.source, "zone", event.zone_id),
      rule: `${eventSpatialName(event.source, "rule", event.rule_id)} · v${event.rule_version}`,
      objects: eventSubjects(event),
      source:
        typeof event.source?.filename === "string"
          ? event.source.filename
          : "No informada",
      detailUrl: `/events/${encodeURIComponent(event.id)}`,
      sourceKindLabel: sourceNames[sourceKind(event.source?.kind)],
      confidence: null,
      time: new Date(event.occurred_at).toLocaleString("es-CL", {
        dateStyle: "short",
        timeStyle: "medium",
      }),
      status: "Registrado",
      tone: "accent" as const,
      evidence: eventEvidence(event, environment.apiBaseUrl),
    }));
  }

  // Las demás vistas siguen en modo mock hasta sus propias integraciones.
  getAnalysisOverview(): Promise<AnalysisOverview> {
    return this.mock.getAnalysisOverview();
  }
  getDashboardSummary(): Promise<DashboardSummary> {
    return this.mock.getDashboardSummary();
  }
  listEventCandidates(): Promise<EventCandidate[]> {
    return this.mock.listEventCandidates();
  }
  listOperationalRules(): Promise<OperationalRule[]> {
    return this.mock.listOperationalRules();
  }
  listZones(): Promise<Zone[]> {
    return this.mock.listZones();
  }
}
