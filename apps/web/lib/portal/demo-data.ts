import type {
  ActivityEvent,
  CorrectionService,
  Customer,
  GnssDevice,
  KnowledgeArticle,
  Mountpoint,
  Notification,
  NotificationPreferences,
  NtripConnection,
  NtripCredential,
  NtripSession,
  Organisation,
  PlanOption,
  Subscription,
  SupportCategory,
  UsageRecord,
} from "./types";

export const DEMO_REFERENCE_DATE = "2026-11-30";

export const demoCustomer: Customer = {
  id: "DEMO-CUST-0001",
  fullName: "Amara Okafor",
  email: "amara.okafor@example.com",
  phone: "+234 800 000 0000",
  accountType: "ORGANISATION",
  organisationId: "DEMO-ORG-0001",
  status: "ACTIVE",
  memberSince: "2025-08-14",
  provenance: "DEMO DATA",
};

export const demoOrganisation: Organisation = {
  id: "DEMO-ORG-0001",
  name: "Sahel Geomatics Ltd.",
  registrationNumber: "DEMO-RC-000000",
  sector: "Surveying and geospatial services",
  country: "Nigeria",
  provenance: "DEMO DATA",
};

export const demoSubscription: Subscription = {
  id: "DEMO-SUB-0001",
  planName: "Surveyor Access (placeholder plan)",
  description:
    "Demonstration entitlement for a single survey crew. No commercial service is active under this prototype record.",
  statusLabel: "DEMO — ACTIVE",
  validFrom: "2026-01-01",
  validUntil: "2027-01-01",
  renewalDate: "2027-01-01",
  includedServices: [
    "Single-Base RTK — not provisioned",
    "Network RTK — unavailable",
    "VRS — experimental, not provisioned",
  ],
  deviceLimit: 3,
  provenance: "DEMO DATA",
};

export const demoPlanOptions: PlanOption[] = [
  {
    id: "plan-individual",
    name: "Individual Surveyor",
    audience: "Solo surveyors and field crews",
    description:
      "Intended for a single rover workflow with one registered receiver and standard connection guidance.",
    deviceLimit: "1 registered device",
    features: [
      "Single-Base RTK access intent",
      "NTRIP configuration guidance",
      "Support centre access",
      "Usage visibility",
    ],
    priceLabel: "Pricing to be announced",
    provenance: "DEMO DATA",
  },
  {
    id: "plan-organisation",
    name: "Organisation",
    audience: "Survey firms and geospatial teams",
    description:
      "Intended for teams operating multiple receivers across projects, with organisation-level controls.",
    deviceLimit: "Up to 10 registered devices",
    features: [
      "Single-Base and Network RTK access intent",
      "Organisation member administration",
      "Priority support routing",
      "Consolidated usage reporting",
    ],
    priceLabel: "Pricing to be announced",
    provenance: "DEMO DATA",
  },
  {
    id: "plan-network",
    name: "Network / Research",
    audience: "Network operators and research programmes",
    description:
      "Intended for controlled evaluation of experimental network and VRS correction workflows.",
    deviceLimit: "Custom device allocation",
    features: [
      "Experimental VRS evaluation access",
      "Historical RTCM replay intent",
      "Technical liaison",
      "Research use limitations apply",
    ],
    priceLabel: "Pricing to be announced",
    provenance: "EXPERIMENTAL",
  },
];

export const demoCorrectionServices: CorrectionService[] = [
  {
    id: "single-base",
    name: "Single-Base RTK",
    abbreviation: "SB-RTK",
    description:
      "Corrections generated using observations from an individual reference station.",
    availability: "NOT_PROVISIONED",
    mountpoint: null,
    rtcmFormats: [],
    coverage:
      "Coverage is not published for this account. No validated customer coverage dataset is attached.",
    limitations: [
      "No correction entitlement is provisioned for this demonstration account.",
      "No live correction stream is distributed to customer receivers in CP-01.",
      "Commercial availability requires provisioning, receiver testing and validation.",
    ],
    provenance: "NOT PROVISIONED",
  },
  {
    id: "network-rtk",
    name: "Network RTK",
    abbreviation: "NET-RTK",
    description:
      "Corrections derived from multiple reference stations and network processing.",
    availability: "UNAVAILABLE",
    mountpoint: null,
    rtcmFormats: [],
    coverage:
      "Network coverage is not published. Reference geometry and station availability have not been validated for customer coverage claims.",
    limitations: [
      "The network processing pipeline is not offered as a customer service.",
      "No customer mountpoint or entitlement exists.",
      "Network RTK remains subject to research and validation controls.",
    ],
    provenance: "UNAVAILABLE",
  },
  {
    id: "vrs",
    name: "Virtual Reference Station (VRS)",
    abbreviation: "VRS",
    description:
      "Virtual reference station corrections generated for a rover's approximate location.",
    availability: "EXPERIMENTAL",
    mountpoint: null,
    rtcmFormats: [],
    coverage:
      "Coverage is not offered. Experimental VRS output remains subject to research gate controls and is not a commercial coverage product.",
    limitations: [
      "VRS remains experimental and is not commercially operational.",
      "Operational VRS generation is constrained by the research VRS_GEOMETRY_ONLY gate.",
      "No customer entitlement, mountpoint or receiver compatibility certification exists.",
    ],
    provenance: "EXPERIMENTAL",
  },
];

export const demoMountpoints: Mountpoint[] = [
  {
    id: "DEMO-MP-01",
    name: "DEMO-RTK-01",
    serviceId: "single-base",
    status: "DEMO",
    provenance: "DEMO DATA",
  },
];

export const demoNtripCredential: NtripCredential = {
  server: "ntrip.demo.nlgcp.example",
  port: "2101",
  mountpoint: "DEMO-RTK-01",
  username: "demo.surveyor",
  passwordPlaceholder: "DEMO-NOT-A-SECRET",
  provenance: "DEMO DATA",
};

export const demoNtripConnection: NtripConnection = {
  state: "AWAITING_CONNECTION",
  telemetryAvailable: false,
  lastSuccessfulSessionId: null,
  detail:
    "Placeholder connection settings are present, but no verified NTRIP session telemetry is attached to this prototype.",
  provenance: "NOT CONNECTED",
};

export const demoDevices: GnssDevice[] = [
  {
    id: "DEMO-DEV-0001",
    name: "Lagos Rover 01",
    manufacturer: "Septentrio",
    model: "mosaic-X5",
    receiverType: "Multi-GNSS RTK receiver",
    serialNumber: "DEMO-SN-0001",
    mountpoint: null,
    registeredAt: "2026-10-12",
    lastConnectionAt: null,
    status: "NOT_CONNECTED",
    provenance: "DEMO DATA",
  },
  {
    id: "DEMO-DEV-0002",
    name: "Abuja Base Kit",
    manufacturer: "u-blox",
    model: "ZED-F9P",
    receiverType: "Dual-frequency GNSS receiver",
    serialNumber: "DEMO-SN-0002",
    mountpoint: null,
    registeredAt: "2026-11-04",
    lastConnectionAt: null,
    status: "NOT_CONNECTED",
    provenance: "DEMO DATA",
  },
];

export const demoSessions: NtripSession[] = [
  {
    id: "DEMO-SESSION-1042",
    mountpoint: "DEMO-RTK-01",
    startedAt: "2026-11-28T08:12:00Z",
    endedAt: "2026-11-28T08:47:00Z",
    durationSeconds: 2100,
    bytesTransferred: 12_400_000,
    result: "COMPLETED",
    errorCode: null,
    provenance: "DEMO DATA",
  },
  {
    id: "DEMO-SESSION-1039",
    mountpoint: "DEMO-RTK-01",
    startedAt: "2026-11-27T14:05:00Z",
    endedAt: "2026-11-27T14:52:00Z",
    durationSeconds: 2820,
    bytesTransferred: 18_900_000,
    result: "COMPLETED",
    errorCode: null,
    provenance: "DEMO DATA",
  },
  {
    id: "DEMO-SESSION-1036",
    mountpoint: "DEMO-RTK-01",
    startedAt: "2026-11-26T09:30:00Z",
    endedAt: "2026-11-26T09:30:00Z",
    durationSeconds: 0,
    bytesTransferred: 0,
    result: "AUTHENTICATION_FAILED",
    errorCode: "DEMO_AUTH_REJECTED",
    provenance: "DEMO DATA",
  },
  {
    id: "DEMO-SESSION-1031",
    mountpoint: "DEMO-RTK-01",
    startedAt: "2026-11-24T07:45:00Z",
    endedAt: "2026-11-24T08:15:00Z",
    durationSeconds: 1800,
    bytesTransferred: 9_800_000,
    result: "DISCONNECTED",
    errorCode: "DEMO_STREAM_TIMEOUT",
    provenance: "DEMO DATA",
  },
  {
    id: "DEMO-SESSION-1026",
    mountpoint: "DEMO-RTK-01",
    startedAt: "2026-11-21T11:00:00Z",
    endedAt: "2026-11-21T12:10:00Z",
    durationSeconds: 4200,
    bytesTransferred: 24_200_000,
    result: "COMPLETED",
    errorCode: null,
    provenance: "DEMO DATA",
  },
  {
    id: "DEMO-SESSION-1021",
    mountpoint: "DEMO-RTK-01",
    startedAt: "2026-11-18T16:20:00Z",
    endedAt: "2026-11-18T16:22:00Z",
    durationSeconds: 120,
    bytesTransferred: 320_000,
    result: "SERVICE_UNAVAILABLE",
    errorCode: "DEMO_SERVICE_UNAVAILABLE",
    provenance: "DEMO DATA",
  },
  {
    id: "DEMO-SESSION-1014",
    mountpoint: "DEMO-RTK-01",
    startedAt: "2026-11-12T08:00:00Z",
    endedAt: "2026-11-12T08:55:00Z",
    durationSeconds: 3300,
    bytesTransferred: 17_500_000,
    result: "COMPLETED",
    errorCode: null,
    provenance: "DEMO DATA",
  },
  {
    id: "DEMO-SESSION-1002",
    mountpoint: "DEMO-RTK-01",
    startedAt: "2026-11-03T10:00:00Z",
    endedAt: "2026-11-03T10:42:00Z",
    durationSeconds: 2520,
    bytesTransferred: 11_100_000,
    result: "COMPLETED",
    errorCode: null,
    provenance: "DEMO DATA",
  },
];

export const demoUsageRecords: UsageRecord[] = [
  {
    date: "2026-11-24",
    sessionCount: 1,
    durationSeconds: 1800,
    bytesTransferred: 9_800_000,
    provenance: "DEMO DATA",
  },
  {
    date: "2026-11-25",
    sessionCount: 0,
    durationSeconds: 0,
    bytesTransferred: 0,
    provenance: "DEMO DATA",
  },
  {
    date: "2026-11-26",
    sessionCount: 1,
    durationSeconds: 0,
    bytesTransferred: 0,
    provenance: "DEMO DATA",
  },
  {
    date: "2026-11-27",
    sessionCount: 1,
    durationSeconds: 2820,
    bytesTransferred: 18_900_000,
    provenance: "DEMO DATA",
  },
  {
    date: "2026-11-28",
    sessionCount: 1,
    durationSeconds: 2100,
    bytesTransferred: 12_400_000,
    provenance: "DEMO DATA",
  },
  {
    date: "2026-11-29",
    sessionCount: 0,
    durationSeconds: 0,
    bytesTransferred: 0,
    provenance: "DEMO DATA",
  },
  {
    date: "2026-11-30",
    sessionCount: 0,
    durationSeconds: 0,
    bytesTransferred: 0,
    provenance: "DEMO DATA",
  },
];

export const demoRecentActivity: ActivityEvent[] = [
  {
    id: "DEMO-ACT-0006",
    kind: "CONNECTION_ERROR",
    title: "NTRIP authentication failure recorded",
    detail:
      "Demonstration session DEMO-SESSION-1036 ended with DEMO_AUTH_REJECTED. No live authentication system is connected.",
    occurredAt: "2026-11-26T09:30:00Z",
    provenance: "DEMO DATA",
  },
  {
    id: "DEMO-ACT-0005",
    kind: "NTRIP_SESSION",
    title: "NTRIP session completed",
    detail:
      "Demonstration session DEMO-SESSION-1042 ran for 35 minutes on mountpoint DEMO-RTK-01.",
    occurredAt: "2026-11-28T08:47:00Z",
    provenance: "DEMO DATA",
  },
  {
    id: "DEMO-ACT-0004",
    kind: "SERVICE",
    title: "VRS remains experimental",
    detail:
      "Virtual Reference Station access is described as experimental and is not provisioned on this account.",
    occurredAt: "2026-11-20T10:00:00Z",
    provenance: "EXPERIMENTAL",
  },
  {
    id: "DEMO-ACT-0003",
    kind: "SUBSCRIPTION",
    title: "Placeholder subscription recorded",
    detail:
      "Demonstration entitlement Surveyor Access is valid until 2027-01-01. No billing system is connected.",
    occurredAt: "2026-11-18T12:00:00Z",
    provenance: "DEMO DATA",
  },
  {
    id: "DEMO-ACT-0002",
    kind: "ACCOUNT",
    title: "Demonstration account loaded",
    detail:
      "Customer portal demonstration state was initialised for Amara Okafor / Sahel Geomatics Ltd.",
    occurredAt: "2026-11-15T09:15:00Z",
    provenance: "DEMO DATA",
  },
  {
    id: "DEMO-ACT-0001",
    kind: "ACCOUNT",
    title: "Device registered in local demonstration state",
    detail: "Lagos Rover 01 was added to the prototype device register.",
    occurredAt: "2026-10-12T13:30:00Z",
    provenance: "DEMO DATA",
  },
];

export const demoNotifications: Notification[] = [
  {
    id: "DEMO-NOT-0003",
    title: "VRS access remains experimental",
    body: "Virtual Reference Station corrections are not commercially operational and are not provisioned for this account.",
    createdAt: "2026-11-28T09:00:00Z",
    category: "SERVICE",
    read: false,
    provenance: "EXPERIMENTAL",
  },
  {
    id: "DEMO-NOT-0002",
    title: "NTRIP configuration needs review",
    body: "Placeholder connection settings are available. No active NTRIP session telemetry has been received.",
    createdAt: "2026-11-27T08:30:00Z",
    category: "ACCOUNT",
    read: false,
    provenance: "NOT CONNECTED",
  },
  {
    id: "DEMO-NOT-0001",
    title: "Billing integration is not connected",
    body: "Subscription and payment history are demonstration records only. Pricing is to be announced.",
    createdAt: "2026-11-24T11:10:00Z",
    category: "SYSTEM",
    read: false,
    provenance: "UNAVAILABLE",
  },
];

export const demoNotificationPreferences: NotificationPreferences = {
  serviceNotices: true,
  connectionAlerts: true,
  supportUpdates: true,
  productAnnouncements: false,
  provenance: "DEMO DATA",
};

export const demoKnowledgeArticles: KnowledgeArticle[] = [
  {
    id: "kb-ntrip-receiver",
    category: "NTRIP",
    title: "How to configure NTRIP on a GNSS receiver",
    summary:
      "A generic checklist for pointing a compatible rover at an NTRIP caster and confirming RTCM reception.",
    body: [
      "Open the receiver or controller communication settings and locate the NTRIP client or RTK correction stream configuration.",
      "Select the NTRIP client option, then enter the server address, port, mountpoint, username and password supplied for your account.",
      "Apply the settings and connect. Verify that correction data is arriving before expecting an RTK solution.",
      "Confirm the rover changes from SINGLE to FLOAT or FIX. Menu names and field labels vary between manufacturers.",
    ],
    provenance: "DEMO DATA",
  },
  {
    id: "kb-rtk-states",
    category: "RTK",
    title: "Understanding RTK FIX, FLOAT and SINGLE",
    summary:
      "What the common RTK solution states mean and why FIX is not guaranteed by a connection alone.",
    body: [
      "SINGLE indicates a standalone positioning solution without resolved carrier-phase ambiguities.",
      "FLOAT indicates that corrections are being used but the ambiguity resolution is not yet integer-fixed.",
      "FIX indicates an integer ambiguity solution. It must still be judged against environment, geometry and correction quality.",
      "A correction stream connection does not prove positioning quality. Receiver logs and independent checks remain necessary.",
    ],
    provenance: "DEMO DATA",
  },
  {
    id: "kb-ntrip-problems",
    category: "TROUBLESHOOTING",
    title: "Common NTRIP connection problems",
    summary:
      "A short diagnostic sequence for authentication failures, rejected mountpoints and stalled streams.",
    body: [
      "Check the server address, port, mountpoint and credentials exactly as provided; hostnames and mountpoints are case-sensitive.",
      "Distinguish an authentication rejection from an unreachable server or a mountpoint that does not exist.",
      "Inspect the receiver correction-status screen for stream bytes, correction age and message types.",
      "Record the session start time, receiver model and any error message before contacting support.",
    ],
    provenance: "DEMO DATA",
  },
  {
    id: "kb-correction-age",
    category: "RTK",
    title: "Understanding correction age",
    summary:
      "Why correction latency matters and how to read the correction-age value on a rover.",
    body: [
      "Correction age is the time between the reference observation used for a correction and the rover epoch.",
      "Increasing age generally reduces the relevance of atmospheric and orbit corrections.",
      "Age should be read from receiver telemetry, not inferred from account or connection status.",
      "Acceptable thresholds are receiver and service dependent and must not be assumed for NLGCP until validated.",
    ],
    provenance: "DEMO DATA",
  },
  {
    id: "kb-receiver-compatibility",
    category: "RECEIVERS",
    title: "GNSS receiver compatibility",
    summary:
      "What to verify before assuming a receiver can use a correction stream.",
    body: [
      "Confirm that the receiver supports NTRIP client operation or that the controller can provide NTRIP corrections.",
      "Confirm the receiver supports the RTCM message types carried by the intended stream.",
      "Confirm the receiver can track the supported satellite constellations and signals.",
      "NLGCP has not certified commercial receiver compatibility. Manufacturer documentation and controlled testing are required.",
    ],
    provenance: "DEMO DATA",
  },
  {
    id: "kb-poor-rtk",
    category: "TROUBLESHOOTING",
    title: "Troubleshooting poor RTK positioning",
    summary:
      "A practical order of checks when corrections are arriving but the solution is unstable.",
    body: [
      "Check satellite visibility, obstruction and multipath conditions before changing service settings.",
      "Review correction age, RTCM message continuity and receiver warning flags.",
      "Compare the rover position against a known point using an appropriate independent method.",
      "Do not treat a FIX indicator as proof of accuracy; verify against survey control where possible.",
    ],
    provenance: "DEMO DATA",
  },
];

export const supportCategories: { value: SupportCategory; label: string }[] = [
  { value: "NTRIP_CONNECTION", label: "NTRIP connection" },
  { value: "RTK_POSITIONING", label: "RTK positioning" },
  { value: "RECEIVER_COMPATIBILITY", label: "Receiver compatibility" },
  { value: "ACCOUNT_BILLING", label: "Account and billing" },
  { value: "OTHER", label: "Other" },
];

export const connectionStateDefinitions: {
  state: NtripConnection["state"];
  label: string;
  description: string;
}[] = [
  {
    state: "NOT_CONFIGURED",
    label: "Not configured",
    description: "No NTRIP server, mountpoint or credential record exists.",
  },
  {
    state: "AWAITING_CONNECTION",
    label: "Awaiting connection",
    description: "Configuration exists, but no verified session telemetry is available.",
  },
  {
    state: "CONNECTED",
    label: "Connected",
    description: "An active NTRIP session is confirmed by session telemetry.",
  },
  {
    state: "DISCONNECTED",
    label: "Disconnected",
    description: "A session ended or the stream is no longer present.",
  },
  {
    state: "AUTHENTICATION_FAILED",
    label: "Authentication failed",
    description: "The caster rejected the session credential.",
  },
  {
    state: "SERVICE_UNAVAILABLE",
    label: "Service unavailable",
    description: "The mountpoint or correction service cannot currently be served.",
  },
];
