# Test Case 1: EM_AP_Basic_Radio_Capability_Reporting

## Objective

Verify that the AP Capability Report sent by each Extender contains an AP Basic Radio Capabilities TLV count equal to the Extender's `RadioNumberOfEntries` in DataElements.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|---|---|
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
|---|---|
| IEEE 1905 Messages Validated | AP Capability Query, AP Capability Report |
| IEEE 1905 TLVs Validated | AP Basic Radio Capabilities TLV |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.RadioNumberOfEntries` |
| Extender Trigger | Reboot of each Extender using the CLI reboot method |
| Recovery KPI | `agent_recovery_kpi_seconds` (240 seconds by default) |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|---|---|---|---|
| 1 | Get the enabled Extenders and record the AL-MAC of each. | N/A | The enabled Extenders are listed and the AL-MAC of each is recorded. |
| 2 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 3 | N/A | Reboot all enabled Extenders using the CLI reboot method. | Reboot commands are issued successfully to all enabled Extenders. |
| 4 | N/A | Wait for all enabled Extenders to return to the Network Topology within the recovery KPI. | The Extenders return to the Network Topology within the recovery KPI. An Extender that does not recover is recorded as a failure,  and it is then removed from the enabled Extender list. |
| 5 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | Packet capture is collected and decoded successfully. |
| 6 | Select an Extender from the enabled Extender list and retrieve its device index `{i}`. | N/A | The device index of the selected Extender is retrieved successfully. |
| 7 | Read the radio count of the selected Extender using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.RadioNumberOfEntries`. | N/A | The `RadioNumberOfEntries` value is retrieved and recorded. |
| 8 | Find the AP Capability Query sent from the Controller to the selected Extender's AL-MAC address. | Find the corresponding AP Capability Report sent from the Extender to the Controller. | The AP Capability Query and AP Capability Report are found with matching MID and correct source/destination AL-MAC addresses. |
| 9 | Count the AP Basic Radio Capabilities TLVs present in the corresponding AP Capability Report. | N/A | The number of AP Basic Radio Capabilities TLVs is counted successfully. |
| 10 | Compare the AP Basic Radio Capabilities TLV count from step 9 with the `RadioNumberOfEntries` value retrieved from DataElements in step 7. | N/A | The AP Basic Radio Capabilities TLV count is equal to the `RadioNumberOfEntries` value and greater than zero. |
| 11 | Repeat steps 6 through 10 for each remaining enabled Extender. | N/A | All enabled Extenders are validated , and the result of each Extender is recorded. |

---

# Test Case 2: EM_HT_Capability_Reporting_2_4GHz

## Objective

Verify that the AP Capability Report sent by each Extender whose 2.4 GHz radio supports HT contains an HT Capabilities TLV whose RUID matches that 2.4 GHz radio, and that the HT capability value matches the corresponding DataElements value.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|---|---|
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
5. HT capability support on 2.4 GHz is available for each Extender.

---

## Test Configuration

| Parameter | Value |
|---|---|
| IEEE 1905 Messages Validated | AP Capability Query, AP Capability Report |
| IEEE 1905 TLVs Validated | HT Capabilities TLV |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.HTCapabilities` |
| Extender Trigger | Reboot of each Extender using the CLI reboot method |
| Recovery KPI | `agent_recovery_kpi_seconds` (240 seconds by default) |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|---|---|---|---|
| 1 | Get the enabled Extenders that support HT capability on 2.4 GHz and record the AL-MAC of each. | N/A | The enabled Extenders that support HT capability on 2.4 GHz are listed and the AL-MAC of each is recorded. Extenders without support are skipped. |
| 2 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 3 | N/A | Reboot all enabled Extenders that support HT capability on 2.4 GHz using the CLI reboot method. | Reboot commands are issued successfully to all enabled Extenders that support HT capability on 2.4 GHz. |
| 4 | N/A | Wait for all enabled Extenders to return to the Network Topology within the recovery KPI. | The Extenders return to the Network Topology within the recovery KPI. An Extender that does not recover is recorded as a failure, and it is then removed from the enabled Extender list. |
| 5 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | Packet capture is collected and decoded successfully. |
| 6 | Select an Extender from the list of enabled Extenders that support HT capability on 2.4 GHz and retrieve its device index `{i}`. | N/A | The device index of the selected Extender is retrieved successfully. |
| 7 | Retrieve and store the 2.4 GHz radio index `{j}` of the selected Extender. | N/A | The 2.4 GHz radio index is identified successfully. |
| 8 | Read the Radio ID of the 2.4 GHz radio of the selected Extender using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID`. | N/A | The Radio ID of the selected Extender's 2.4 GHz radio is retrieved successfully. |
| 9 | Read the HT capability value of the selected extender using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.HTCapabilities` and decode the value from Base64. | N/A | The HT capability value of the selected extender is retrieved, decoded from Base64 and recorded. As the Extender supports HT capability on 2.4 GHz, an empty value is a failure. |
| 10 | Find the AP Capability Query sent from the Controller to the selected Extender. | Find the corresponding AP Capability Report sent from the selected Extender. | The AP Capability Query and AP Capability Report are found with matching MID and correct AL-MAC addresses. |
| 11 | Find the HT Capabilities TLV in the AP Capability Report for the Radio ID retrieved in step 8 and read its HT capability byte. | N/A | The HT Capabilities TLV with a matching RUID must be present, and its HT capability byte is extracted. If the TLV is absent, the test fails. |
| 12 | Compare the HT capability byte from the HT Capabilities TLV in step 11 (the capability payload only, without the TLV header and RUID) with the decoded HT capability value from step 9 for the selected 2.4 GHz radio. | N/A | The HT capability values from DataElements and the AP Capability Report should match. If the values differ, the test fails. |
| 13 | Repeat steps 6 through 12 for each remaining enabled Extender that supports HT capability on 2.4 GHz. | N/A | All enabled Extenders that support HT capability on 2.4 GHz are validated, and the result of each Extender is recorded. |

---

# Test Case 3: EM_HT_Capability_Reporting_5GHz

## Objective

Verify that the AP Capability Report sent by each Extender whose 5 GHz radio supports HT contains an HT Capabilities TLV whose RUID matches that 5 GHz radio, and that the HT capability value matches the corresponding DataElements value.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|---|---|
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
5. HT capability support on 5 GHz is available for each Extender.

---

## Test Configuration

| Parameter | Value |
|---|---|
| IEEE 1905 Messages Validated | AP Capability Query, AP Capability Report |
| IEEE 1905 TLVs Validated | HT Capabilities TLV |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.HTCapabilities` |
| Extender Trigger | Reboot of each Extender using the CLI reboot method |
| Recovery KPI | `agent_recovery_kpi_seconds` (240 seconds by default) |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|---|---|---|---|
| 1 | Get the enabled Extenders that support HT capability on 5 GHz and record the AL-MAC of each. | N/A | The enabled Extenders that support HT capability on 5 GHz are listed and the AL-MAC of each is recorded. Extenders without support are skipped. |
| 2 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 3 | N/A | Reboot all enabled Extenders that support HT capability on 5 GHz using the CLI reboot method. | Reboot commands are issued successfully to all enabled Extenders that support HT capability on 5 GHz. |
| 4 | N/A | Wait for all enabled Extenders to return to the Network Topology within the recovery KPI. | The Extenders return to the Network Topology within the recovery KPI. An Extender that does not recover is recorded as a failure, and it is then removed from the enabled Extender list. |
| 5 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | Packet capture is collected and decoded successfully. |
| 6 | Select an Extender from the list of enabled Extenders that support HT capability on 5 GHz and retrieve its device index `{i}`. | N/A | The device index of the selected Extender is retrieved successfully. |
| 7 | Retrieve and store the 5 GHz radio index `{j}` of the selected Extender. | N/A | The 5 GHz radio index is identified successfully. |
| 8 | Read the Radio ID of the 5 GHz radio of the selected Extender using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID`. | N/A | The Radio ID of the selected Extender's 5 GHz radio is retrieved successfully. |
| 9 | Read the HT capability value of the selected extender using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.HTCapabilities` and decode the value from Base64. | N/A | The HT capability value of the selected extender is retrieved, decoded from Base64 and recorded. As the Extender supports HT capability on 5 GHz, an empty value is a failure. |
| 10 | Find the AP Capability Query sent from the Controller to the selected Extender. | Find the corresponding AP Capability Report sent from the selected Extender. | The AP Capability Query and AP Capability Report are found with matching MID and correct AL-MAC addresses. |
| 11 | Find the HT Capabilities TLV in the AP Capability Report for the Radio ID retrieved in step 8 and read its HT capability byte. | N/A | The HT Capabilities TLV with a matching RUID must be present, and its HT capability byte is extracted. If the TLV is absent, the test fails. |
| 12 | Compare the HT capability byte from the HT Capabilities TLV in step 11 (the capability payload only, without the TLV header and RUID) with the decoded HT capability value from step 9 for the selected 5 GHz radio. | N/A | The HT capability values from DataElements and the AP Capability Report should match. If the values differ, the test fails. |
| 13 | Repeat steps 6 through 12 for each remaining enabled Extender that supports HT capability on 5 GHz. | N/A | All enabled Extenders that support HT capability on 5 GHz are validated, and the result of each Extender is recorded. |

---

# Test Case 4: EM_VHT_Capability_Reporting_5GHz

## Objective

Verify that the AP Capability Report sent by each Extender whose 5 GHz radio supports VHT contains a VHT Capabilities TLV whose RUID matches that 5 GHz radio, and that the VHT capability value matches the corresponding DataElements value.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|---|---|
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
5. VHT capability support on 5 GHz is available for each Extender.

---

## Test Configuration

| Parameter | Value |
|---|---|
| IEEE 1905 Messages Validated | AP Capability Query, AP Capability Report |
| IEEE 1905 TLVs Validated | VHT Capabilities TLV |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID` <br> `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.VHTCapabilities` |
| Extender Trigger | Reboot of each Extender using the CLI reboot method |
| Recovery KPI | `agent_recovery_kpi_seconds` (240 seconds by default) |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|---|---|---|---|
| 1 | Get the enabled Extenders that support VHT capability on 5 GHz and record the AL-MAC of each. | N/A | The enabled Extenders that support VHT capability on 5 GHz are listed and the AL-MAC of each is recorded. Extenders without support are skipped. |
| 2 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 3 | N/A | Reboot all enabled Extenders that support VHT capability on 5 GHz using the CLI reboot method. | Reboot commands are issued successfully to all enabled Extenders that support VHT capability on 5 GHz. |
| 4 | N/A | Wait for all enabled Extenders to return to the Network Topology within the recovery KPI. | The Extenders return to the Network Topology within the recovery KPI. An Extender that does not recover is recorded as a failure, and it is then removed from the enabled Extender list. |
| 5 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | Packet capture is collected and decoded successfully. |
| 6 | Select an Extender from the list of enabled Extenders that support VHT capability on 5 GHz and retrieve its device index `{i}`. | N/A | The device index of the selected Extender is retrieved successfully. |
| 7 | Retrieve and store the 5 GHz radio index `{j}` of the selected Extender. | N/A | The 5 GHz radio index is identified successfully. |
| 8 | Read the Radio ID of the 5 GHz radio of the selected Extender using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID`. | N/A | The Radio ID of the selected Extender's 5 GHz radio is retrieved successfully. |
| 9 | Read the VHT capability value of the selected extender using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.Capabilities.VHTCapabilities` and decode the value from Base64. | N/A | The VHT capability value of the selected extender is retrieved, decoded from Base64 and recorded. As the Extender supports VHT capability on 5 GHz, an empty value is a failure. |
| 10 | Find the AP Capability Query sent from the Controller to the selected Extender. | Find the corresponding AP Capability Report sent from the selected Extender. | The AP Capability Query and AP Capability Report are found with matching MID and correct AL-MAC addresses. |
| 11 | Find the VHT Capabilities TLV in the AP Capability Report for the Radio ID retrieved in step 8 and read its VHT capability bytes. | N/A | The VHT Capabilities TLV with a matching RUID must be present, and its VHT capability bytes are extracted. If the TLV is absent, the test fails. |
| 12 | Compare the VHT capability bytes from the VHT Capabilities TLV in step 11 (the capability payload only, without the TLV header and RUID) with the decoded VHT capability value from step 9 for the selected 5 GHz radio. | N/A | The VHT capability values from DataElements and the AP Capability Report should match. If the values differ, the test fails. |
| 13 | Repeat steps 6 through 12 for each remaining enabled Extender that supports VHT capability on 5 GHz. | N/A | All enabled Extenders that support VHT capability on 5 GHz are validated, and the result of each Extender is recorded. |
---

# Test Case 5: EM_Backhaul_STA_Capability_Reporting

## Objective

Verify that each Extender with an active Wi-Fi backhaul responds to a Backhaul STA Capability Query with a Backhaul STA Capability Report having the same MID and containing a Radio ID that belongs to the corresponding Extender.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|---|---|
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
|---|---|
| IEEE 1905 Messages Validated | Backhaul STA Capability Query, Backhaul STA Capability Report |
| Fields Verified | Extender AL-MAC, MID, Radio ID (RUID) |
| DataElements | `Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID` |
| Validation Scope | The Report Radio ID must match one of the Extender's Radio IDs. The active backhaul STA radio is not independently verified because the platform does not expose it through DataElements. |
| Extender Trigger | Reboot of each Extender using the CLI reboot method |
| Recovery KPI | `agent_recovery_kpi_seconds` (240 seconds by default) |
| Network Topology | Controller and all Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|---|---|---|---|
| 1 | Get the enabled Extenders and record the AL-MAC of each. | N/A | The enabled Extenders are listed and the AL-MAC of each is recorded. |
| 2 | Start IEEE 1905 packet capture (`ether proto 0x893a`). | N/A | Packet capture starts successfully before the trigger. |
| 3 | N/A | Reboot all enabled Extenders using the CLI reboot method. | Reboot commands are issued successfully to all enabled Extenders. |
| 4 | Verify that each recovered Extender has an active Wi-Fi backhaul and that the upstream device AL-MAC is learned on the wireless backhaul port. | Wait for all enabled Extenders to return to the Network Topology within the recovery KPI. | The Extenders return to the Network Topology within the recovery KPI and pass Wi-Fi backhaul verification. An Extender that does not recover is recorded as a failure, and it is then removed from the enabled Extender list. |
| 5 | Stop and collect the packet capture, then reassemble the captured packets. | N/A | Packet capture is collected and decoded successfully. |
| 6 | Select an Extender from the enabled Extender list and retrieve its device index `{i}`. | N/A | The device index of the selected Extender is retrieved successfully. |
| 7 | Retrieve and store all radio indexes `{j}` belonging to the selected Extender. | N/A | All radio indexes of the selected Extender are identified successfully. |
| 8 | Read all Radio IDs using `rbuscli get Device.WiFi.DataElements.Network.Device.{i}.Radio.{j}.ID` for each radio index. | N/A | All available Radio IDs belonging to the selected Extender are retrieved and recorded. |
| 9 | Find the Backhaul STA Capability Query sent from the Controller to the selected Extender. | Find the corresponding Backhaul STA Capability Report sent from the selected Extender. | The Backhaul STA Capability Query and Backhaul STA Capability Report are found with matching MID and correct AL-MAC addresses. |
| 10 | Find the Backhaul STA Radio Capabilities TLV in the Backhaul STA Capability Report and read its Radio ID. | N/A | The Backhaul STA Radio Capabilities TLV is present in the corresponding Backhaul STA Capability Report, and its Radio ID is extracted. If the TLV is absent, the test fails. |
| 11 | Compare the Radio ID from the Backhaul STA Radio Capabilities TLV in step 10 with all Radio IDs retrieved from DataElements in step 8 for the selected Extender. | N/A | The Radio ID from the Backhaul STA Radio Capabilities TLV matches one of the Radio IDs retrieved from DataElements of the selected Extender. If none of them match, the test fails. |
| 12 | Repeat steps 6 through 11 for each remaining eligible Extender. | N/A | All eligible Wi-Fi-backhaul Extenders are validated, and the result of each Extender is recorded. |

---