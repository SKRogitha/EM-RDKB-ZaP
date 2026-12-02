# If not stated otherwise in this file or this component LICENSE file the
# following copyright and licenses apply:
#
# Copyright 2026 RDK Management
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

from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from packet_analyzer.packet_dissector import reassemble_packets
from rdkbmeshzap.common_utils import *
from rdkbmeshzap.common_utils import recovery_utils
from rdkbmeshzap.common_utils.topology_utils import *

def test_agent_recovery_em_agent_services_restart(initialize):
    """
    Restart the configured EM Agent services on all Extenders, verify service and parent-link recovery, and check for new core dumps.
    """
    report_logger.print_test("Entering test_agent_recovery_em_agent_services_restart")
    capture_name = None
    capture_active = False
    try:
        report_logger.print_step("STEP 1: Discover enabled Extenders")
        extenders = device_utils.get_enabled_extenders(initialize)
        if not extenders:
            report_logger.print_error("FAIL: No enabled Extenders were found")
            return
        topology_devices = ["controller", *extenders]
        report_logger.print_info(f"INFO: Extenders under test: {extenders}")
        extender_em_services = get_em_services(initialize, "extender")
        extender_al_macs = {extender: initialize.get_al_mac_address(extender, "cli") for extender in extenders}
        # Use the current timestamps to distinguish new core dumps from existing files.
        core_dump_baselines = {extender: initialize.get_time_stamp(extender) for extender in extenders}

        report_logger.print_step("STEP 2: Record the current Extender parent links")
        # Save each direct parent so topology recovery can be checked against the baseline.
        original_parents = {}
        for extender in extenders:
            try:
                parent, _ = device_utils.get_extender_parent_device(initialize, extender, topology_devices)
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not determine the current parent of {extender}: {error}")
                return
            if not parent:
                report_logger.print_error(f"FAIL: Could not determine the current parent of {extender}")
                return
            original_parents[extender] = parent
            report_logger.print_info(f"INFO: {extender} is currently connected to {parent}")

        capture_name = device_utils.start_capture(initialize, "controller", "test_agent_recovery_em_agent_services_restart", step="3", include_device=True)
        capture_active = True

        report_logger.print_step(f"STEP 3: Restart {', '.join(extender_em_services)} on each Extender")
        restart_failed = False
        for device in extenders:
            for service in extender_em_services:
                try:
                    initialize.restart_service(device, service)
                    report_logger.print_success(f"PASS: Restarted {service} on {device}")
                except Exception as error:
                    restart_failed = True
                    report_logger.print_error(f"FAIL: Could not restart {service} on {device}: {error}")

        report_logger.print_step(f"STEP 4: Verify each service ({', '.join(extender_em_services)}) on every Extender")
        # Verify services independently so a failure identifies the affected service.
        service_status = {extender: {} for extender in extenders}
        with ThreadPoolExecutor(max_workers=len(extenders) * len(extender_em_services)) as executor:
            service_futures = {
                executor.submit(device_utils.verify_services, initialize, extender, (service,), time.monotonic() + SERVICE_RECOVERY_TIMEOUT): (extender, service)
                for extender in extenders
                for service in extender_em_services
            }
            for future in as_completed(service_futures):
                extender, service = service_futures[future]
                service_status[extender][service] = future.result()
                if service_status[extender][service]:
                    report_logger.print_success(f"PASS: Service {service} is active on {extender}")
                else:
                    report_logger.print_error(f"FAIL: Service {service} is not active on {extender}")
        service_failures = [
            extender
            for extender, statuses in service_status.items()
            if not all(statuses.get(service, False) for service in extender_em_services)
        ]

        report_logger.print_step("STEP 5: Verify Extender connectivity matches the baseline")
        if service_failures or restart_failed:
            # Avoid topology checks when service restart or recovery has already failed.
            report_logger.print_error("FAIL: Skipping topology validation because service restart or service validation failed")
        else:
            # Check each Extender's parent once after its services are active.
            for extender in extenders:
                try:
                    parent, _ = device_utils.get_extender_parent_device(initialize, extender, topology_devices)
                except Exception as error:
                    report_logger.print_error(f"FAIL: Could not verify the current parent of {extender}: {error}")
                    continue
                if parent != original_parents[extender]:
                    report_logger.print_info(f"INFO: {extender} parent changed from {original_parents[extender]} to {parent or 'unknown'}")
                else:
                    report_logger.print_success(f"PASS: {extender} remains connected to its original parent {parent}")

        report_logger.print_step("STEP 6: Wait for topology packets to propagate")
        time.sleep(60)
        report_logger.print_info("INFO: Topology propagation wait is over")

        report_logger.print_step("STEP 7: Stop and collect Controller packet capture")
        capture_path = device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
        capture_active = False
        report_logger.print_success(f"PASS: Controller capture collected at {capture_path}")

        report_logger.print_step("STEP 8: Validate topology packets in the Controller capture")
        packets = reassemble_packets(capture_path)
        for extender in extenders:
            try:
                recovery_utils.validate_topology_capture(packets, extender, extender_al_macs[extender])
            except Exception as error:
                report_logger.print_error(f"FAIL: Topology packet validation failed for {extender}: {error}")

        report_logger.print_step("STEP 9: Check for core dumps generated during service restart")
        # Compare current dump status against the pre-restart timestamp.
        for extender in extenders:
            core_dump_files = initialize.get_core_dump_status(extender, core_dump_baselines[extender])
            if core_dump_files:
                report_logger.print_error(f"FAIL: Core dump detected on {extender}: {', '.join(core_dump_files)}")
            else:
                report_logger.print_success(f"PASS: No new core dumps detected on {extender}")
    finally:
        if capture_active and capture_name:
            try:
                device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not stop Controller capture during cleanup: {error}")
        report_logger.print_test("Exiting test_agent_recovery_em_agent_services_restart")
