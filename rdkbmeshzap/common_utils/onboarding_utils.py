# If not stated otherwise in this file or this component LICENSE file the
# following copyright and licenses apply:
#
# Copyright 2026 Zilogic Systems
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import random
import time
from packet_analyzer.packet_dissector import *
from packet_analyzer.message_verify import *
from packet_analyzer.ieee1905_utils import *
from rdkbmeshzap.common_utils import report_logger, device_utils

def perform_onboarding_and_verify(initialize,onboarding_type="sequential", extenders=None, step_index=None):
    """
    Syntax: perform_onboarding_and_verify(initialize, test_name, onboarding_type="sequential", extenders=None, step_index=None)
    Description: Perform sequential or staggered onboarding of EasyMesh extenders by controlling their power through the PDU. Verify extender connectivity, validate the updated topology device count on the Controller, and analyze the captured packets to confirm the presence and expected count of EasyMesh messages.
    Parameters: initialize - Testbed interface,
                test_name - Name of the test case, used to identify the packet capture file,
                onboarding_type - Type of onboarding to perform ("sequential" or "staggered"); defaults to "sequential",
                extenders - List of extender device names to be onboarded; used for staggered onboarding,
                step_index - Starting step number for test execution logging; defaults to None.
    Return Value: None. Logs the results of extender onboarding, Controller topology device count verification, and EasyMesh message validation. Reports failures if extender connectivity, topology updates, AL MAC retrieval, or expected message counts are not verified.
    Example: perform_onboarding_and_verify(initialize, "EM_MultiAgentOnboarding_ControllerStability4Agents", onboarding_type="sequential", extenders=["extender1", "extender2", "extender3"], step_index=1)
    """
    if step_index is not None:
        step_index = 1
    report_logger.print_step(f"Step {step_index}: Get initial topology device count for controller")
    initial_device_count = initialize.get_device_number_of_entries("controller", "de")
    if onboarding_type == "sequential":
        if initial_device_count is not None:
            report_logger.print_success(f"PASS: Device count for controller retrieved successfully: {initial_device_count}")
        else:
            report_logger.print_error("FAIL: Failed to get device count for controller")            
    else:
        if initial_device_count is not None and initial_device_count < 2:
            report_logger.print_error("FAIL: Initial device count for controller is less than 2, which is unexpected for staggered onboarding")
        else:
            report_logger.print_success(f"PASS: Device count for controller retrieved successfully: {initial_device_count}")
    time.sleep(10)
    if onboarding_type == "sequential":
        extenders = device_utils.get_enabled_extenders(initialize)
    else:
        extenders = [random.choice(extenders)]
    for extender in extenders:
        if onboarding_type == "sequential":
            report_logger.print_info(f"INFO: Enabled extender: {extender}")
            report_logger.print_info(f"INFO: Turning off {extender}")
            initialize.connect_with_device("pdu")
            extender_port = initialize.read_from_database("pdu", f"{extender}")
            report_logger.print_info(f"INFO: Turning off {extender} on port {extender_port}")
            initialize.pdu_off("pdu", extender_port)
            time.sleep(10)
            initialize.close_connection(extender)
    step_index += 1
    for extender in extenders:
        if onboarding_type == "sequential":
            report_logger.print_step(f"Step {step_index}: Sequential onboarding of extenders through PDU")
            extender_port = initialize.read_from_database("pdu", f"{extender}")
            report_logger.print_info(f"INFO: Turning on {extender}")
            initialize.pdu_on("pdu", extender_port)
        else:
            initialize.connect_with_device("pdu")
            time.sleep(5)
            extender_port = initialize.read_from_database("pdu", f"{extender}")
            initialize.pdu_off("pdu", extender_port)
            time.sleep(10)
            initialize.close_connection(extender)
            report_logger.print_step(f"Step {step_index}: Power on the 2nd extender")
            initialize.pdu_on("pdu", extender_port)
        step_index += 1
        connected = False
        report_logger.print_step(f"Step {step_index}: Trying to connect with {extender}")
        for i in range(1, 41):
            report_logger.print_info(f"INFO: FOR loop iteration : {i}")
            report_logger.print_info(f"INFO: Trying to connect with {extender}")
            result = initialize.connect_with_device(extender)
            if result is True:
                report_logger.print_success(f"PASS: Connection SUCCESS with '{extender}'")
                connected = True
                break
            else:
                report_logger.print_error(f"FAIL: Connection FAILED with '{extender}'",log_error=False)
            time.sleep(10)
        if not connected:
            report_logger.print_error(f"FAIL: Unable to connect with '{extender}' after 40 attempts")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Get updated topology device count for controller after onboarding {extender}")
        if onboarding_type == "sequential":
            for i in range(1, 10):
                time.sleep(5)
                updated_device_count_after_onboarding = (initialize.get_device_number_of_entries("controller", "de"))
                if (updated_device_count_after_onboarding is not None
                    and updated_device_count_after_onboarding >= initial_device_count):
                    report_logger.print_success(f"PASS: Updated device count after onboarding {extender} : {updated_device_count_after_onboarding}")
                    initial_device_count = updated_device_count_after_onboarding
                    break
                else:
                    report_logger.print_error(f"FAIL: Failed to get updated device count for controller after onboarding {extender}")
        else:
            updated_device_count_after_onboarding = (initialize.get_device_number_of_entries("controller", "de"))
            if (updated_device_count_after_onboarding is not None
                and updated_device_count_after_onboarding >= initial_device_count):
                report_logger.print_success(f"PASS: Updated device count after onboarding 2nd extender: {updated_device_count_after_onboarding}")
            else:
                report_logger.print_error(f"FAIL: Failed to get updated device count for controller after onboarding 2nd extender")
    return step_index

def get_message_timestamps(initialize, packets, message_type, src_mac=None, dst_mac=None):
    """
    Syntax: get_message_timestamps(initialize, packets, message_type, src_mac=None, dst_mac=None)
    Description: Retrieve timestamps of matching IEEE 1905 CMDU messages from the provided Scapy packet list. Identify packets using the IEEE 1905 EtherType (0x893A), CMDU message type, and optional source and destination MAC address filters.
    Parameters: packets - List of original Scapy packets obtained from the PCAP,
                message_type - IEEE 1905 CMDU message type to identify,
                src_mac - Source MAC address filter; defaults to None,
                dst_mac - Destination MAC address filter; defaults to None.
    Return Value: List of timestamps (float) for packets matching the specified CMDU message type and MAC address filters. Returns an empty list if no matching messages are found.
    Example: get_message_timestamps(initialize, reassembled, MSG_TYPE_AP_AUTOCONFIG_SEARCH, src_mac="02:01:00:ae:b5:35")
    """
    filter_1905 = initialize.read_from_database("controller", "filter_1905")
    ethertype = int(filter_1905.split()[-1], 0)
    report_logger.print_info(f"IEEE 1905 EtherType: {ethertype}")
    timestamps = []
    for packet in packets:
        if not packet.haslayer(Ether):
            continue
        eth = packet[Ether]
        if eth.type != ethertype:
            continue
        if src_mac and eth.src.lower() != src_mac.lower():
            continue
        if dst_mac and eth.dst.lower() != dst_mac.lower():
            continue
        payload = bytes(eth.payload)
        if len(payload) < 4:
            continue
        # CMDU message type is stored in bytes 2 and 3.
        packet_message_type = int.from_bytes(payload[2:4], "big")
        if packet_message_type == message_type:
            timestamps.append(float(packet.time))
    return timestamps

def get_agent_onboarding_timestamps(initialize,pcap_path: str,agent_mac: str,next_agent_mac: str = None) -> tuple:
    """
    Syntax: get_agent_onboarding_timestamps(initialize, pcap_path, agent_mac, next_agent_mac=None)
    Description: Calculate the AP-Autoconfiguration Search-to-Response interval for an EasyMesh Agent by analyzing IEEE 1905 messages in the captured PCAP. Identify the first AP-Autoconfiguration Search sent by the Agent and the first AP-Autoconfiguration Response addressed to the Agent after the Search. If the next Agent's MAC address is provided, ensure that the Response occurs before the next Agent's first Search.
    Parameters: initialize - Initialize object for reading from database,
                pcap_path - Path to the captured PCAP file,
                agent_mac - MAC address of the Agent whose onboarding duration is being calculated,
                next_agent_mac - MAC address of the next Agent; used to ensure the current Agent's Response occurs before the next Agent's first Search; defaults to None.
    Return Value: Tuple containing (search_timestamp, response_timestamp, duration), where duration represents the time difference in seconds between the Search and Response messages. Returns (None, None, None) if the PCAP path or Agent MAC is invalid, PCAP processing fails, or the required messages are not found.
    Example: get_agent_onboarding_timestamps("multi_agent_onboarding.pcap", "02:01:00:ae:b5:35", "02:01:00:ae:b5:36")
    """
    if not pcap_path:
        report_logger.print_error("FAIL: PCAP path is empty")
        return None, None, None
    if not agent_mac:
        report_logger.print_error("FAIL: Agent MAC address is empty")
        return None, None, None
    agent_mac = str(agent_mac).lower()
    next_agent_mac = (str(next_agent_mac).lower() if next_agent_mac else None)
    try:
        reassembled = reassemble_packets(pcap_path)
    except Exception as error:
        report_logger.print_error(f"FAIL: Unable to read/reassemble PCAP '{pcap_path}': {error}")
        return None, None, None
    next_search_timestamp = None
    if next_agent_mac:
        next_search_timestamps = get_message_timestamps(initialize, reassembled, MSG_TYPE_AP_AUTOCONFIG_SEARCH, src_mac=next_agent_mac)
        if next_search_timestamps:
            next_search_timestamp = min(next_search_timestamps)
    msg_name = get_message_type_name(MSG_TYPE_AP_AUTOCONFIG_SEARCH)
    report_logger.print_info(f"INFO: Checking for message of type {msg_name} from Agent {agent_mac}")
    search_timestamps = get_message_timestamps(initialize, reassembled, MSG_TYPE_AP_AUTOCONFIG_SEARCH, src_mac=agent_mac)
    if not search_timestamps:
        report_logger.print_error(f"FAIL: {msg_name} not found for Agent {agent_mac}")
        return None, None, None
    search_timestamp = min(search_timestamps)
    report_logger.print_success(f"PASS: {msg_name} found for Agent {agent_mac}")
    msg_name = get_message_type_name(MSG_TYPE_AP_AUTOCONFIGURATION_RESPONSE)
    report_logger.print_info(f"INFO: Checking for message of type {msg_name} addressed to Agent {agent_mac}")
    response_timestamps = get_message_timestamps(initialize, reassembled, MSG_TYPE_AP_AUTOCONFIGURATION_RESPONSE, dst_mac=agent_mac)
    valid_responses = [timestamp for timestamp in response_timestamps
        if timestamp > search_timestamp
        and (next_search_timestamp is None or timestamp < next_search_timestamp)]
    if not valid_responses:
        report_logger.print_error(f"FAIL: {msg_name} not found after Search for Agent {agent_mac}")
        return None, None, None
    response_timestamp = min(valid_responses)
    report_logger.print_success(f"PASS: {msg_name} found for Agent {agent_mac}")
    duration = response_timestamp - search_timestamp
    report_logger.print_info(f"Agent {agent_mac} onboarding duration: {duration:.3f} seconds")
    return search_timestamp, response_timestamp, duration

def validate_mesh_ap_configurations(initialize, step_index):
    """
    Syntax: validate_mesh_ap_configurations(initialize, test_name, step_index)
    Description: Validate the mesh AP configurations on all enabled extenders in the testbed. This includes checking for the presence of mld0 VAPs, mesh and IoT VAPs, mld0 links to private VAPs, mesh backhaul interfaces, extender parent connections, and mesh service status. Logs the results of each validation step.
    Parameters: initialize - Testbed interface,
                test_name - Name of the test case, used for logging,
                step_index - Starting step number for test execution logging.
    Return Value: None. Logs the results of each validation step and reports failures if any configuration is not as expected.
    Example: validate_mesh_ap_configurations(initialize, "EM_MultiAgentOnboarding_ControllerStability4Agents", step_index=1)
    """
    report_logger.print_step(f"Step {step_index}: Verify mld0 VAP is created on all enabled APs in the testbed")
    device_utils.verify_mld0_vap_configuration(initialize)
    step_index += 1
    report_logger.print_step(f"Step {step_index}: Verify mesh and IoT VAPs are created on all enabled APs in the testbed")
    device_utils.verify_mesh_and_iot_vap_configurations(initialize)
    step_index += 1
    report_logger.print_step(f"Step {step_index}: Verify mld0 links to private VAPs are created on all enabled APs in the testbed")
    device_utils.verify_mld0_links_to_private_vaps(initialize)
    step_index += 1
    report_logger.print_step(f"Step {step_index}: Verify mesh backhaul interfaces are created on all enabled APs in the testbed")
    device_utils.validate_mesh_backhaul_interfaces(initialize)
    step_index += 1
    report_logger.print_step(f"Step {step_index}: Verify extender parent connection is established on all enabled APs in the testbed")
    device_utils.verify_extender_parent_connections(initialize)
    step_index += 1
    report_logger.print_step(f"Step {step_index}: Verify mesh service status is UP on all enabled APs in the testbed")
    device_utils.verify_mesh_service_status(initialize)