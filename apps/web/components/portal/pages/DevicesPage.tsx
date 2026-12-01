"use client";

import { useId, useMemo, useState, type FormEvent } from "react";
import type { DeviceInput, DeviceStatus, GnssDevice } from "../../../lib/portal/types";
import { formatPortalDate, formatPortalDateTime } from "../../../lib/portal/format";
import { PortalIcon } from "../PortalIcon";
import { useDemoPortal } from "../PortalDemoProvider";
import {
  DefinitionList,
  DemoBanner,
  EmptyState,
  FieldError,
  Modal,
  Notice,
  PageHeader,
  Panel,
  ProvenanceTag,
  StatusChip,
  toneForDeviceStatus,
} from "../PortalPrimitives";

const EMPTY_DEVICE: DeviceInput = {
  name: "",
  manufacturer: "",
  model: "",
  receiverType: "",
  serialNumber: "",
  mountpoint: "",
};

type DeviceDialog =
  | { mode: "add" }
  | { mode: "edit"; device: GnssDevice }
  | { mode: "remove"; device: GnssDevice }
  | null;

function validateDevice(values: DeviceInput): Record<string, string> {
  const errors: Record<string, string> = {};
  if (!values.name.trim()) {
    errors.name = "Device name is required.";
  }
  if (!values.manufacturer.trim()) {
    errors.manufacturer = "Manufacturer is required.";
  }
  if (!values.model.trim()) {
    errors.model = "Model is required.";
  }
  if (!values.receiverType.trim()) {
    errors.receiverType = "Receiver type is required.";
  }
  if (!values.serialNumber.trim()) {
    errors.serialNumber = "Serial number or device identifier is required.";
  }
  return errors;
}

function DeviceForm({
  initial,
  submitLabel,
  onSubmit,
  onCancel,
}: {
  initial: DeviceInput;
  submitLabel: string;
  onSubmit: (values: DeviceInput) => void;
  onCancel: () => void;
}) {
  const id = useId();
  const [values, setValues] = useState<DeviceInput>({ ...initial });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [pending, setPending] = useState(false);

  function update(field: keyof DeviceInput, value: string) {
    setValues((current) => ({ ...current, [field]: value }));
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors = validateDevice(values);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    setPending(true);
    window.setTimeout(() => {
      onSubmit(values);
    }, 220);
  }

  return (
    <form className="cp-form" onSubmit={handleSubmit} noValidate>
      <div className="cp-form-grid">
        <div className="cp-field cp-field--full">
          <label htmlFor={`${id}-name`}>Device name</label>
          <input
            id={`${id}-name`}
            value={values.name}
            onChange={(event) => update("name", event.target.value)}
            aria-invalid={Boolean(errors.name)}
            aria-describedby={errors.name ? `${id}-name-error` : undefined}
            placeholder="e.g. Lagos Rover 02"
          />
          <FieldError>{errors.name}</FieldError>
        </div>
        <div className="cp-field">
          <label htmlFor={`${id}-manufacturer`}>Manufacturer</label>
          <input
            id={`${id}-manufacturer`}
            value={values.manufacturer}
            onChange={(event) => update("manufacturer", event.target.value)}
            aria-invalid={Boolean(errors.manufacturer)}
            placeholder="e.g. Septentrio"
          />
          <FieldError>{errors.manufacturer}</FieldError>
        </div>
        <div className="cp-field">
          <label htmlFor={`${id}-model`}>Model</label>
          <input
            id={`${id}-model`}
            value={values.model}
            onChange={(event) => update("model", event.target.value)}
            aria-invalid={Boolean(errors.model)}
            placeholder="e.g. mosaic-X5"
          />
          <FieldError>{errors.model}</FieldError>
        </div>
        <div className="cp-field">
          <label htmlFor={`${id}-receiver-type`}>Receiver type</label>
          <input
            id={`${id}-receiver-type`}
            value={values.receiverType}
            onChange={(event) => update("receiverType", event.target.value)}
            aria-invalid={Boolean(errors.receiverType)}
            placeholder="e.g. Multi-GNSS RTK receiver"
          />
          <FieldError>{errors.receiverType}</FieldError>
        </div>
        <div className="cp-field">
          <label htmlFor={`${id}-serial`}>Serial number / identifier</label>
          <input
            id={`${id}-serial`}
            value={values.serialNumber}
            onChange={(event) => update("serialNumber", event.target.value)}
            aria-invalid={Boolean(errors.serialNumber)}
            placeholder="Demonstration identifier"
          />
          <FieldError>{errors.serialNumber}</FieldError>
        </div>
        <div className="cp-field cp-field--full">
          <label htmlFor={`${id}-mountpoint`}>Assigned mountpoint (optional)</label>
          <input
            id={`${id}-mountpoint`}
            value={values.mountpoint}
            onChange={(event) => update("mountpoint", event.target.value)}
            placeholder="No mountpoint assigned"
          />
        </div>
      </div>
      <p className="cp-form-note">
        This action updates local demonstration state only. Nothing is saved to a
        backend and the record resets when the page is reloaded.
      </p>
      <div className="cp-form-actions">
        <button type="button" className="cp-button cp-button--secondary" onClick={onCancel}>
          Cancel
        </button>
        <button type="submit" className="cp-button cp-button--primary" disabled={pending}>
          {pending ? "Updating local state…" : submitLabel}
        </button>
      </div>
    </form>
  );
}

export function PortalDevicesPage() {
  const { devices, addDevice, updateDevice, removeDevice } = useDemoPortal();
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<"ALL" | DeviceStatus>("ALL");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [dialog, setDialog] = useState<DeviceDialog>(null);

  const filteredDevices = useMemo(() => {
    const normalizedQuery = query.trim().toLowerCase();
    return devices.filter((device) => {
      const matchesStatus = statusFilter === "ALL" || device.status === statusFilter;
      const haystack = [
        device.name,
        device.manufacturer,
        device.model,
        device.receiverType,
        device.serialNumber,
        device.mountpoint ?? "",
      ]
        .join(" ")
        .toLowerCase();
      return matchesStatus && (!normalizedQuery || haystack.includes(normalizedQuery));
    });
  }, [devices, query, statusFilter]);

  const selectedDevice = devices.find((device) => device.id === selectedId) ?? null;

  return (
    <div className="cp-page">
      <PageHeader
        eyebrow="My Devices"
        title="Registered GNSS equipment"
        description="Maintain a local prototype register of receivers used with NLGCP."
        meta={
          <>
            <ProvenanceTag label="DEMO DATA" />
            <span>Local state only · resets on reload</span>
          </>
        }
        actions={
          <button
            type="button"
            className="cp-button cp-button--primary"
            onClick={() => setDialog({ mode: "add" })}
          >
            <PortalIcon name="plus" size={15} />
            Add device
          </button>
        }
      />

      <DemoBanner title="Local device register">
        Device creation, editing, and removal operate only in this browser session.
        No production device API or account ownership check exists.
      </DemoBanner>

      <Panel
        title="Device register"
        description={`${devices.length} demonstration device${devices.length === 1 ? "" : "s"} recorded.`}
      >
        <div className="cp-toolbar">
          <div className="cp-search">
            <PortalIcon name="search" size={16} />
            <label className="cp-sr-only" htmlFor="device-search">
              Search devices
            </label>
            <input
              id="device-search"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search name, model, serial, mountpoint"
            />
          </div>
          <div className="cp-select-wrap">
            <label className="cp-sr-only" htmlFor="device-status-filter">
              Filter by device status
            </label>
            <select
              id="device-status-filter"
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value as "ALL" | DeviceStatus)}
            >
              <option value="ALL">All statuses</option>
              <option value="CONNECTED">Connected</option>
              <option value="NOT_CONNECTED">Not connected</option>
              <option value="DISABLED">Disabled</option>
            </select>
          </div>
        </div>

        {filteredDevices.length === 0 ? (
          <EmptyState
            title="No devices match this view"
            description="Adjust the search or status filter, or add a demonstration device."
            action={
              <button
                type="button"
                className="cp-button cp-button--secondary"
                onClick={() => {
                  setQuery("");
                  setStatusFilter("ALL");
                }}
              >
                Clear filters
              </button>
            }
          />
        ) : (
          <div className="cp-table-wrap">
            <table className="cp-table cp-table--devices">
              <thead>
                <tr>
                  <th scope="col">Device</th>
                  <th scope="col">Receiver type</th>
                  <th scope="col">Serial</th>
                  <th scope="col">Mountpoint</th>
                  <th scope="col">Registered</th>
                  <th scope="col">Status</th>
                  <th scope="col" className="cp-table-actions-heading">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody>
                {filteredDevices.map((device) => (
                  <tr key={device.id}>
                    <th scope="row">
                      <span className="cp-device-name">{device.name}</span>
                      <span className="cp-device-meta">
                        {device.manufacturer} {device.model}
                      </span>
                    </th>
                    <td>{device.receiverType}</td>
                    <td className="cp-mono">{device.serialNumber}</td>
                    <td className="cp-mono">{device.mountpoint ?? "NOT ASSIGNED"}</td>
                    <td>{formatPortalDate(device.registeredAt)}</td>
                    <td>
                      <StatusChip tone={toneForDeviceStatus(device.status)}>
                        {device.status.replaceAll("_", " ").toLowerCase()}
                      </StatusChip>
                    </td>
                    <td>
                      <div className="cp-row-actions">
                        <button
                          type="button"
                          className="cp-icon-button"
                          onClick={() => setSelectedId(device.id)}
                          aria-label={`View ${device.name}`}
                          title="View device"
                        >
                          <PortalIcon name="eye" size={16} />
                        </button>
                        <button
                          type="button"
                          className="cp-icon-button"
                          onClick={() => setDialog({ mode: "edit", device })}
                          aria-label={`Edit ${device.name}`}
                          title="Edit device"
                        >
                          <PortalIcon name="edit" size={16} />
                        </button>
                        <button
                          type="button"
                          className="cp-icon-button cp-icon-button--danger"
                          onClick={() => setDialog({ mode: "remove", device })}
                          aria-label={`Remove ${device.name}`}
                          title="Remove device"
                        >
                          <PortalIcon name="trash" size={16} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      {selectedDevice ? (
        <Panel
          title="Device details"
          description="Selected equipment record from local demonstration state."
          action={
            <button
              type="button"
              className="cp-text-button"
              onClick={() => setSelectedId(null)}
            >
              Close details
            </button>
          }
        >
          <div className="cp-device-detail">
            <div>
              <p className="cp-overline">{selectedDevice.id}</p>
              <h3 className="cp-device-detail-title">{selectedDevice.name}</h3>
              <p className="cp-muted">
                {selectedDevice.manufacturer} {selectedDevice.model}
              </p>
              <StatusChip tone={toneForDeviceStatus(selectedDevice.status)}>
                {selectedDevice.status.replaceAll("_", " ").toLowerCase()}
              </StatusChip>
            </div>
            <DefinitionList
              items={[
                { term: "Receiver type", value: selectedDevice.receiverType },
                { term: "Serial number", value: selectedDevice.serialNumber, mono: true },
                {
                  term: "Assigned mountpoint",
                  value: selectedDevice.mountpoint ?? "NOT ASSIGNED",
                  mono: true,
                },
                {
                  term: "Registered",
                  value: formatPortalDate(selectedDevice.registeredAt),
                },
                {
                  term: "Last connection",
                  value: selectedDevice.lastConnectionAt
                    ? formatPortalDateTime(selectedDevice.lastConnectionAt)
                    : "NO CONNECTION RECORDED",
                  mono: !selectedDevice.lastConnectionAt,
                },
                {
                  term: "Connection status",
                  value: "No receiver telemetry available in CP-01",
                },
              ]}
            />
            <div className="cp-detail-actions">
              <button
                type="button"
                className="cp-button cp-button--secondary"
                onClick={() => setDialog({ mode: "edit", device: selectedDevice })}
              >
                Edit device
              </button>
              <button
                type="button"
                className="cp-button cp-button--danger"
                onClick={() => setDialog({ mode: "remove", device: selectedDevice })}
              >
                Remove device
              </button>
            </div>
          </div>
        </Panel>
      ) : null}

      {dialog?.mode === "add" ? (
        <Modal
          title="Add demonstration device"
          description="Create a receiver record in local portal state."
          onClose={() => setDialog(null)}
        >
          <DeviceForm
            initial={EMPTY_DEVICE}
            submitLabel="Add device"
            onCancel={() => setDialog(null)}
            onSubmit={(values) => {
              const device = addDevice(values);
              setSelectedId(device.id);
              setDialog(null);
            }}
          />
        </Modal>
      ) : null}

      {dialog?.mode === "edit" ? (
        <Modal
          title={`Edit ${dialog.device.name}`}
          description="Update this receiver record in local portal state."
          onClose={() => setDialog(null)}
        >
          <DeviceForm
            initial={{
              name: dialog.device.name,
              manufacturer: dialog.device.manufacturer,
              model: dialog.device.model,
              receiverType: dialog.device.receiverType,
              serialNumber: dialog.device.serialNumber,
              mountpoint: dialog.device.mountpoint ?? "",
            }}
            submitLabel="Save changes"
            onCancel={() => setDialog(null)}
            onSubmit={(values) => {
              updateDevice(dialog.device.id, values);
              setSelectedId(dialog.device.id);
              setDialog(null);
            }}
          />
        </Modal>
      ) : null}

      {dialog?.mode === "remove" ? (
        <Modal
          title="Remove device"
          description="This removes the record from local demonstration state only."
          onClose={() => setDialog(null)}
          footer={
            <>
              <button
                type="button"
                className="cp-button cp-button--secondary"
                onClick={() => setDialog(null)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="cp-button cp-button--danger"
                onClick={() => {
                  removeDevice(dialog.device.id);
                  if (selectedId === dialog.device.id) {
                    setSelectedId(null);
                  }
                  setDialog(null);
                }}
              >
                Remove device
              </button>
            </>
          }
        >
          <p className="cp-modal-copy">
            Remove <strong>{dialog.device.name}</strong> (
            <span className="cp-mono">{dialog.device.serialNumber}</span>)? This action
            cannot affect a production device register because none is connected.
          </p>
          <Notice tone="warning" title="Demonstration action">
            The record will disappear from this browser session and return on reload.
          </Notice>
        </Modal>
      ) : null}
    </div>
  );
}
