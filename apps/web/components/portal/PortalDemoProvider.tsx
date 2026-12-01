"use client";

import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import {
  demoDevices,
  demoNotificationPreferences,
  demoNotifications,
} from "../../lib/portal/demo-data";
import type {
  DemoPortalState,
  DeviceInput,
  GnssDevice,
  Notification,
  NotificationPreferences,
  SupportTicket,
  SupportTicketInput,
} from "../../lib/portal/types";

interface DemoPortalContextValue extends DemoPortalState {
  addDevice: (input: DeviceInput) => GnssDevice;
  updateDevice: (id: string, input: DeviceInput) => void;
  removeDevice: (id: string) => void;
  submitSupportTicket: (input: SupportTicketInput) => SupportTicket;
  selectService: (id: string) => void;
  markNotificationRead: (id: string) => void;
  markAllNotificationsRead: () => void;
  updatePreferences: (preferences: NotificationPreferences) => void;
}

const DemoPortalContext = createContext<DemoPortalContextValue | null>(null);

function nextNumericId(prefix: string, ids: string[]): number {
  const values = ids
    .map((id) => Number.parseInt(id.replace(/\D/g, ""), 10))
    .filter((value) => Number.isFinite(value));
  return Math.max(0, ...values) + 1;
}

export function PortalDemoProvider({ children }: { children: ReactNode }) {
  const [devices, setDevices] = useState<GnssDevice[]>(() =>
    demoDevices.map((device) => ({ ...device })),
  );
  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [notifications, setNotifications] = useState<Notification[]>(() =>
    demoNotifications.map((notification) => ({ ...notification })),
  );
  const [preferences, setPreferences] = useState<NotificationPreferences>(
    demoNotificationPreferences,
  );
  const [selectedServiceId, setSelectedServiceId] = useState<string | null>(null);
  const deviceIdRef = useRef(
    nextNumericId(
      "DEMO-DEV-",
      demoDevices.map((device) => device.id),
    ),
  );
  const ticketIdRef = useRef(1);

  const addDevice = useCallback((input: DeviceInput): GnssDevice => {
    const now = new Date();
    const device: GnssDevice = {
      id: `DEMO-DEV-${String(deviceIdRef.current).padStart(4, "0")}`,
      name: input.name.trim(),
      manufacturer: input.manufacturer.trim(),
      model: input.model.trim(),
      receiverType: input.receiverType.trim(),
      serialNumber: input.serialNumber.trim(),
      mountpoint: input.mountpoint.trim() || null,
      registeredAt: now.toISOString().slice(0, 10),
      lastConnectionAt: null,
      status: "NOT_CONNECTED",
      provenance: "DEMO DATA",
    };
    deviceIdRef.current += 1;
    setDevices((current) => [...current, device]);
    return device;
  }, []);

  const updateDevice = useCallback((id: string, input: DeviceInput) => {
    setDevices((current) =>
      current.map((device) =>
        device.id === id
          ? {
              ...device,
              name: input.name.trim(),
              manufacturer: input.manufacturer.trim(),
              model: input.model.trim(),
              receiverType: input.receiverType.trim(),
              serialNumber: input.serialNumber.trim(),
              mountpoint: input.mountpoint.trim() || null,
            }
          : device,
      ),
    );
  }, []);

  const removeDevice = useCallback((id: string) => {
    setDevices((current) => current.filter((device) => device.id !== id));
  }, []);

  const submitSupportTicket = useCallback(
    (input: SupportTicketInput): SupportTicket => {
      const ticket: SupportTicket = {
        id: `DEMO-TICKET-${String(ticketIdRef.current).padStart(3, "0")}`,
        reference: `DEMO-CP-${String(ticketIdRef.current).padStart(4, "0")}`,
        category: input.category,
        priority: input.priority,
        subject: input.subject.trim(),
        description: input.description.trim(),
        relatedDeviceId: input.relatedDeviceId || null,
        relatedSessionId: input.relatedSessionId || null,
        createdAt: new Date().toISOString(),
        status: "SUBMITTED LOCALLY",
        provenance: "DEMO DATA",
      };
      ticketIdRef.current += 1;
      setTickets((current) => [ticket, ...current]);
      return ticket;
    },
    [],
  );

  const selectService = useCallback((id: string) => {
    setSelectedServiceId(id);
  }, []);

  const markNotificationRead = useCallback((id: string) => {
    setNotifications((current) =>
      current.map((notification) =>
        notification.id === id ? { ...notification, read: true } : notification,
      ),
    );
  }, []);

  const markAllNotificationsRead = useCallback(() => {
    setNotifications((current) =>
      current.map((notification) => ({ ...notification, read: true })),
    );
  }, []);

  const updatePreferences = useCallback(
    (next: NotificationPreferences) => {
      setPreferences({ ...next, provenance: "DEMO DATA" });
    },
    [],
  );

  const value = useMemo<DemoPortalContextValue>(
    () => ({
      devices,
      tickets,
      notifications,
      preferences,
      selectedServiceId,
      addDevice,
      updateDevice,
      removeDevice,
      submitSupportTicket,
      selectService,
      markNotificationRead,
      markAllNotificationsRead,
      updatePreferences,
    }),
    [
      addDevice,
      devices,
      markAllNotificationsRead,
      markNotificationRead,
      notifications,
      preferences,
      removeDevice,
      selectService,
      selectedServiceId,
      submitSupportTicket,
      tickets,
      updateDevice,
      updatePreferences,
    ],
  );

  return (
    <DemoPortalContext.Provider value={value}>
      {children}
    </DemoPortalContext.Provider>
  );
}

export function useDemoPortal(): DemoPortalContextValue {
  const context = useContext(DemoPortalContext);
  if (!context) {
    throw new Error("useDemoPortal must be used within PortalDemoProvider");
  }
  return context;
}
