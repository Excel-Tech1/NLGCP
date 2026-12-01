export type ProvenanceLabel =
  | "DEMO DATA"
  | "HISTORICAL DATA REPLAY"
  | "EXPERIMENTAL"
  | "UNAVAILABLE"
  | "NOT CONNECTED"
  | "NOT PROVISIONED";

export type AccountType = "INDIVIDUAL_SURVEYOR" | "ORGANISATION";
export type AccountStatus = "ACTIVE" | "PENDING" | "SUSPENDED";

export type AvailabilityState =
  | "AVAILABLE"
  | "UNAVAILABLE"
  | "EXPERIMENTAL"
  | "NOT_PROVISIONED"
  | "RESEARCH_ONLY";

export type ConnectionState =
  | "NOT_CONFIGURED"
  | "AWAITING_CONNECTION"
  | "CONNECTED"
  | "DISCONNECTED"
  | "AUTHENTICATION_FAILED"
  | "SERVICE_UNAVAILABLE";

export type SessionResult =
  | "COMPLETED"
  | "DISCONNECTED"
  | "AUTHENTICATION_FAILED"
  | "SERVICE_UNAVAILABLE";

export type DeviceStatus = "NOT_CONNECTED" | "CONNECTED" | "DISABLED";

export type SupportPriority = "LOW" | "NORMAL" | "HIGH" | "URGENT";

export type SupportCategory =
  | "NTRIP_CONNECTION"
  | "RTK_POSITIONING"
  | "RECEIVER_COMPATIBILITY"
  | "ACCOUNT_BILLING"
  | "OTHER";

export interface Customer {
  id: string;
  fullName: string;
  email: string;
  phone: string;
  accountType: AccountType;
  organisationId: string | null;
  status: AccountStatus;
  memberSince: string;
  provenance: ProvenanceLabel;
}

export interface Organisation {
  id: string;
  name: string;
  registrationNumber: string;
  sector: string;
  country: string;
  provenance: ProvenanceLabel;
}

export interface Subscription {
  id: string;
  planName: string;
  description: string;
  statusLabel: string;
  validFrom: string;
  validUntil: string;
  renewalDate: string;
  includedServices: string[];
  deviceLimit: number;
  provenance: ProvenanceLabel;
}

export interface PlanOption {
  id: string;
  name: string;
  audience: string;
  description: string;
  deviceLimit: string;
  features: string[];
  priceLabel: string;
  provenance: ProvenanceLabel;
}

export interface CorrectionService {
  id: "single-base" | "network-rtk" | "vrs";
  name: string;
  abbreviation: string;
  description: string;
  availability: AvailabilityState;
  mountpoint: string | null;
  rtcmFormats: string[];
  coverage: string;
  limitations: string[];
  provenance: ProvenanceLabel;
}

export interface Mountpoint {
  id: string;
  name: string;
  serviceId: string;
  status: "DEMO" | "NOT_PROVISIONED";
  provenance: ProvenanceLabel;
}

export interface NtripCredential {
  server: string;
  port: string;
  mountpoint: string;
  username: string;
  passwordPlaceholder: string;
  provenance: ProvenanceLabel;
}

export interface NtripConnection {
  state: ConnectionState;
  telemetryAvailable: boolean;
  lastSuccessfulSessionId: string | null;
  detail: string;
  provenance: ProvenanceLabel;
}

export interface GnssDevice {
  id: string;
  name: string;
  manufacturer: string;
  model: string;
  receiverType: string;
  serialNumber: string;
  mountpoint: string | null;
  registeredAt: string;
  lastConnectionAt: string | null;
  status: DeviceStatus;
  provenance: ProvenanceLabel;
}

export interface NtripSession {
  id: string;
  mountpoint: string;
  startedAt: string;
  endedAt: string;
  durationSeconds: number;
  bytesTransferred: number;
  result: SessionResult;
  errorCode: string | null;
  provenance: ProvenanceLabel;
}

export interface UsageRecord {
  date: string;
  sessionCount: number;
  durationSeconds: number;
  bytesTransferred: number;
  provenance: ProvenanceLabel;
}

export interface SupportTicket {
  id: string;
  reference: string;
  category: SupportCategory;
  priority: SupportPriority;
  subject: string;
  description: string;
  relatedDeviceId: string | null;
  relatedSessionId: string | null;
  createdAt: string;
  status: "SUBMITTED LOCALLY";
  provenance: ProvenanceLabel;
}

export interface Notification {
  id: string;
  title: string;
  body: string;
  createdAt: string;
  category: "SERVICE" | "ACCOUNT" | "SUPPORT" | "SYSTEM";
  read: boolean;
  provenance: ProvenanceLabel;
}

export interface NotificationPreferences {
  serviceNotices: boolean;
  connectionAlerts: boolean;
  supportUpdates: boolean;
  productAnnouncements: boolean;
  provenance: ProvenanceLabel;
}

export interface KnowledgeArticle {
  id: string;
  category: "NTRIP" | "RTK" | "RECEIVERS" | "TROUBLESHOOTING";
  title: string;
  summary: string;
  body: string[];
  provenance: ProvenanceLabel;
}

export interface ActivityEvent {
  id: string;
  kind: "NTRIP_SESSION" | "ACCOUNT" | "SUBSCRIPTION" | "SERVICE" | "CONNECTION_ERROR";
  title: string;
  detail: string;
  occurredAt: string;
  provenance: ProvenanceLabel;
}

export interface DemoPortalState {
  devices: GnssDevice[];
  tickets: SupportTicket[];
  notifications: Notification[];
  preferences: NotificationPreferences;
  selectedServiceId: string | null;
}

export interface DeviceInput {
  name: string;
  manufacturer: string;
  model: string;
  receiverType: string;
  serialNumber: string;
  mountpoint: string;
}

export interface SupportTicketInput {
  category: SupportCategory;
  priority: SupportPriority;
  subject: string;
  description: string;
  relatedDeviceId: string;
  relatedSessionId: string;
}
