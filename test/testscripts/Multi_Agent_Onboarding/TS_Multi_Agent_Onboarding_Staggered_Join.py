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
from rdkbmeshzap.common_utils import report_logger, device_utils, onboarding_utils

def test_multi_agent_onboarding_staggered_join(initialize):
    """
    Verify that when 2 Agents are already onboarded and a 3rd Agent joins
    mid-sequence (staggered onboarding), the Controller correctly onboards
    the new Agent without disrupting the existing 2 Agents' topology state.
    """
    report_logger.print_test("Entering test_multi_agent_onboarding_staggered_join")
    try:
        step_index = 1
        report_logger.print_step(f"STEP {step_index}: Get Enabled Extenders ")
        extenders = device_utils.get_enabled_extenders(initialize)
        report_logger.print_info(f"INFO: Enabled extenders for sequential onboarding: {extenders}")
        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Retrieving and storing device index into the database for controller and enabled extenders")
        devices = ["controller"] + device_utils.get_enabled_extenders(initialize)
        for device in devices:
            device_mac = initialize.read_from_database(device, "2g_radio_mac")
            device_utils.retrieve_and_store_device_index(initialize, device, device_mac)
        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Get device ID for controller and enabled extenders from DataElements")
        step_passed = True
        present_devices = []
        index = []

        if initialize.read_from_database("controller", "device_present"):
            controller_index = initialize.read_from_database("controller", "controller_device_index")
            present_devices.append("controller")
            index.append(controller_index)
        devices = device_utils.get_enabled_extenders(initialize)
        for device in devices:
            if initialize.read_from_database(device, "device_present"):
                present_devices.append(device)
                index.append(
                    initialize.read_from_database("controller", f"{device}_device_index"))
            else:
                report_logger.print_info(f"{device} is not present in the network. Skipping device ID retrieval.")
        device_ids = {}
        for i in range(len(index)):
            device = present_devices[i]
            ids = initialize.get_device_id( "controller", index[i], "de")
            if not ids:
                report_logger.print_error(f"FAIL: Failed to get device ID for {device} from DataElements")
                step_passed = False
            else:
                device_ids[device] = ids
                report_logger.print_info(f"INFO: Device ID for {device} retrieved successfully: {ids}")
        if step_passed:
            report_logger.print_success("PASS: Device IDs for controller and enabled extenders retrieved successfully.")
        step_index = onboarding_utils.perform_onboarding_and_verify(
            initialize,
            onboarding_type="staggered",
            extenders= extenders,
            step_index=step_index)
        step_index += 1
        onboarding_utils.validate_mesh_ap_configurations(initialize, step_index)
    finally:
        report_logger.print_test("Exiting test_multi_agent_onboarding_staggered_join")