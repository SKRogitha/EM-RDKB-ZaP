# Test Case 1: EM_AP_Basic_Radio_Capability_Reporting

## Objective

Verify that the AP Capability Report sent by each Extender contains an AP Basic Radio Capabilities TLV count equal to the Extender's `RadioNumberOfEntries` in DataElements.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All EasyMesh Agents in the setup |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. EasyMesh and IEEE 1905 services are running.
3. DataElements is accessible via rbuscli on the Controller.
4. Packet capture is available on the Controller.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | AP Capability Query, AP Capability Report |
| IEEE 1905 TLVs Validated | AP Basic Radio Capabilities TLV |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.RadioNumberOfEntries` |
| Extender Trigger | Reboot of each Extender using the CLI reboot method |
| Recovery KPI | `agent_recovery_kpi_seconds` (240 seconds by default) |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Get the enabled Extenders and record the AL-MAC of each. | N/A | The enabled Extenders are listed and the AL-MAC of each is recorded. |
| 2 | Retrieve and store the device index of each Extender. | N/A | Returns the device index {i} of each Extender. |
| 3 | Read the radio count of each Extender from the Controller: `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.RadioNumberOfEntries` | N/A | Returns `RadioNumberOfEntries = <N>` (N greater than 0) for each Extender. |
| 4 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 5 | N/A | Reboot each Extender using the CLI reboot method. | The reboot command is issued to each Extender. |
| 6 | Wait until each Extender is back in the Network Topology within the recovery KPI. | N/A | Each Extender returns to the topology within the recovery KPI. The test fails if the KPI expires first. |
| 7 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | The capture is collected and decoded successfully. |
| 8 | Find the AP Capability Query sent to each Extender and the AP Capability Report with the same MID. | Verify the Report is sent from the Extender AL-MAC to the Controller. | Each Extender has one AP Capability Query from the Controller and an AP Capability Report with the same MID from the Extender AL-MAC to the Controller. |
| 9 | Count the AP Basic Radio Capabilities TLVs in the matched Report of each Extender and compare with `RadioNumberOfEntries`. | N/A | The TLV count equals `RadioNumberOfEntries` for each Extender. |

---

# Test Case 2: EM_HT_Capability_Reporting_2_4GHz

## Objective

Verify that the AP Capability Report sent by each Extender whose 2.4 GHz radio supports HT contains an HT Capabilities TLV whose RUID matches that 2.4 GHz radio.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All EasyMesh Agents in the setup |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. EasyMesh and IEEE 1905 services are running.
3. DataElements is accessible via rbuscli on the Controller.
4. Packet capture is available on the Controller.
5. At least one Extender supports HT on its 2.4 GHz radio. If no Extender remains after step 5, the test is not applicable.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | AP Capability Query, AP Capability Report |
| IEEE 1905 TLVs Validated | HT Capabilities TLV |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.HTCapabilities` |
| Extender Trigger | Reboot of each Extender using the CLI reboot method |
| Recovery KPI | `agent_recovery_kpi_seconds` (240 seconds by default) |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Get the enabled Extenders and record the AL-MAC of each. | N/A | The enabled Extenders are listed and the AL-MAC of each is recorded. |
| 2 | Retrieve and store the device index of each Extender. | N/A | Returns the device index {i} of each Extender. |
| 3 | Retrieve and store the 2.4 GHz radio index {j} of each Extender. | N/A | Returns the 2.4 GHz radio index {j} of each Extender. |
| 4 | Read the Radio ID of the 2.4 GHz radio from the Controller: `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID`. | N/A | Returns `Radio ID = <value>` for the 2.4 GHz radio of each Extender. |
| 5 | Read the capabilities of each 2.4 GHz radio from the Controller: `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.HTCapabilities`. Remove every Extender whose 2.4 GHz radio does not support HT (empty value) from the test. | N/A | Returns the `HTCapabilities` value of the 2.4 GHz radio of each Extender. Extenders with an empty value are removed as HT is not supported and reported as not applicable. |
| 6 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 7 | N/A | Reboot each Extender using the CLI reboot method. | The reboot command is issued to each Extender. |
| 8 | Wait until each Extender is back in the Network Topology within the recovery KPI. | N/A | Each Extender returns to the topology within the recovery KPI. The test fails if the KPI expires first. |
| 9 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | The capture is collected and decoded successfully. |
| 10 | Find the AP Capability Query sent to each Extender and the AP Capability Report with the same MID. | Verify the Report is sent from the Extender AL-MAC to the Controller. | Each Extender has one AP Capability Query from the Controller and an AP Capability Report with the same MID from the Extender AL-MAC to the Controller. |
| 11 | Find the HT Capabilities TLV in the matched Report whose RUID matches the Radio ID of the 2.4 GHz radio. | N/A | An HT Capabilities TLV with the RUID equal to the Radio ID of the 2.4 GHz radio is present. HT Capabilities TLVs of other radios are not used. |
| 12 | Compare the decoded `HTCapabilities` of the 2.4 GHz radio in the Data Elements (read from the Controller) with the HT capability byte in the HT Capabilities TLV of the packet capture for the same radio. | N/A | The Data Elements `HTCapabilities` value equals the HT capability byte in the packet capture TLV of the same radio. |

---

# Test Case 3: EM_HT_Capability_Reporting_5GHz

## Objective

Verify that the AP Capability Report sent by each Extender whose 5 GHz radio supports HT contains an HT Capabilities TLV whose RUID matches that 5 GHz radio. The Report must be correlated to its Query by the same MID.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All EasyMesh Agents in the setup |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. EasyMesh and IEEE 1905 services are running.
3. DataElements is accessible via rbuscli on the Controller.
4. Packet capture is available on the Controller.
5. At least one Extender supports HT on its 5 GHz radio. If no Extender remains after step 5, the test is not applicable.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | AP Capability Query, AP Capability Report |
| IEEE 1905 TLVs Validated | HT Capabilities TLV |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.HTCapabilities` |
| Extender Trigger | Reboot of each Extender using the CLI reboot method |
| Recovery KPI | `agent_recovery_kpi_seconds` (240 seconds by default) |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Get the enabled Extenders and record the AL-MAC of each. | N/A | The enabled Extenders are listed and the AL-MAC of each is recorded. |
| 2 | Retrieve and store the device index of each Extender. | N/A | Returns the device index {i} of each Extender. |
| 3 | Retrieve and store the 5 GHz radio index {j} of each Extender. | N/A | Returns the 5 GHz radio index {j} of each Extender. |
| 4 | Read the Radio ID of the 5 GHz radio from the Controller: `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID`. | N/A | Returns `Radio ID = <value>` for the 5 GHz radio of each Extender. |
| 5 | Read the capabilities of each 5 GHz radio from the Controller: `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.HTCapabilities`. Remove every Extender whose 5 GHz radio does not support HT (empty value) from the test. | N/A | Returns the `HTCapabilities` value of the 5 GHz radio of each Extender. Extenders with an empty value are removed as HT is not supported and reported as not applicable. |
| 6 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 7 | N/A | Reboot each Extender using the CLI reboot method. | The reboot command is issued to each Extender. |
| 8 | Wait until each Extender is back in the Network Topology within the recovery KPI. | N/A | Each Extender returns to the topology within the recovery KPI. The test fails if the KPI expires first. |
| 9 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | The capture is collected and decoded successfully. |
| 10 | Find the AP Capability Query sent to each  Extender and the AP Capability Report with the same MID. | Verify the Report is sent from the Extender AL-MAC to the Controller. | Each Extender has one AP Capability Query from the Controller and an AP Capability Report with the same MID from the Extender AL-MAC to the Controller. |
| 11 | Find the HT Capabilities TLV in the matched Report whose RUID matches the Radio ID of the 5 GHz radio. | N/A | An HT Capabilities TLV with the RUID equal to the Radio ID of the 5 GHz radio is present. HT Capabilities TLVs of other radios are not used. |
| 12 | Compare the decoded `HTCapabilities` of the 5 GHz radio in the Data Elements (read from the Controller) with the HT capability byte in the HT Capabilities TLV of the packet capture for the same radio. | N/A | The Data Elements `HTCapabilities` value equals the HT capability byte in the packet capture TLV of the same radio. |

---

# Test Case 4: EM_VHT_Capability_Reporting_5GHz

## Objective

Verify that the AP Capability Report sent by each Extender whose 5 GHz radio supports VHT contains a VHT Capabilities TLV whose RUID matches that 5 GHz radio. The Report must be correlated to its Query by the same MID.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All EasyMesh Agents in the setup |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. EasyMesh and IEEE 1905 services are running.
3. DataElements is accessible via rbuscli on the Controller.
4. Packet capture is available on the Controller.
5. At least one Extender has a VHT capable 5 GHz radio. If no Extender remains after step 5, the test is not applicable.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | AP Capability Query, AP Capability Report |
| IEEE 1905 TLVs Validated | VHT Capabilities TLV |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.VHTCapabilities` |
| Extender Trigger | Reboot of each Extender using the CLI reboot method |
| Recovery KPI | `agent_recovery_kpi_seconds` (240 seconds by default) |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Get the enabled Extenders and record the AL-MAC of each. | N/A | The enabled Extenders are listed and the AL-MAC of each is recorded. |
| 2 | Retrieve and store the device index of each Extender. | N/A | Returns the device index {i} of each Extender. |
| 3 | Retrieve and store the 5 GHz radio index {j} of each Extender. | N/A | Returns the 5 GHz radio index {j} of each Extender. |
| 4 | Read the Radio ID of the 5 GHz radio from the Controller: `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID`. | N/A | Returns `Radio ID = <value>` for the 5 GHz radio of each Extender. |
| 5 | Read the capabilities of each 5 GHz radio from the Controller: `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.VHTCapabilities`. Remove every Extender whose 5 GHz radio is not VHT capable (empty value) from the test. | N/A | Returns `VHTCapabilities = <value>` for the 5 GHz radio of each Extender. Extenders with an empty value are removed as VHT is not supported and reported as not applicable. |
| 6 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 7 | N/A | Reboot each Extender using the CLI reboot method. | The reboot command is issued to each Extender. |
| 8 | Wait until each Extender is back in the Network Topology within the recovery KPI. | N/A | Each Extender returns to the topology within the recovery KPI. The test fails if the KPI expires first. |
| 9 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | The capture is collected and decoded successfully. |
| 10 | Find the AP Capability Query sent to each Extender and the AP Capability Report with the same MID. | Verify the Report is sent from the Extender AL-MAC to the Controller. | Each Extender has one AP Capability Query from the Controller and an AP Capability Report with the same MID from the Extender AL-MAC to the Controller. |
| 11 | Find the VHT Capabilities TLV in the matched Report whose RUID matches the Radio ID of the 5 GHz radio. | N/A | A VHT Capabilities TLV with the RUID equal to the Radio ID of the 5 GHz radio is present. VHT Capabilities TLVs of other radios are not used. |
| 12 | Compare the decoded `VHTCapabilities` of the 5 GHz radio in the Data Elements (read from the Controller) with the VHT capability bytes in the VHT Capabilities TLV of the packet capture. | N/A | The Data Elements `VHTCapabilities` value equals the VHT capability bytes in the packet capture TLV of the 5 GHz radio. |

---

# Test Case 5: EM_Backhaul_STA_Capability_Reporting

## Objective

Verify that each Extender with an active Wi-Fi backhaul answers a Backhaul STA Capability Query with a Backhaul STA Capability Report that has the same MID and reports a radio ID that belongs to that Extender.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | All EasyMesh Agents in the setup |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. EasyMesh and IEEE 1905 services are running.
3. DataElements is accessible via rbuscli on the Controller.
4. Packet capture is available on the Controller.
5. At least one Extender has an active Wi-Fi backhaul connection.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | Backhaul STA Capability Query, Backhaul STA Capability Report |
| Fields Verified | Extender AL-MAC, radio ID (RUID) in the Report, which must be one of the Extender radio IDs |
| Validation Scope | The Report radio ID is checked to be one of the Extender radio IDs. It is not checked to be the active backhaul STA radio, because the DataElements on the platform do not expose the backhaul STA radio |
| Extender Trigger | Reboot of each Extender using the CLI reboot method |
| Recovery KPI | `agent_recovery_kpi_seconds` (240 seconds by default) |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Get the enabled Extenders with an active Wi-Fi backhaul and record the AL-MAC of each. | N/A | At least one Wi-Fi-backhauled Extender is selected and its AL-MAC is recorded. Subsequent steps apply only to the selected Extenders. |
| 2 | Retrieve and store the device index and radio indexes of each Extender. | N/A | Returns the device index {i} and the radio indexes {j} of each Extender. |
| 3 | N/A | Verify the Wi-Fi backhaul of each Extender is connected and the Controller AL MAC is learned on the wireless backhaul port. | Each Extender has an active Wi-Fi backhaul and learns the Controller AL MAC on the wireless backhaul port. |
| 4 | Read all the radio IDs of each Extender from the Controller: `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID`. | N/A | Returns `Radio ID = <value>` for every radio of each Extender. |
| 5 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 6 | N/A | Reboot each Extender using the CLI reboot method. | The reboot command is issued to each Extender. |
| 7 | Wait until each Extender is back in the Network Topology within the recovery KPI. | Repeat the Wi-Fi-backhaul verification after recovery. | Each Extender returns to the topology within the recovery KPI and again has an active Wi-Fi backhaul with the Controller AL MAC learned on the wireless backhaul port. The test fails if the KPI expires first or the Wi-Fi-backhaul verification fails. |
| 8 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | The capture is collected and decoded successfully. |
| 9 | Find the Backhaul STA Capability Query sent to each Extender and the Backhaul STA Capability Report with the same MID. | Verify the Report is sent from the Extender AL-MAC to the Controller. | Each  Extender has one Query from the Controller and a Report with the same MID from the Extender AL-MAC to the Controller. |
| 10 | Compare the radio ID in the Backhaul STA Capability Report of the packet capture with the radio IDs of the same Extender read from the Data Elements. | N/A | The radio ID in the packet capture Report is equal to one of the radio IDs of the same Extender in the Data Elements. |

---
