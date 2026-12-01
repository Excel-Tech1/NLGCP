/**
 * Strict TypeScript response models for the 12 verified read-only NLGCP
 * FastAPI control-plane endpoints (apps/api/src/nlgcp_api/{main,v1_router}.py).
 */

export interface LivenessResponse {
  status: string;
  service: string;
}

export interface EventBusStats {
  schema_version: string;
  retained: number;
  max_retained: number;
  published_total: number;
  evicted_total: number;
  handler_errors_total: number;
  subscriber_prefixes?: string[];
}

export interface HealthSummaryResponse {
  timestamp_utc: string;
  service: string;
  process_health: string;
  control_plane_separated_from_correction_plane: boolean;
  caster_status: string;
  database_status: string;
  nats_status: string;
  ingestor_status: string;
  event_bus_stats: EventBusStats | null;
  scientific_validity: string;
  operational_approved: boolean;
}

export interface StationEpochRecord {
  epoch_window: string | null;
  reference_frame: string | null;
  coordinate_epoch: string | null;
  verification_status: string | null;
  truth_ready: boolean;
  ecef_x_m: string | null;
  ecef_y_m: string | null;
  ecef_z_m: string | null;
  antenna_type: string | null;
  receiver_type: string | null;
}

export interface StationRecord {
  station_id: string;
  live_stream_connected: boolean;
  scientific_validity: string;
  epochs: StationEpochRecord[];
}

export interface StationsResponse {
  count: number;
  live_cors_ingestion_status: string;
  stations: StationRecord[];
}

export interface CorrectionEngineStatusResponse {
  timestamp_utc: string;
  decision_policy_version: string;
  phase6_operational_spatial_default: string;
  phase6_experimental_interior_candidate?: string;
  phase7_operational_vrs_mode: string;
  operational_vrs_permitted: boolean;
  operational_approved: boolean;
  operational_classification_policy: string;
  active_blockers: string[];
}

export interface RtcmMessageFamilyRecord {
  family_id: string;
  message_numbers: number[];
  description: string;
  status: string;
  definition_provenance: string;
  encoder_key: string | null;
}

export interface RtcmGenerationCounters {
  requests_total: number;
  frames_encoded_total: number;
  admission_blocked_total: number;
}

export interface RtcmStatsResponse {
  timestamp_utc: string;
  operational_approved: boolean;
  counters: RtcmGenerationCounters;
  message_families: RtcmMessageFamilyRecord[];
}

export interface CasterFiveDimensionHealth {
  SERVICE_HEALTH?: string;
  CONNECTION_HEALTH?: string;
  STREAM_HEALTH?: string;
  RTCM_FRAME_HEALTH?: string;
  SCIENTIFIC_READINESS?: string;
  [dimension: string]: string | undefined;
}

export interface CasterStatusResponse {
  attached: boolean;
  caster_status: string;
  network_boundary: string;
  operational_approved: boolean;
  listen_host?: string;
  listen_port?: number;
  active_clients?: number;
  authenticated_clients_total?: number;
  failed_auth_attempts?: number;
  requested_mountpoints?: Record<string, number>;
  bytes_transmitted?: number;
  bytes_received?: number;
  rtcm_frames_transmitted?: number;
  rtcm_frames_received?: number;
  message_types_observed?: Record<string, number>;
  crc_failures?: number;
  rejected_frames?: number;
  queue_overflow_drops?: number;
  connection_errors?: number;
  last_stream_activity_utc?: string | null;
  health?: CasterFiveDimensionHealth;
}

export interface CasterClientSession {
  client_id: string;
  mountpoint: string;
  ntrip_version: string;
  connected_utc?: string;
  frames_sent: number;
}

export interface CasterClientsResponse {
  active_count: number;
  sessions: CasterClientSession[];
}

export interface CasterMountpointRecord {
  name: string;
  identifier?: string;
  format: string;
  format_details?: string;
  nav_system: string;
  synthetic_only: boolean;
  experimental_vrs_only: boolean;
  operational_approved: boolean;
}

export interface CasterMountpointsResponse {
  attached: boolean;
  mountpoints: CasterMountpointRecord[];
}

export interface SecurityFindingsSummary {
  open: number;
  total: number;
}

export interface DiagnosticsSummaryResponse {
  timestamp_utc: string;
  control_plane_health: string;
  caster_health: CasterFiveDimensionHealth;
  security_findings_summary: SecurityFindingsSummary;
}

export interface DiagnosticFaultEvent {
  timestamp_utc: string;
  event_type: string;
  reason_code: string;
  detail: string;
}

export interface DiagnosticsErrorsResponse {
  count: number;
  limit: number;
  events: DiagnosticFaultEvent[];
}

export interface ScientificReadinessResponse {
  timestamp_utc: string;
  operational_approved: boolean;
  operational_classification: string;
  gates: Record<string, string>;
  security_findings: SecurityFindingsSummary;
  notice: string;
}

export type EndpointErrorKind =
  | "http_error"
  | "timeout"
  | "network_error"
  | "parse_error"
  | "aborted";

export interface EndpointResult<T> {
  endpoint: string;
  ok: boolean;
  data: T | null;
  statusCode: number | null;
  errorKind: EndpointErrorKind | null;
  errorMessage: string | null;
  latencyMs: number | null;
  fetchedAtUtc: string;
}

export interface TelemetrySnapshot {
  apiBaseUrl: string;
  liveness: EndpointResult<LivenessResponse>;
  health: EndpointResult<HealthSummaryResponse>;
  stations: EndpointResult<StationsResponse>;
  engine: EndpointResult<CorrectionEngineStatusResponse>;
  rtcm: EndpointResult<RtcmStatsResponse>;
  casterStatus: EndpointResult<CasterStatusResponse>;
  mountpoints: EndpointResult<CasterMountpointsResponse>;
  clients: EndpointResult<CasterClientsResponse>;
  diagnostics: EndpointResult<DiagnosticsSummaryResponse>;
  errors: EndpointResult<DiagnosticsErrorsResponse>;
  readiness: EndpointResult<ScientificReadinessResponse>;
  lastAttemptUtc: string | null;
  lastSuccessfulApiUpdateUtc: string | null;
  lastDataReceivedUtc: string | null;
  endpointSuccessCount: number;
  endpointTotalCount: number;
  medianApiLatencyMs: number | null;
}

export type SystemState = "HEALTHY" | "DEGRADED" | "UNAVAILABLE" | "BLOCKED" | "UNKNOWN";

export type ProvenanceClass =
  | "VERIFIED_ARCHIVE"
  | "SYNTHETIC"
  | "RECORDED_REPLAY"
  | "LOCAL_LOOPBACK"
  | "LIVE_EXTERNAL"
  | "RESEARCH_ONLY"
  | "UNVERIFIED"
  | "UNKNOWN";
