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

export type ReplayState =
  | "IDLE"
  | "LOADING"
  | "RUNNING"
  | "PAUSED"
  | "STOPPING"
  | "STOPPED"
  | "COMPLETED"
  | "ERROR";

export interface ReplayDatasetSummary {
  dataset_id: string;
  label: string;
  historical_date: string;
  reference_frame: string;
  source_file_name: string;
  expected_sha256: string | null;
  verified_sha256?: string | null;
  source_size_bytes?: number;
  mountpoint: string;
  target_station: string;
  reference_stations: string[];
  anchor_station: string;
  archive_dataset_id: string;
  scientific_notice: string;
  synthetic_data: boolean;
}

export interface ReplayProgress {
  frames_replayed: number;
  total_frames: number;
  progress_pct: number;
  bytes_replayed: number;
}

export interface ReplayLogEntry {
  timestamp_utc: string;
  code: string;
  message: string;
}

export interface ReplayCasterSummary {
  attached: boolean;
  caster_status: string;
  active_clients: number;
  rtcm_frames_received: number;
  rtcm_frames_transmitted: number;
  crc_failures: number;
  network_boundary: string;
}

export interface ReplayEventBusSummary {
  attached: boolean;
  events_published: number;
}

export interface ReplayStatusResponse {
  timestamp_utc: string;
  attached: boolean;
  session_id: string | null;
  replay_state: ReplayState | string;
  source_classification: string;
  safety_notice: string;
  live_cors: boolean;
  operational_approved: boolean;
  selected_dataset: ReplayDatasetSummary | null;
  available_datasets: ReplayDatasetSummary[];
  started_at_utc: string | null;
  completed_or_stopped_at_utc: string | null;
  last_frame_published_utc: string | null;
  first_historical_timestamp_utc: string | null;
  last_historical_timestamp_utc: string | null;
  current_historical_timestamp_utc: string | null;
  replay_speed: number;
  loop_enabled: boolean;
  progress: ReplayProgress;
  stations: string[];
  message_type_counts: Record<string, number>;
  caster: ReplayCasterSummary;
  event_bus: ReplayEventBusSummary;
  caster_frames_published: number;
  errors: ReplayLogEntry[];
  warnings: ReplayLogEntry[];
}

export type ProcessingState =
  | "IDLE"
  | "VALIDATING_DATASET"
  | "QUEUED"
  | "RUNNING"
  | "COMPLETED"
  | "FAILED"
  | "CORRECTION_GENERATION_COMPLETED"
  | "CORRECTION_GENERATION_FAILED";

export interface ProcessingDatasetSummary {
  dataset_id: string;
  label: string;
  observation_date: string;
  year: number;
  doy: number;
  reference_frame: string;
  coordinate_epoch: string;
  archive_dataset_id: string;
  nav_file_name: string;
  nav_rinex_version: string;
  constellations_supported: string[];
  frequencies_supported: string[];
  default_reference_station: string;
  default_secondary_station: string;
  scientific_notice: string;
  synthetic_data: boolean;
}

export interface ProcessingGeneratedCorrectionSummary {
  stream_id: string;
  mode: string;
  data_classification: string;
  output_classification: string;
  operational_approved: boolean;
  rtcm_file_name: string;
  stream_sha256: string;
  stream_bytes_len: number;
  frame_count: number;
  message_families: string[];
  message_type_counts: Record<string, number>;
  first_historical_epoch_utc: string;
  last_historical_epoch_utc: string;
  caster_frames_published: number;
  validation: {
    passed: boolean;
    total_frames: number;
    spec_decoder?: {
      passed: boolean;
      arp_ecef_error_m: number | null;
      reference_station_indicator_match: boolean;
    };
    rtklib_convbin?: {
      executed: boolean;
      passed: boolean;
      decoded_epochs?: number;
    };
  };
}

export interface ProcessingRunSummary {
  run_id: string;
  status: ProcessingState | string;
  dataset_id: string;
  observation_date: string;
  reference_frame: string;
  processing_mode: string;
  reference_station_id: string | null;
  secondary_station_id: string | null;
  started_at_utc: string;
  completed_at_utc: string;
  duration_s: number;
  config_sha256: string;
  stage_statuses: Record<string, string>;
  qc_summary: Record<
    string,
    {
      classification: string;
      epochs_observed: number;
      availability_percent: number;
    }
  >;
  rtklib_baseline: {
    executed: boolean;
    engine_tag: string;
    return_code: number;
    epochs_solved: number;
    fix_epochs: number;
    float_epochs: number;
    single_epochs: number;
  } | null;
  generated_corrections: ProcessingGeneratedCorrectionSummary | null;
  warnings: string[];
  errors: string[];
}

export interface PersistedRunSummary {
  run_id: string | null;
  status: string | null;
  dataset_id: string | null;
  completed_at_utc: string | null;
  duration_s: number | null;
  config_sha256: string | null;
  rtklib_epochs_solved: number | null;
  rtklib_fix_epochs: number | null;
  available_files: string[];
}

export interface ProcessingRunsResponse {
  timestamp_utc: string;
  runs: PersistedRunSummary[];
  operational_approved: boolean;
  operational_classification: string;
}

export interface ProcessingStatusResponse {
  timestamp_utc: string;
  attached: boolean;
  processing_state: ProcessingState | string;
  active_run_id: string | null;
  pipeline_classification: string;
  correction_classification: string;
  safety_notice: string;
  live_cors: boolean;
  operational_approved: boolean;
  engine: {
    pipeline_version: string;
    rtklib_tag: string;
    rtklib_commit: string;
  };
  available_datasets: ProcessingDatasetSummary[];
  latest_run: ProcessingRunSummary | null;
  recent_runs: ProcessingRunSummary[];
  total_runs_recorded: number;
  event_bus: {
    attached: boolean;
    events_emitted: number;
  };
  caster: {
    attached: boolean;
    frames_published: number;
  };
  warnings: ReplayLogEntry[];
  errors: ReplayLogEntry[];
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
  replay: EndpointResult<ReplayStatusResponse>;
  processing: EndpointResult<ProcessingStatusResponse>;
  infrastructure: EndpointResult<InfrastructureStatusResponse>;
  runtime: EndpointResult<RuntimeStatusResponse>;
  network: EndpointResult<NetworkStatusResponse>;
  stationsHealth: EndpointResult<StationsHealthResponse>;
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

/* --- 2026 Master Engineering Programme endpoints (read-only) --- */

export interface StationHealthRecord {
  station_id: string;
  classification: string;
  health: string;
  live_stream_connected: boolean;
  last_seen_utc: string | null;
  data_freshness: string;
  constellation_availability: string;
  epoch_count: number;
  reference_frames: string[];
  truth_ready_any: boolean;
  scientific_validity: string | null;
}

export interface StationsHealthResponse {
  timestamp_utc: string;
  count: number;
  live_cors_ingestion_status: string;
  stations: StationHealthRecord[];
  operational_approved: boolean;
}

export interface InfrastructureProbe {
  name: string;
  status: string;
  detail: string;
  latency_ms: number | null;
  operational_approved: boolean;
  endpoint?: string;
  server_name?: string;
  server_version?: string;
  service?: string;
  table_counts?: Record<string, number>;
}

export interface InfrastructureStatusResponse {
  timestamp_utc: string;
  probes: InfrastructureProbe[];
  connected: string[];
  configured_count: number;
  note: string;
  operational_approved: boolean;
}

export interface ArchitectureComponent {
  id: string;
  name: string;
  technology: string;
  maturity: string;
  validation: string;
  dependencies: string[];
  interface: string;
}

export interface ArchitectureFlow {
  from: string;
  to: string;
  label: string;
}

export interface ArchitectureResponse {
  timestamp_utc: string;
  components: ArchitectureComponent[];
  flows: ArchitectureFlow[];
  operational_approved: boolean;
  note: string;
}

export interface ExperimentRecord {
  experiment_id: string | null;
  title: string | null;
  milestone: string | null;
  status: string | null;
  data_classification: string | null;
  datasets: string[];
  validation_highest_level: string | null;
  reproducibility_status: string | null;
  summary_results: string | null;
}

export interface ExperimentsResponse {
  timestamp_utc: string;
  count: number;
  experiments: ExperimentRecord[];
  operational_approved: boolean;
}

export interface RoverStatusResponse {
  timestamp_utc: string;
  software_rover: {
    status: string;
    engine: string;
    evidence_run: string;
    full_day_runs: number;
    guard_accepted_fix_epochs: number;
    false_fix_escapes: number;
    phase14d_regression_parity_h_mm: { static: number; kinematic: number };
    classification: string;
  };
  physical_rover: { status: string; validation: string };
  live_cors: boolean;
  operational_approved: boolean;
  operational_classification: string;
  notice: string;
}

export interface RuntimeStatusResponse {
  timestamp_utc: string;
  state: string;
  reason: string;
  caster: string;
  replay: string;
  processing: string;
  processing_reason?: string;
  control_enabled: boolean;
  operational_approved: boolean;
  operational_classification: string;
}

export interface NetworkStatusResponse {
  timestamp_utc: string;
  attached: boolean;
  status: string;
  reason?: string;
  mode?: string;
  allow_experimental?: boolean;
  spatial_method?: string;
  catalogue_stations?: number;
  observed_stations?: number;
  classification: string;
  operational_approved: boolean;
  operational_classification?: string;
}

export interface Phase14eStatusResponse {
  timestamp_utc: string;
  attached: boolean;
  status: string;
  run_id: string | null;
  constellations_active: string[];
  roti_status: string;
  dop_status: string;
  live_cors: boolean;
  operational_approved: boolean;
  operational_classification: string;
  network_boundary: string;
  physical_receiver_validation: string;
  experiments: Record<string, unknown>;
}

export interface SecurityFindingRecord {
  security_id: string | null;
  severity: string | null;
  area: string | null;
  status: string | null;
  summary: string | null;
  blocks_non_loopback_deployment: boolean | null;
  current_lab_mitigation: string | null;
}

export interface SecurityFindingsResponse {
  timestamp_utc: string;
  audit_date: string | null;
  count: number;
  open_count: number;
  findings: SecurityFindingRecord[];
  operational_approved: boolean;
  operational_classification: string;
  note: string;
}

export interface DatasetRecord {
  dataset_id: string | null;
  name: string | null;
  dataset_type: string | null;
  source_classification: string | null;
  source_provider: string | null;
  immutable_source: boolean | null;
  integrity_sha256: string | null;
  availability: string | boolean | null;
}

export interface DatasetsResponse {
  timestamp_utc: string;
  count: number;
  datasets: DatasetRecord[];
  operational_approved: boolean;
}
