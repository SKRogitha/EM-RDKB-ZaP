# Test Case 1: EM_Backhaul_Wireless_Formation_LinkType

## Objective

Verify that every enabled Extender re-establishes its wireless (Wi-Fi) backhaul connection after reboot and that the backhaul link type is Wi-Fi, by validating wireless association, backhaul SSID, link type, and IEEE 1905 topology formation.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All enabled EasyMesh Extenders configured for Wi-Fi backhaul |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all enabled Extenders are onboarded with an active wireless backhaul.
2. The Controller and all Extenders are reachable over SSH.
3. The backhaul interface of each Extender, the backhaul SSID and the Controller capture interface are configured for the testbed.
4. Packet capture is available on the Controller.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Backhaul Variant | Wireless |
| Verification Method | Wireless association status (`iw` link details and backhaul connection status), bridge forwarding table, and IEEE 1905 packet capture analysis |
| Extender Trigger | Reboot of all enabled Extenders using the CLI reboot method |
| Recovery KPI | `agent_recovery_kpi_seconds` (240 seconds by default) |
| Network Topology | Controller and all enabled Extenders connected over Wi-Fi backhaul |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|---|---|---|---|
| 1 | Get the enabled Extenders. | N/A | The enabled Extenders are listed. |
| 2 | Start IEEE 1905 packet capture. | N/A | Packet capture starts successfully. |
| 3 | Record the reboot time from the Controller clock. | Reboot all enabled Extenders using CLI reboot method. | Reboot command is issued on all enabled Extender. |
| 4 | N/A | Recover all Extenders concurrently within the Recovery KPI. | Each Extender recovers within the KPI. One that does not is reported as a failure. |
| 5 | N/A | For each recovered Extender, wait up to 60 seconds for the wireless backhaul to connect. Verify the BSSID and SSID. | Each Extender connects with a valid BSSID and the backhaul SSID. |
| 6 | N/A | Identify each Extender's upstream device (the Controller, or the parent Extender). Verify its AL MAC is learned on the Extender's wireless backhaul port. | The AL MAC is learned on the backhaul interface. The test fails for any other port, no port, or an unknown upstream device. |
| 7 | Wait 60 seconds for the topology exchange, then stop and collect the capture. | N/A | The packet capture is collected. |
| 8 | Analyze packets captured at or after the reboot time, using each Extender's AL MAC. | N/A | Topology Discovery and AP Autoconfiguration Search are found for every Extender. A Topology Query and Topology Response with the same message ID are found. |

---

# Test Case 2: EM_Backhaul_Reassociation
## Objective
Verify that Extender 1's Wi-Fi backhaul STA successfully re-associates and restores connectivity after a controlled backhaul interface restart, and that a new authentication sequence is completed.
## Test Type
**Positive**
---
## Test Environment
| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extender | Extender 1|
| Packet Capture | tcpdump running on Extender 1 backhaul interface (wifi1.3) |
---
## Pre-Requisites
1. Extender 1 backhaul connection is operational.
2. SSH access to Extender 1 is available
3. tcpdump utility is available on Extender 1.
4. Backhaul interface is identified (e.g., wifi1.3).
---
## Test Configuration
| Parameter | Value |
|-----------|-------|
| Extender Under Test | Extender 1 |
| Backhaul Variant | Wireless |
| Trigger Method | Backhaul Interface Restart |
| Interface | wifi1.3 |
| Verification Method | iw, tcpdump, interface status verification |
---
## Test Procedure and Expected Results
| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | N/A | Verify current association using `iw dev wifi1.3 link` | Current BSSID and connection state are displayed. |
| 2 | N/A | Start a frame capture on the Extender 1 backhaul interface, wifi1.3, using the EAPOL filter configured for the device in the platform YAML (filter_eapol). | The capture starts successfully and records EAPOL traffic. |
| 3 | N/A | Trigger re-association from an out-of-band console on Extender 1 that stays accessible when the backhaul is down, or with a single detached Extender-side command that survives the SSH disconnect and runs `ifconfig wifi1.3 down` followed by `ifconfig wifi1.3 up`. Do not send these as separate commands over the backhaul SSH session. | Backhaul link disconnects and initiates reconnection. |
| 4 | N/A | Verify connection using `iw dev wifi1.3 link` | Extender reconnects successfully to a valid backhaul BSSID. |
| 5 | N/A | Stop the backhaul packet capture on Extender 1, copy the pcap to the test host, and count the EAPOL-Key frames (ethertype 0x888e, EAPOL packet type Key) in it. | The capture contains at least 2 EAPOL-Key frames, showing that a new EAPOL authentication exchange took place after the interface restart. |
| 6 | Compare pre- and post-reassociation connection details, then run `ping -c 3 <Extender_ip>` from the Controller after reassociation | N/A | Extender is associated with the expected backhaul BSS and successful ping responses confirm that Controller-to-Extender connectivity has been restored. |

---

# Test Case 3: EM_Backhaul_AKM_Security_Configuration
## Objective
Verify that the configured backhaul AKM is used and that successful WPA authentication occurs during wireless backhaul association.
## Test Type
**Positive**
---
## Test Environment
| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All enabled EasyMesh Extenders configured for Wi-Fi backhaul |
| Network Topology Type | Hybrid Topology |
---
## Pre-Requisites
1. Backhaul SSID is available.
2. All Enabled Extenders contain valid credentials.
3. Shell access to all Enabled Extenders is available.

---
## Test Configuration
| Parameter | Value |
|-----------|-------|
| Backhaul Variant | Wireless |
| Verification Method | AKM verification and connection validation |
| Network Topology | Controller and all enabled Extenders connected over Wi-Fi backhaul |
---
## Test Procedure and Expected Results
| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | On the Controller, resolve the Device, Radio, and BSS instances for the backhaul BSSID used by Enabled Extenders, then run `rbuscli get Device.WiFi.DataElements.Network.Device.{d}.Radio.{r}.BSS.{b}.BackhaulAKMsAllowed` using those instances | N/A | The allowed AKM value for enabled extender's upstream backhaul BSS is displayed and recorded. |
| 2 | N/A | Verify wireless association using `iw dev <backhaul_interface> link` | Extenders connects successfully to the backhaul SSID. |
| 3 | N/A | On Enabled Extenders, inspect the backhaul STA's negotiated AKM and authentication state using platform-supported supplicant status or security logs, and compare the selected AKM with the backhaul BSS configuration recorded in Step 1. Also verify signal strength and connection parameters using `iw dev <backhaul_interface> link` | The status or logs identify the current backhaul BSSID, confirm completed WPA authentication, and show a negotiated AKM allowed by the configuration from Step 1. Valid link information is displayed. Association and signal strength alone are not sufficient evidence. |
| 4 | Verify connectivity between Controller and Extenders using ping | N/A | Connectivity is established successfully. |
| 5 | N/A | Verify Extenders remains connected to the backhaul SSID | Stable wireless backhaul connection is maintained. |

---

# Test Case 4: EM_Backhaul_Wireless_Formation_Negative_InvalidCredentials

## Objective

Verify that wireless backhaul onboarding fails when an invalid backhaul passphrase is configured, preventing the Extender from establishing a wireless backhaul connection, completing onboarding, or rejoining the active EasyMesh topology. Also verify that the Extender recovers using its original credentials after the test.

## Test Type

**Negative**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All enabled EasyMesh Extenders configured for Wi-Fi backhaul |
| Network Topology Type | Extenders directly connected to the Controller |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders under test are onboarded with an operational wireless backhaul.
2. The Controller and all Extenders are reachable over SSH.
3. The Extender backhaul configuration can be read and temporarily overridden through automation, without modifying the saved configuration.
4. An Extender can reboot itself through a timer started on the Extender, so no console access is needed to restore it.
5. Packet capture is available on the Controller.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Backhaul Variant | Wireless |
| Verification Method | Reachability checks, Extender backhaul and credential status, and IEEE 1905 packet capture analysis |
| Recovery KPI | `agent_recovery_kpi_seconds` (240 seconds by default) |
| Extender Trigger | Temporary invalid backhaul passphrase, then restart of the EasyMesh service only on the Extenders under test. A self-reboot timer restores each Extender. |
| Network Topology | Controller and the single-hop Extenders connected over Wi-Fi backhaul |


---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|---|---|---|---|
| 1 | Get the enabled Extenders. Find the upstream device of each and keep only the single-hop Extenders (upstream is the Controller). | N/A | The single-hop Extenders are listed. The test fails if an upstream device cannot be determined. |
| 2 | Ping each Extender under test and verify its wireless backhaul status is connected. | N/A | Each Extender under test replies to the ping. One that does not reply to the ping is failure.|
| 3 | N/A | Read the original passphrase. Apply the invalid passphrase temporarily and start a self-reboot timer (60 s link timeout + Agent recovery KPI + safety margin). | The invalid passphrase is active and the timer is running. An Extender whose passphrase cannot be read is skipped.If no eligible Extenders remain, mark as failure. A failed apply rolls back all temporary changes. |
| 4 | Start IEEE 1905 packet capture. | N/A | Packet capture starts successfully. |
| 5 | N/A | Restart the EasyMesh service on the Extenders under test, at the same time. Ping each until unreachable (up to 60 s) and record the time. | Each Extender under test goes down and its link-down time is recorded. One that does not is reported as a failure. |
| 6 | Ping each Extender under test throughout the observation window (Agent recovery KPI). | N/A | Every ping to every Extender under test is lost. |
| 7 | Stop and collect the capture. | N/A | The capture file is saved locally. |
| 8 | Check for Controller Topology Discovery. For each Extender under test, check for onboarding and topology messages after its link-down time. | N/A | Controller Topology Discovery is present. No onboarding or topology message from any Extender is found. |
| 9 | N/A | Recover each Extender under test after its self-reboot within the recovery KPI. | Each Extender under test recovers. One that does not is reported as a failure. |
| 10 | N/A | Verify each Extender under test rejoins over its wireless backhaul. | The wireless backhaul is connected again. One that does not is reported as a failure. |
| 11 | N/A | Verify the original passphrase is restored on each rejoined Extender. | The original passphrase is restored on each rejoined Extender. Extenders that did not rejoin are reported as a failure. |
| 12 | Verify the Controller services are active. | N/A | The Controller stayed healthy. |

---
