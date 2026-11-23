# Test Case 1: EM_Backhaul_Wireless_Formation_LinkType

## Objective

Verify that every enabled Extender re-establishes its wireless (Wi-Fi) backhaul link to the Controller after reboot, and that the backhaul link type is Wi-Fi, by validating wireless association, backhaul SSID, link type and IEEE 1905 topology formation.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All enabled EasyMesh Extenders configured for Wi-Fi backhaul |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all enabled Extenders are onboarded with an active wireless backhaul.
2. The Controller and all Extenders are reachable over SSH.
3. The backhaul interface of each Extender, the backhaul SSID and the Controller capture interface are configured for the testbed.
4. Packet analyzer dependencies are installed.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Backhaul Variant | Wireless (Wi-Fi) |
| Verification Method | Wireless association status, backhaul topology data and IEEE 1905 packet capture analysis |
| Network Topology | Controller and all enabled Extenders connected over Wi-Fi backhaul |

---

## Test Procedure and Expected Results

| Step Number | Test Step | Expected Result |
|-------------|-----------|-----------------|
| 1 | Get the enabled Extenders. All remaining steps run for every enabled Extender. | At least one enabled Extender is found and listed as under test. |
| 2 | Start IEEE 1905 packet capture before the reboot. | Packet capture starts successfully. |
| 3 | Record the reboot time from the Controller clock. Reboot all Extenders at the same time, then wait 30 seconds. | The reboot is issued successfully on every Extender. |
| 4 | Recover all rebooted Extenders concurrently within the recovery KPI. | Each Extender recovers within the KPI. An Extender that does not recover is reported as a failure. |
| 5 | For each recovered Extender, wait until the wireless backhaul is connected (up to 300 seconds, each Extender has its own deadline), then verify the connected BSSID and SSID. | Each Extender connects within the timeout, with a valid BSSID and the Controller backhaul SSID. |
| 6 | Verify on each connected Extender that the Controller AL MAC is learned on the wireless backhaul port. | The Controller AL MAC is learned on the Extender's backhaul interface. Any other port, or no port, fails the test. |
| 7 | Wait 60 seconds for the topology exchange to complete, then stop and collect the capture. | The capture file is saved locally for analysis. |
| 8 | Analyze only packets captured at or after the reboot time. For each recovered Extender, check its AL MAC as source or destination. | Topology Discovery and AP Autoconfiguration Search are found for every recovered Extender. A Topology Query from the Controller and a Topology Response from the Extender with the same message ID are found. Traffic from the original session is ignored. |

---

# Test Case 2: EM_Backhaul_Ethernet_Formation_LinkType
## Objective
Verify that an Ethernet backhaul link is successfully established between Agent 2 and the network, and that LinkType is correctly reported as "Ethernet" in the Controller's DataElements data model.
## Test Type
**Positive**
---
## Test Environment
| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller (rbuscli available) |
| Agent 2 | EasyMesh Agent with Ethernet uplink connected |
| Packet Capture | `tcpdump` run locally on Agent 2's Ethernet backhaul interface (e.g., `eth0`) |
---
## Pre-Requisites
1. Controller is onboarded and EasyMesh/IEEE 1905 services are running.
2. Agent 2's Ethernet backhaul port is physically connected to the same L2 segment as the Controller.
3. DataElements object is accessible through rbuscli on the Controller.
4. Shell/console access to Agent 2 is available to run `tcpdump`.
5. Agents 1, 3, and 4 are held powered-off / factory-reset so they do not interfere with this single-Agent test.
---
## Test Configuration
| Parameter | Value |
|-----------|-------|
| Backhaul Variant | Ethernet |
| Agent Under Test | Agent 2 |
| Verification Method | rbuscli DataElements get + local tcpdump on Agent 2 |
| Network Topology | Agent 2 --Ethernet backhaul--> Controller |
---
## Test Procedure and Expected Results
| Step Number | Controller/Agent | Expected Result |
|-------------|------------|-----------------|
| 1 | On Agent 2, start capture before connecting the cable: `tcpdump -i eth0 -w /tmp/backhaul_eth.pcap ether proto 0x893a` | tcpdump begins listening for IEEE 1905.1 CMDU frames on Agent 2's Ethernet backhaul interface |
| 2 | Connect Agent 2's Ethernet backhaul port and power on Agent 2 | Agent 2's link comes up at the physical layer |
| 3 | **[Packet Capture]** Stop capture after onboarding; inspect with `tcpdump -r /tmp/backhaul_eth.pcap -n` | Capture shows Topology Discovery, Topology Query, and Topology Response CMDUs exchanged between Agent 2 and Controller on `eth0` |
| 4 | Verify link type using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.LinkType` (Agent 2's Device instance) | rbuscli returns "Ethernet", confirming the backhaul medium is wired |
| 5 | Verify media type using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.BackhaulMediaType` (Agent 2's Device instance) | rbuscli returns an Ethernet media type value ("IEEE 802.3u" or "IEEE 802.3ab"), consistent with the physical link speed negotiated |
| 6 | Verify PHY rate using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.BackhaulPHYRate` (Agent 2's Device instance) | rbuscli returns a non-zero PHY rate in Mb/s consistent with the negotiated Ethernet link speed |

---

# Test Case 3: EM_Backhaul_Hybrid_Formation_LinkType_Verification
## Objective
Verify that in a hybrid backhaul deployment (Agent 3 has both Ethernet and Wi-Fi backhaul capability), Agent 3 forms its backhaul link over the intended active medium and reports the correct LinkType, while the alternate medium remains available as standby option.
## Test Type
**Positive**
---
## Test Environment
| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller (rbuscli available) |
| Agent 3 | EasyMesh Agent with both Ethernet port and backhaul Wi-Fi radio provisioned |
| Packet Capture | `tcpdump` run locally on Agent 3, on both `eth0` and the backhaul radio interface (e.g., `wlan1`) |
---
## Pre-Requisites
1. Controller is onboarded and EasyMesh/IEEE 1905 services are running.
2. Agent 3 has valid Wi-Fi backhaul credentials AND an Ethernet uplink cabled, both physically available.
3. DataElements object is accessible through rbuscli on the Controller.
4. Shell/console access to Agent 3 is available to run `tcpdump`.
5. Agents 1, 2, and 3 are held powered-off / factory-reset so they do not interfere with this single-Agent test.
---
## Test Configuration
| Parameter | Value |
|-----------|-------|
| Backhaul Variant | Hybrid (Ethernet + Wi-Fi both available) |
| Agent Under Test | Agent 3 |
| Verification Method | rbuscli DataElements get + local tcpdump on Agent 3 (dual interface) |
| Network Topology | Agent 3 --Ethernet + Wi-Fi backhaul available--> Controller |
---
## Test Procedure and Expected Results
| Step Number | Controller/Agent | Expected Result |
|-------------|------------|-----------------|
| 1 | On Agent 3, start two parallel captures: `tcpdump -i <eth_iface> -w /tmp/hybrid_eth.pcap ether proto 0x893a` and `tcpdump -i <wlan_iface> -w /tmp/hybrid_wifi.pcap ether proto 0x888e` | Both captures begin listening simultaneously on Agent 3's respective backhaul interfaces |
| 2 | Connect Ethernet cable and enable backhaul Wi-Fi radio on Agent 3 simultaneously; power on Agent 3 | Agent 3 has both mediums physically/logically available |
| 3 | **[Packet Capture]** Stop both captures after onboarding; inspect each with `tcpdump -r <file> -n` | The active medium's capture file shows IEEE 1905.1 Topology Discovery/EAPOL frames as applicable; the standby medium's capture file shows link-layer presence only, with no completed backhaul handshake |
| 4 | Verify the active link type using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.LinkType` (Agent 3's Device instance) | rbuscli returns the medium Agent 3 actually formed backhaul on (e.g., "Ethernet"), confirming hybrid preference logic selected one active backhaul path, matching the interface that showed traffic in Step 3 |
| 5 | Correlate the reported LinkType with the corresponding interface/capture. | The interface corresponding to the reported active LinkType carries the backhaul traffic, while the other medium remains available as the standby/alternate backhaul. |
| 6 | Verify the standby Wi-Fi backhaul STA MAC is populated using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{i}.BackhaulSta.MACAddress` (Agent 3's Device instance) | A valid MAC address is returned for the logical backhaul STA, confirming Agent 3's Wi-Fi backhaul interface exists even though it is not the active path |
| 7 | Verify backhaul device reference using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.BackhaulDeviceID` (Agent 3's Device instance) | rbuscli returns a valid Device ID (MAC) identifying the upstream device providing backhaul on the active medium |

---

# Test Case 4: EM_Backhaul_Ethernet_To_Wireless_Failover
## Objective
Verify that in a hybrid backhaul configuration, when Agent 3's active Ethernet backhaul link is disconnected, Agent 3 fails over to the Wi-Fi backhaul link and the LinkType updates accordingly.
## Test Type
**Positive**
---
## Test Environment
| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller (rbuscli available) |
| Agent 3 | EasyMesh Agent with hybrid backhaul (Ethernet primary, Wi-Fi standby) already formed |
| Packet Capture | `tcpdump` run locally on Agent 3's backhaul radio interface (e.g., `wlan1`) |
---
## Pre-Requisites
1. Agent 3 is already onboarded with Ethernet as the active backhaul (per Test Case 3).
2. Wi-Fi backhaul credentials are already provisioned on Agent 3 as a standby path.
3. Shell/console access to Agent 3 is available to run `tcpdump`.
4. Agents 1, 2, and 4 are held powered-off / factory-reset so they do not interfere with this single-Agent test.
---
## Test Configuration
| Parameter | Value |
|-----------|-------|
| Backhaul Variant | Hybrid (failover scenario) |
| Agent Under Test | Agent 3 |
| Verification Method | rbuscli DataElements get + local tcpdump on Agent 3 |
| Trigger | Physical disconnection of Agent 3's Ethernet cable |
---
## Test Procedure and Expected Results
| Step Number | Controller/Agent | Expected Result |
|-------------|------------|-----------------|
| 1 | Verify baseline using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.LinkType` (Agent 3's Device instance) | rbuscli returns "Ethernet", confirming baseline active backhaul medium |
| 2 | On Agent 3, start capture: `tcpdump -i wlan1 -w /tmp/failover_wifi.pcap ether proto 0x888e`, then physically disconnect Agent 3's Ethernet backhaul cable | Ethernet link goes down; tcpdump begins listening on Agent 3's standby Wi-Fi interface |
| 3 | **[Packet Capture]** Stop capture after failover; inspect with `tcpdump -r /tmp/failover_wifi.pcap -n` | Capture shows EAPOL-Key frames (M1–M4) on `wlan1`, confirming Agent 3's bSTA completed the 4-Way Handshake to the backhaul BSS as failover proceeded |
| 4 | Verify updated link type using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.LinkType` (Agent 3's Device instance) | rbuscli returns "Wi-Fi", confirming failover to the wireless backhaul medium |
| 5 | Verify backhaul stats update using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.Stats.SignalStrength` (Agent 3's Device instance) | rbuscli returns a valid dBm signal-strength value, confirming stats are now being reported for Agent 3's active Wi-Fi backhaul path |

---

# Test Case 5: EM_Backhaul_Stats_Verification
## Objective
Verify that once backhaul is established, the Controller's DataElements data model correctly populates traffic and link-quality statistics for Agent 2's backhaul link.
## Test Type
**Positive**
---
## Test Environment
| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller (rbuscli available) |
| Agent 2 | EasyMesh Agent with backhaul link established (per Test Case 2) and passing traffic |
| Packet Capture | `tcpdump` run locally on Agent 2's active backhaul interface, used only to independently confirm traffic flow |
---
## Pre-Requisites
1. Agent 2's backhaul link is established (Ethernet, per Test Case 2).
2. Traffic is flowing across Agent 2's backhaul link (e.g., a connected client generating upstream/downstream traffic).
3. Shell/console access to Agent 2 is available to run `tcpdump`.
---
## Test Configuration
| Parameter | Value |
|-----------|-------|
| Agent Under Test | Agent 2 |
| Verification Method | rbuscli DataElements get + local tcpdump byte-count cross-check |
| Network Topology | Agent 2 --Backhaul (active)--> Controller, with client traffic traversing the link |
---
## Test Procedure and Expected Results
| Step Number | Controller/Agent | Expected Result |
|-------------|------------|-----------------|
| 1 | On Agent 2, run `tcpdump -i <backhaul_intf> -w /tmp/stats_check.pcap` while generating client traffic through Agent 2 | tcpdump captures the traffic traversing Agent 2's backhaul interface |
| 2 | Stop the capture and check packet/byte totals with `tcpdump -r /tmp/stats_check.pcap -n \| wc -l` | A non-zero, growing packet count confirms traffic actually crossed Agent 2's backhaul interface |
| 3 | Verify byte counters using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.Stats.BytesSent` and `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.Stats.BytesReceived` (Agent 2's Device instance) | Both counters return non-zero, increasing values consistent with the traffic observed in the local capture |
| 4 | Verify link utilization using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.Stats.LinkUtilization` (Agent 2's Device instance) | rbuscli returns a percentage value reflecting current medium utilization |
| 5 | Verify data rates using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.Stats.LastDataDownlinkRate` and `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.Stats.LastDataUplinkRate` (Agent 2's Device instance) | Both return non-zero values in kbps, consistent with the negotiated backhaul link speed |
| 6 | Since Agent 2 is on Ethernet backhaul, `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.Stats.SignalStrength` is indeterminate per spec — rely on the Ethernet stats fields above instead; for reference, re-run this check against Agent 1 (Wi-Fi backhaul, Test Case 1) | For Agent 1's Device instance, rbuscli returns a valid dBm RCPI value, confirming the field is populated for the Wi-Fi backhaul variant |

---

# Test Case 6: EM_Backhaul_Reassociation
## Objective
Verify that Agent 1's Wi-Fi backhaul STA successfully re-associates and restores connectivity after a controlled backhaul interface restart, and that a new authentication sequence is completed.
## Test Type
**Positive**
---
## Test Environment
| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Agent 1 | EasyMesh Agent with active Wi-Fi backhaul link |
| Packet Capture | tcpdump running on Agent 1 backhaul interface (wifi1.3) |
---
## Pre-Requisites
1. Agent 1 backhaul connection is operational.
2. SSH access to Agent 1 is available, and either out-of-band console access to Agent 1 (accessible when the backhaul is down) or the ability to run a detached Agent-side command that survives the SSH disconnect is available.
3. tcpdump utility is available on Agent 1.
4. Backhaul interface is identified (e.g., wifi1.3).
---
## Test Configuration
| Parameter | Value |
|-----------|-------|
| Agent Under Test | Agent 1 |
| Trigger Method | Backhaul Interface Restart |
| Interface | wifi1.3 |
| Verification Method | iw, tcpdump, interface status verification |
---
## Test Procedure and Expected Results
| Step Number | Controller/Agent Action | Expected Result |
|-------------|------------|-----------------|
| 1 | Verify current association using `iw dev wifi1.3 link` | Current BSSID and connection state are displayed. |
| 2 | Start a frame capture on the Agent 1 backhaul interface, wifi1.3, using the EAPOL filter configured for the device in the platform YAML (filter_eapol). | The capture starts successfully and records EAPOL traffic. |
| 3 | Trigger re-association from an out-of-band console on Agent 1 that stays accessible when the backhaul is down, or with a single detached Agent-side command that survives the SSH disconnect and runs `ifconfig wifi1.3 down` followed by `ifconfig wifi1.3 up`. Do not send these as separate commands over the backhaul SSH session. | Backhaul link disconnects and initiates reconnection. |
| 4 | Verify connection using `iw dev wifi1.3 link` | Agent reconnects successfully to a valid backhaul BSSID. |
| 5 | Stop the backhaul packet capture on Agent 1, copy the pcap to the test host, and count the EAPOL-Key frames (ethertype 0x888e, EAPOL packet type Key) in it. | The capture contains at least 2 EAPOL-Key frames, showing that a new EAPOL authentication exchange took place after the interface restart. |
| 6 | Compare pre- and post-reassociation connection details, then run `ping -c 3 <agent_ip>` from the Controller after reassociation | Agent is associated with the expected backhaul BSS and successful ping responses confirm that Controller-to-Agent connectivity has been restored. |

---

# Test Case 7: EM_Backhaul_PreferredBackhauls_Configuration
## Objective
Verify that the Controller can configure a preferred backhaul link for Agent 4 using SetPreferredBackhauls(), and that the PreferredBackhauls table is correctly populated and honored during backhaul (re)formation.
## Test Type
**Positive**
---
## Test Environment
| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller (rbuscli available) |
| Agent 4 | EasyMesh Agent capable of both Wi-Fi and Ethernet backhaul |
---
## Pre-Requisites
1. Controller and Agent 4 are onboarded with EasyMesh services running.
2. Agent 4 supports multiple backhaul candidate links (bSTA and/or Ethernet interface).
---
## Test Configuration
| Parameter | Value |
|-----------|-------|
| Agent Under Test | Agent 4 |
| Command | `Device.WiFi.DataElements.Network.SetPreferredBackhauls()` |
| Verification Method | rbuscli DataElements get |
---
## Test Procedure and Expected Results
| Step Number | Controller | Expected Result |
|-------------|------------|-----------------|
| 1 | Verify baseline entries using `rbuscli get Device.WiFi.DataElements.Network.PreferredBackhaulsNumberOfEntries` | rbuscli returns the current number of preferred backhaul entries (e.g., "0") |
| 2 | Invoke `rbuscli set Device.WiFi.DataElements.Network.SetPreferredBackhauls() BackhaulMACAddress=<BSS/Ethernet MAC> bSTAMACAddress=<Agent 4's bSTA MAC>` | Command is accepted for asynchronous execution |
| 3 | Verify entry count using `rbuscli get Device.WiFi.DataElements.Network.PreferredBackhaulsNumberOfEntries` | rbuscli returns an incremented count, confirming a new preferred backhaul entry was added for Agent 4 |
| 4 | Verify entry content using `rbuscli get Device.WiFi.DataElements.Network.PreferredBackhauls.{i}.BackhaulMACAddress` and `rbuscli get Device.WiFi.DataElements.Network.PreferredBackhauls.{i}.bSTAMACAddress` | Both values match the MAC addresses submitted in Step 2, confirming Agent 4's preferred backhaul pairing was correctly stored |
| 5 | Restart/re-trigger backhaul formation on Agent 4 and verify `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.MultiAPDevice.Backhaul.MACAddress` (Agent 4's Device instance) | rbuscli returns the MAC address matching the configured preferred backhaul, confirming the preference was honored for Agent 4 |

---

# Test Case 8: EM_Backhaul_AKM_Security_Configuration
## Objective
Verify that the configured backhaul AKM is used and that successful WPA authentication occurs during wireless backhaul association.
## Test Type
**Positive**
---
## Test Environment
| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Agent 1 | Wi-Fi Backhaul Agent |
| Packet Capture | tcpdump running on Agent 1 |
---
## Pre-Requisites
1. Backhaul SSID is available.
2. Agent 1 contains valid credentials.
3. Shell access to Agent 1 is available.
---
## Test Configuration
| Parameter | Value |
|-----------|-------|
| Agent Under Test | Agent 1 |
| Verification Method | AKM verification and connection validation |
---
## Test Procedure and Expected Results
| Step Number | Controller/Agent | Expected Result |
|-------------|------------|-----------------|
| 1 | On the Controller, resolve the Device, Radio, and BSS instances for the backhaul BSSID used by Agent 1, then run `rbuscli get Device.WiFi.DataElements.Network.Device.{d}.Radio.{r}.BSS.{b}.BackhaulAKMsAllowed` using those instances | The allowed AKM value for Agent 1's upstream backhaul BSS is displayed and recorded. |
| 2 | Verify wireless association using `iw dev wifi1.3 link` | Agent connects successfully to the backhaul SSID. |
| 3 | On Agent 1, inspect the backhaul STA's negotiated AKM and authentication state using platform-supported supplicant status or security logs, and compare the selected AKM with the backhaul BSS configuration recorded in Step 1. Also verify signal strength and connection parameters using `iw dev wifi1.3 link` | The status or logs identify the current backhaul BSSID, confirm completed WPA authentication, and show a negotiated AKM allowed by the configuration from Step 1. Valid link information is displayed. Association and signal strength alone are not sufficient evidence. |
| 4 | Verify connectivity between Controller and Agent using ping | Connectivity is established successfully. |
| 5 | Verify Agent remains connected to the backhaul SSID | Stable wireless backhaul connection is maintained. |

---

# Test Case 9: EM_Backhaul_DownstreamAgent_MultiHop_Verification
## Objective
Verify that when Agent 2 forms its backhaul through Agent 1 as an intermediate hop, Agent 1 correctly identifies the downstream backhaul connection using link status, bridge FDB learning, and packet capture analysis, confirming a multi-hop topology without relying on DataElements parameters.
## Test Type
**Positive**
---
## Test Environment
| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Agent 1 | Intermediate EasyMesh Agent |
| Agent 2 | Downstream EasyMesh Agent |
| Packet Capture | tcpdump running on Agent 1 downstream-facing backhaul interface |
---
## Pre-Requisites
1. Agent 1 already has an established backhaul link to the Controller.
2. Agent 2 is configured to backhaul through Agent 1.
3. Shell access to Agent 1 and Agent 2 is available.
4. tcpdump, iw, and bridge utilities are available.
5. Agents 3 and 4 are powered off or factory reset.
6. DataElements parameters are unavailable in the current build.
7. Agent 2 remains powered OFF until Step 5.
8. Existing packet capture files can be removed before test execution.
---
## Test Configuration
| Parameter | Value |
|-----------|-------|
| Agents Under Test | Agent 1 (Intermediate), Agent 2 (Downstream) |
| Network Topology | Controller ←→ Agent 1 ←→ Agent 2 |
| Verification Method | Link Status + Bridge FDB + Packet Capture |
---
## Test Procedure and Expected Results
| Step Number | Controller/Agent | Expected Result |
|-------------|------------|-----------------|
| 1 | Verify Agent 1 upstream backhaul using `iw dev wifi1.3 link` | Agent 1 shows active connection with SSID mesh_backhaul. |
| 2 | Identify downstream backhaul AP interface using `iw dev` | Backhaul AP interface (wifi1.1) is identified with the expected SSID and valid BSSID. |
| 3 | Check existing downstream topology by searching for dynamically created downstream STA interfaces | Existing downstream STA interface is logged if present; otherwise no downstream STA interface is detected. |
| 4 | Start packet capture on Agent 1 using `tcpdump -i any -w /tmp/multihop_check.pcap`. Capture across interfaces so that traffic on the dynamically created downstream per-station port is included; correlate the analysis with Agent 2's backhaul MAC and AL MAC. | Packet capture starts before Agent 2 powers on and includes both authentication traffic and downstream per-station-port traffic. |
| 5 | Power on Agent 2 and allow onboarding through Agent 1 | Agent 2 associates through Agent 1 and a downstream STA interface (wifi1.1.staXX) is detected on Agent 1. |
| 6 | Verify Agent 2 backhaul association using `iw dev wifi1.3 link` | Agent 2 is connected to Agent 1's backhaul BSSID and station interface is operational. |
| 7 | Verify dynamic bridge learning using `bridge fdb show` | Agent 2 MAC address is dynamically learned on the downstream interface or driver-created per-station port. |
| 8 | Stop packet capture and verify capture file | Packet capture stops successfully and the pcap file is generated with valid content. |
| 9 | Analyze pcap using `tcpdump -r /tmp/multihop_check.pcap -n` | IEEE1905 traffic (EtherType 0x893a) is observed on the downstream link. |
| 10 | Verify EAPOL authentication traffic | EAPOL-Key authentication messages associated with Agent 2 are observed in the capture. |
| 11 | Verify Agent 2 MAC activity in capture | Traffic sourced by Agent 2 backhaul MAC address is observed, confirming active downstream communication through Agent 1. |
| 12 | Correlate all observations and re-validate topology. From the Controller, run `ping -c 3 <agent_2_ip>` over the backhaul path. Inspect `/tmp/multihop_check.pcap` in Wireshark for a completed IEEE1905 Topology Query/Response exchange between the Controller and Agent 2, correlated using Agent 2's AL MAC. | Agent 1 remains connected to the Controller, Agent 2 remains connected to Agent 1, downstream STA interface persists, and FDB learning remains valid. Agent 2 responds to the Controller ping, and the Agent 2-specific Topology Query/Response exchange completes, confirming end-to-end multi-hop connectivity and topology verification. |


---

# Test Case 10: EM_Backhaul_Wireless_Formation_Negative_InvalidCredentials

## Objective

Verify that wireless backhaul onboarding fails when an invalid backhaul passphrase is configured, that the Extender does not establish a wireless backhaul, does not complete onboarding and does not rejoin the active EasyMesh topology, and that the Extender recovers with its original credentials afterwards.

## Test Type

**Negative**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | Enabled EasyMesh Extenders directly connected to the Controller |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders under test are onboarded with an operational wireless backhaul.
2. The Controller and all Extenders are reachable over SSH.
3. The Extender backhaul configuration can be read and temporarily overridden through automation, without modifying the saved configuration.
4. An Extender can reboot itself through a timer started on the Extender, so no console access is needed to restore it.
5. Packet analyzer dependencies are installed.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Backhaul Variant | Wireless |
| Verification Method | Reachability checks, Extender backhaul and credential status, and IEEE 1905 packet capture analysis |
| Network Topology | Controller and the Extenders directly connected to it over Wi-Fi backhaul |


---

## Test Procedure and Expected Results

| Step Number | Test Step | Expected Result |
|-------------|-----------|-----------------|
| 1 | Get the enabled Extenders and keep only those directly connected to the Controller. Extenders behind another Extender are skipped. | At least one directly connected Extender is found. If the upstream device of an Extender cannot be determined, the test fails. |
| 2 | Ping each Extender. Verify each wireless backhaul is connected. | Each backhaul is operational and each Extender is reachable. An Extender that is not connected or not reachable is skipped and the others are tested. The test fails only if no Extender is ready. |
| 3 | Read the original backhaul passphrase. Temporarily apply the invalid passphrase without changing the saved configuration, and start a self-reboot timer. Record its deadline and ensure it is later than the planned capture stop in Step 7, allowing for capture setup, up to 60 seconds for the link to go down in Step 5, the 60-second wait, the 180-second observation, and a safety margin. | The invalid passphrase is in effect and the timer is running with a deadline after the negative capture window. An Extender whose original passphrase cannot be read, or is already the invalid one, is skipped. The test fails only if no Extender is left. If applying the change fails on any Extender, the test stops and the temporary changes are rolled back. |
| 4 | Start IEEE 1905 packet capture before the restart. | Packet capture starts successfully. |
| 5 | Restart the EasyMesh service on all Extenders at the same time. Ping each Extender until it is unreachable (up to 60 seconds) and record when each was confirmed down. | Each Extender becomes unreachable and its link-down time is recorded. An Extender that does not go down (or whose ping cannot be evaluated) is reported as a failure and left out of Steps 6 to 8. It is still recovered in Steps 9 to 11. The test stops only if no Extender went down. |
| 6 | Wait 60 seconds, then ping each Extender throughout the 180-second observation window. | Every ping to every Extender is lost. A ping result that cannot be evaluated is a failure. |
| 7 | Stop and collect the capture. | The capture file is saved locally for analysis. |
| 8 | Check the capture for Topology Discovery from the Controller in the observation window. For each Extender, analyze packets after its own link-down time for AP Autoconfiguration WSC (Controller to Extender and Extender to Controller), and for Topology Response (Extender to Controller), Topology Discovery and Topology Notification from the Extender. | Controller Topology Discovery is present, otherwise the capture is not valid. No onboarding or topology message involving any Extender is found after its link-down time. |
| 9 | Recover each Extender concurrently after its self-reboot, within the recovery KPI. | Each Extender recovers within the KPI. An Extender that does not recover is reported as a failure. |
| 10 | Verify each recovered Extender rejoins the mesh over its wireless backhaul. | Each recovered Extender reports its wireless backhaul connected again. An Extender that does not rejoin is reported as a failure. |
| 11 | Verify the original credentials are restored on each rejoined Extender. | The temporary override and timer are gone and the original passphrase is in place. Only Extenders that rejoined are checked. The others are reported as INFO because they already failed in Steps 9 and 10. |
| 12 | Verify the Controller services are active. | The Controller stayed healthy throughout. |

---
