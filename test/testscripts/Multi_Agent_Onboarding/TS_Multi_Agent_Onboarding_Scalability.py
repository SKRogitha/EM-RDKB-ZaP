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

import time
import pytest
from rdkbmeshzap.common_utils import report_logger,device_utils,onboarding_utils

MAX_CONNECT_ATTEMPTS = 40
CONNECT_RETRY_INTERVAL = 5
TOPOLOGY_TIMEOUT = 200
TOPOLOGY_POLL_INTERVAL = 5

def test_multi_agent_onboarding_scalability(initialize):
    """
    Verify onboarding scalability at 1-Agent, 2-Agent and 3-Agent scale.
    Each scale point starts with all enabled Agents powered OFF and the
    Controller topology returned to the Controller-only baseline.
    Selected Agents are powered ON sequentially and validated.
    """
    report_logger.print_test("Entering test_multi_agent_onboarding_scalability")
    all_results = {}
    capture_name = None
    step_index = 1
    SCALE_POINTS = []
    try:
        report_logger.print_step(f"STEP {step_index}: Get enabled Agents from the testbed")
        extenders = device_utils.get_enabled_extenders(initialize)
        SCALE_POINTS = range(1, min(len(extenders), 3) + 1)
        report_logger.print_info(f"INFO: Enabled Agents selected for scalability test: {extenders}")
        if not extenders:
            report_logger.print_error("FAIL: No enabled Agents found in the testbed")
        report_logger.print_info(f"INFO: Scalability scale points to execute: {list(SCALE_POINTS)}")
        for scale in SCALE_POINTS:
            selected_extenders = extenders[:scale]
            scale_results = []
            capture_name = None
            report_logger.print_title(f"Starting {scale}-Agent Onboarding Scalability Test")
            # Power OFF every configured Agent to isolate this scale point.
            step_index += 1
            report_logger.print_step(f"STEP {step_index}: Power OFF all enabled Agents")
            initialize.connect_with_device("pdu")
            try:
                for extender in extenders:
                    pdu_port = initialize.read_from_database("pdu", extender)
                    if pdu_port is None:
                        report_logger.print_error(f"PDU port is not configured for {extender}")
                    report_logger.print_info(f"INFO: Powering OFF {extender} on PDU port {pdu_port}")
                    initialize.pdu_off("pdu", pdu_port)
                    try:
                        initialize.close_connection(extender)
                    except Exception:
                        pass
            finally:
                initialize.close_connection("pdu")
            time.sleep(10)
            # Reboot Controller before beginning this independent scale point.
            step_index += 1
            report_logger.print_step(f"STEP {step_index}: Reboot Controller to reset topology")
            initialize.reboot_device("controller", "cli")
            initialize.close_connection("controller")
            time.sleep(30)  # let the device actually go down
            for i in range(1, 51):
                if initialize.connect_with_device("controller"):
                    report_logger.print_success("PASS: Connection SUCCESS with 'Controller'")
                    break
                report_logger.print_info(f"INFO: Attempt {i}: Connection FAILED with 'Controller', retrying")
                time.sleep(10)
            else:
                report_logger.print_error("FAIL: Could not re-establish connection with controller")
                pytest.fail("Could not re-establish connection with - controller")
            # Confirm the Controller-only DataElements topology baseline.
            step_index += 1
            report_logger.print_step(f"STEP {step_index}: Verify Controller-only topology baseline")
            baseline_deadline = time.monotonic() + TOPOLOGY_TIMEOUT
            initial_count = None
            while time.monotonic() < baseline_deadline:
                try:
                    initial_count = ( initialize.get_device_number_of_entries("controller", "de"))
                except Exception as error:
                    report_logger.print_info(f"INFO: Waiting for Controller DataElements: {error}")
                if initial_count == 1:
                    break
                time.sleep(TOPOLOGY_POLL_INTERVAL)
            if initial_count != 1:
                report_logger.print_error(f"Controller topology did not return to the clean baseline. Expected DeviceNumberOfEntries=1, got {initial_count}")
            report_logger.print_success("PASS: Controller-only topology baseline verified")
            # Start a separate capture for this scale point.
            report_logger.print_title(f" Start IEEE 1905 capture for {scale}-Agent scale")
            step_index += 1
            capture_name = device_utils.start_capture(initialize,"controller",f"multi_agent_onboarding_scale_{scale}_agents",step_index)          
            expected_count = 1
            # Power ON and validate the selected Agents one by one.
            for agent_number, extender in enumerate(selected_extenders, start=1):
                step_index += 1
                report_logger.print_step(f"STEP {step_index}: Onboard Agent {agent_number}/{scale}: {extender}")
                initialize.connect_with_device("pdu")
                try:
                    pdu_port = initialize.read_from_database("pdu", extender)
                    if pdu_port is None:
                        pytest.fail(f"PDU port is not configured for {extender}")
                    report_logger.print_info(f"INFO: Powering ON {extender} on PDU port {pdu_port}")
                    initialize.pdu_on("pdu", pdu_port)
                finally:
                    initialize.close_connection("pdu")
                # Wait for Agent CLI/SSH connectivity.
                connected = False
                for attempt in range(1, MAX_CONNECT_ATTEMPTS + 1):
                    report_logger.print_info(f"INFO: Connecting to {extender}, attempt {attempt}/{MAX_CONNECT_ATTEMPTS}")
                    try:
                        if initialize.connect_with_device(extender) is True:
                            connected = True
                            break
                    except Exception as error:
                        report_logger.print_info( f"INFO: {extender} is not reachable yet: {error}")                       
                    time.sleep(CONNECT_RETRY_INTERVAL)
                if not connected:
                    report_logger.print_error(f"FAIL: Unable to connect with {extender}")
                    scale_results.append({
                        "agent": extender,
                        "agent_mac": None,
                        "onboarding_success": False,
                        "pcap_duration": None})
                    continue
                report_logger.print_success(f"PASS: Connection established with {extender}")
                # Verify that Controller topology count includes this Agent.
                expected_count += 1
                onboarding_deadline = time.monotonic() + TOPOLOGY_TIMEOUT
                device_count = None
                while time.monotonic() < onboarding_deadline:
                    try:
                        device_count = (initialize.get_device_number_of_entries("controller", "de"))
                    except Exception as error:
                        report_logger.print_info(f"INFO: Could not retrieve Controller device count yet: {error}")
                    if (device_count is not None
                        and device_count >= expected_count):
                        break
                    time.sleep(TOPOLOGY_POLL_INTERVAL)
                if (device_count is None
                    or device_count < expected_count):
                    report_logger.print_error(f"FAIL: Controller device count did not reach {expected_count} after onboarding {extender}; last value={device_count}")
                    expected_count -= 1
                    scale_results.append({
                        "agent": extender,
                        "agent_mac": None,
                        "onboarding_success": False,
                        "pcap_duration": None})
                    continue
                report_logger.print_success(f"PASS: Controller device count is {device_count} after onboarding {extender}")
                # Retrieve the Agent AL MAC for filtering its PCAP messages.
                try:
                    agent_mac = initialize.get_collocated_agent_mac(extender)
                except Exception as error:
                    report_logger.print_error(f"FAIL: Could not retrieve AL MAC for {extender}: {error}")
                    agent_mac = None
                if not agent_mac:
                    report_logger.print_error(f"FAIL: Collocated Agent MAC is unavailable for {extender}")
                    scale_results.append({
                        "agent": extender,
                        "agent_mac": None,
                        "onboarding_success": False,
                        "pcap_duration": None,
                    })
                    continue
                agent_mac = str(agent_mac).lower()
                report_logger.print_success( f"PASS: {extender} is present in Controller topology; {extender} MAC: {agent_mac}")
                scale_results.append({
                    "agent": extender,
                    "agent_mac": agent_mac,
                    "onboarding_success": True,
                    "pcap_duration": None,
                })
            time.sleep(20)  # Allow time for the last Agent to complete onboarding.
            # Stop and download the Controller capture.
            step_index += 1
            report_logger.print_step(f"STEP {step_index}: Stop and collect Controller capture")
            capture_path = device_utils.stop_and_collect_capture(initialize,"controller",capture_name)
            capture_name = None
            if not capture_path:
                report_logger.print_error(f"PCAP capture path was not returned for {scale}-Agent scale")
            report_logger.print_success(f"PASS: Capture collected: {capture_path}")
            # Analyze the AP-Autoconfiguration Search-to-Response interval.
            step_index += 1
            report_logger.print_step(f"STEP {step_index}: Analyze IEEE 1905 packets")
            for result_index, result in enumerate(scale_results):
                if not result["onboarding_success"]:
                    continue
                next_agent_mac = None
                for next_result in scale_results[result_index + 1:]:
                    if (next_result["onboarding_success"]
                        and next_result["agent_mac"]):
                        next_agent_mac = next_result["agent_mac"]
                        break
                (search_time,response_time, duration) = onboarding_utils.get_agent_onboarding_timestamps(initialize,capture_path,result["agent_mac"],next_agent_mac)
                if duration is None:
                    report_logger.print_error(f"FAIL: Search-to-ACK timing could not be measured for {result['agent']}")
                    result["onboarding_success"] = False
                    continue
                result["pcap_duration"] = duration
                report_logger.print_success(f"PASS: {result['agent']} Search-to-Response interval: {duration:.3f} seconds")
                report_logger.print_info(f"INFO: AP-Autoconfiguration Search timestamp: {search_time}")
                report_logger.print_info( f"INFO: AP-Autoconfiguration Response timestamp: {response_time}")
            all_results[scale] = scale_results
        # Summarize onboarding success and packet-based timing for each scale.
        report_logger.print_title("Multi-Agent Onboarding Scalability Summary")
        failures = []
        for scale in SCALE_POINTS:
            results = all_results.get(scale, [])
            successful = [
                result for result in results
                if result["onboarding_success"]]
            durations = [
                result["pcap_duration"]
                for result in successful
                if result["pcap_duration"] is not None]
            report_logger.print_info(f"Scale: {scale} Agent(s)")
            report_logger.print_info(f"Successful onboardings: {len(successful)}/{scale}")
            success_rate = len(successful) * 100.0 / scale
            report_logger.print_info( f"Onboarding success rate: {success_rate:.2f}%")
            if durations:
                average_time = sum(durations) / len(durations)
                report_logger.print_info(f"Average Search-to-Response interval: {average_time:.3f} seconds")
            else:
                average_time = None
                report_logger.print_error(f"FAIL: No valid packet timing measurements for {scale}-Agent scale")
            if len(successful) != scale:
                failures.append(f"{scale}-Agent scale: {len(successful)}/{scale} Agents passed")
            if average_time is None:
                failures.append(f"{scale}-Agent scale: no valid packet timing data")
        report_logger.print_title("Average Search-to-ACK Interval Comparison")
        for scale in SCALE_POINTS:
            durations = [
                result["pcap_duration"]
                for result in all_results.get(scale, [])
                if result["onboarding_success"]
                and result["pcap_duration"] is not None]
            if durations:
                report_logger.print_info(f"{scale} Agent(s): {sum(durations) / len(durations):.3f} seconds")
        if failures:
            report_logger.print_error(f"FAIL: Multi-Agent Onboarding Scalability Test failed:\n- {chr(10)}- ".join(failures))
        report_logger.print_success("PASS: Multi-Agent Onboarding Scalability Test completed")
    finally:
        # Stop a capture if an earlier test step failed.
        if capture_name:
            try:
                device_utils.stop_and_collect_capture(initialize,"controller",capture_name)            
            except Exception as error:
                report_logger.print_error(f"FAIL: Capture cleanup failed: {error}")
        report_logger.print_test("Exiting test_multi_agent_onboarding_scalability")