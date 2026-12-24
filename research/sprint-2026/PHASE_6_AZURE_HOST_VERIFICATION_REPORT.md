# Phase 6 Stage 2 — Azure Host Verification Report

**Date:** 2026-12-24 · **Result: BLOCKED at SSH reachability. No host verification was possible from this environment; no remote state was changed.**

## Owner authorisations recorded (Stage 1, prerequisite)

Per the owner's explicit instruction of 2026-12-24 ("Stage 1: go ahead. I have started the VM."), `PHASE_6_RISK_ACCEPTANCE_AND_SCOPE_RECORD.md` now records: (1) API residual risks R1–R9 **accepted** for the tunnel-only research deployment (bounded, no-fix acknowledged, re-review at next base refresh — not a claim of fixes); (2) AUD-17 **RESTRICTED SUPERVISED RESEARCH PROCESSING ONLY** approved (epoch bound retained, full-day excluded); (3) SEC-01/SEC-02 **tunnel-only mitigation accepted** for the initial deployment (no public exposure; reassess before expanding access). No signature was fabricated; the instruction text/date is the approval evidence.

## SSH attempt (single attempt, read-only intent)

- This environment's public egress IP: `105.112.122.162` — **not** the NSG-approved source `98.97.77.183/32` on record.
- One SSH attempt to `nlgcpadmin@4.221.177.13:22` (existing key file, contents never read/printed; BatchMode; 20 s connect timeout): **`ssh: connect to host 4.221.177.13 port 22: Connection timed out` (exit 255)**.
- Interpretation: consistent with the NSG source restriction dropping SYNs from this egress (and indistinguishable from VM-stopped/IP-changed from here — the owner reports the VM was started, which cannot be confirmed or refuted from this environment). No retry loop, no NSG/firewall change, and no bypass was attempted, per instructions.

## Host checks — all NOT VERIFIED (blocked by reachability)

| Check | Result |
|---|---|
| VM reachability / SSH auth | **BLOCKED** (timeout above) |
| Host identity / OS / kernel | NOT VERIFIED |
| CPU / memory | NOT VERIFIED |
| Disk attachment, capacity, available space | NOT VERIFIED |
| Docker Engine / Compose versions | NOT VERIFIED |
| Existing listeners (`ss -ltn`) | NOT VERIFIED |
| Host firewall (ufw/nftables) | NOT VERIFIED |
| Data-root location / ownership / permissions / structure | NOT VERIFIED |
| Symlink/traversal posture on host | NOT VERIFIED |
| Host preflight execution | NOT VERIFIED (mechanism verified locally; CLI result on fixture root was OK in Phase 5E) |
| Existing-data overwrite risk | NOT VERIFIED (no state inspected; nothing modified) |

Portal-supplied facts (accepted as supplied, not independently verified): VM `nlgcp-research-vm`, RG `NLGCP-Research-RG`, South Africa North, `Standard_D2s_v5`, public IP `4.221.177.13`, 1 disk; NSG `nlgcp-research-nsg` priority 100 TCP/22 from `98.97.77.183/32`, then platform defaults, DenyAllInBound last. Whether the NSG source still equals the owner's current workstation IP is unverified.

## To unblock (owner action, any one path)

1. Run the Stage 2 read-only command set **from the approved workstation** (`98.97.77.183`) and supply the outputs (hostname/OS, `free -h`, `df -h`, docker versions, `ss -ltn`, data-root `ls -ld`/`du`, firewall list) for this report to be completed; **or**
2. From the Azure portal, confirm effective NSG rules + current public IP and update the SSH source rule to the *current* approved workstation IP via the portal (owner-side change — this agent must not modify NSG), then re-notify; **or**
3. Provide an `az`-authenticated environment for read-only VM/NSG inspection.

Until one path is taken, Stages 3–10 remain blocked. **No package transfer, credential creation, directory creation, service startup, or any remote modification occurred in Stage 2.**
