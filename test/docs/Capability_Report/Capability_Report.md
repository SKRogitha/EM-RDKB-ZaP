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
| 8 | Find the AP Capability Query sent from the Controller to each Extender's AL-MAC address in the packet capture. | Find the AP Capability Report sent from each Extender's AL-MAC address to the Controller in the packet capture. |For each Extender, an AP Capability Query from the Controller and an AP Capability Report from the Extender are found with the same MID.|
| 9 | Count the AP Basic Radio Capabilities TLVs in the AP Capability Report. | N/A | The number of AP Basic Radio Capabilities TLVs in the AP Capability Report is counted for each Extender. |
| 10 | Compare the count from step 9 with the corresponding Extender's `RadioNumberOfEntries` value retrieved from DataElements in step 3. | N/A | The number of AP Basic Radio Capabilities TLVs in the AP Capability Report is equal to the Data Elements `RadioNumberOfEntries` value. |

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
| 10 | Find the AP Capability Query sent from the Controller to each Extender's AL-MAC address in the packet capture. | Find the AP Capability Report sent from each Extender's AL-MAC address to the Controller in the packet capture. |For each Extender, an AP Capability Query from the Controller and an AP Capability Report from the Extender are found with the same MID. |
| 11 | Find the HT Capabilities TLV in the AP Capability Report, whose RUID is equal to the Radio ID of the Extender's 2.4 GHz radio read in step 4. Read the HT capability byte from this HT Capabilities TLV. | N/A | An HT Capabilities TLV is present with a RUID equal to the Extender's 2.4 GHz Radio ID, and its HT capability byte is read. |
| 12 | Compare the HT capability byte read in step 11 with the decoded `HTCapabilities` value of the same 2.4 GHz radio read in step 5. | N/A | The HT capability byte in the HT Capabilities TLV is equal to the decoded Data Elements `HTCapabilities` value of the Extender's 2.4 GHz radio. |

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
| 10 | Find the AP Capability Query sent from the Controller to each Extender's AL-MAC address in the packet capture. | Find the AP Capability Report sent from each Extender's AL-MAC address to the Controller in the packet capture. | For each Extender, an AP Capability Query from the Controller and an AP Capability Report from the Extender are found with the same MID. |
| 11 | Find the HT Capabilities TLV in the AP Capability Report, whose RUID is equal to the Radio ID of the Extender's 5 GHz radio read in step 4. Read the HT capability byte from this HT Capabilities TLV. | N/A | An HT Capabilities TLV is present with a RUID equal to the Extender's 5 GHz Radio ID, and its HT capability byte is read. |
| 12 | Compare the HT capability byte read in step 11 with the decoded `HTCapabilities` value of the same 5 GHz radio read in step 5. | N/A | The HT capability byte in the HT Capabilities TLV is equal to the decoded Data Elements `HTCapabilities` value of the Extender's 5 GHz radio. |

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
| 10 | Find the AP Capability Query sent from the Controller to each Extender's AL-MAC address in the packet capture. | Find the AP Capability Report sent from each Extender's AL-MAC address to the Controller in the packet capture. |For each Extender, an AP Capability Query from the Controller and an AP Capability Report from the Extender are found with the same MID.|
| 11 | Find the VHT Capabilities TLV in the AP Capability Report, whose RUID is equal to the Radio ID of the Extender's 5 GHz radio read in step 4. Read the VHT capability bytes from this VHT Capabilities TLV. | N/A | A VHT Capabilities TLV is present with a RUID equal to the Extender's 5 GHz Radio ID, and its VHT capability bytes are read. |
| 12 | Compare the VHT capability bytes read in step 11 with the decoded `VHTCapabilities` value of the same 5 GHz radio read in step 5. | N/A | The VHT capability bytes in the VHT Capabilities TLV are equal to the decoded Data Elements `VHTCapabilities` value of the Extender's 5 GHz radio. |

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
| 9 | Find the Backhaul STA Capability Query sent from the Controller to each Extender's AL-MAC address in the packet capture. | Find the Backhaul STA Capability Report sent from each Extender's AL-MAC address to the Controller in the packet capture. |For each Extender, a Backhaul STA Capability Query sent from the Controller and a Backhaul STA Capability Report sent from the Extender are found with the same MID. |
| 10 | Read the Radio ID present in the Backhaul STA Capability Report. | N/A | The Radio ID in the Backhaul STA Capability Report is read for each Extender. |
| 11 | Compare the Radio ID read in step 10 with all Radio IDs retrieved from DataElements in step 4 for the same Extender. | N/A | The Radio ID in the Backhaul STA Capability Report is equal to at least one of the Radio IDs belonging to that Extender in the Data Elements. |

---
