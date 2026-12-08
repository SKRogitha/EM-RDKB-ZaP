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

import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from packet_analyzer.packet_dissector import reassemble_packets
from rdkbmeshzap.common_utils import device_utils, report_logger
from rdkbmeshzap.common_utils import recovery_utils

def test_agent_recovery_consecutive_reboots(initialize):
    """
    Verify all Extenders meet the recovery KPI across consecutive reboot cycles.
    """
    report_logger.print_test("Entering test_agent_recovery_consecutive_reboots")
    capture_names = {}
    capture_started = set()
    capture_paths = {}
    extender_al_macs = {}
    all_extenders = []
    recovered_extenders = set()
    failed_cycles = {}
    try:
        report_logger.print_step("STEP 1: Discover all enabled Extenders")
        extenders = device_utils.get_enabled_extenders(initialize)
        if not extenders:
            report_logger.print_error("FAIL: No enabled Extenders found in infra.yaml")
            return
        all_extenders = list(extenders)
        recovered_extenders.update(extenders)
        report_logger.print_info(f"INFO: Enabled extenders for this recovery test: {extenders}")
        for extender in extenders:
            # Store each extender AL MAC for topology validation.
            extender_al_macs[extender] = initialize.get_al_mac_address(extender, "cli")
        for cycle in range(1, recovery_utils.REBOOT_CYCLES + 1):
            step = cycle + 1
            # Repeat reboot and recovery checks for each configured cycle.
            report_logger.print_step(f"STEP {step}: Extender recovery cycle {cycle}/{recovery_utils.REBOOT_CYCLES}")
            step_offset = int(cycle == recovery_utils.REBOOT_CYCLES)
            if step_offset:
                # Capture controller traffic during the final cycle for topology validation.
                report_logger.print_info(f"INFO: Cycle {cycle} is about to start. Controller capture will run during this cycle to validate topology after {recovery_utils.REBOOT_CYCLES} consecutive reboots.")
                capture_names["controller"] = device_utils.start_capture(initialize, "controller", "test_agent_recovery_consecutive_reboots", step=f"{step}.1", include_device=True)
                capture_started.add("controller")

            # Reboot all Extenders concurrently and retain any command failures.
            report_logger.print_step(f"STEP {step}.{1 + step_offset}: Reboot all Extenders")
            # Record each Extender's boot ID to verify it changes after reboot.
            pre_reboot_boot_ids = {
                extender: initialize.get_device_boot_id(extender, method="cli")
                for extender in extenders
            }
            cycle_start = time.monotonic()
            reboot_errors = {}
            with ThreadPoolExecutor(max_workers=len(extenders)) as executor:
                reboot_futures = {
                    executor.submit(initialize.reboot_device, extender, method="cli"): extender
                    for extender in extenders
                }
                for future in as_completed(reboot_futures):
                    extender = reboot_futures[future]
                    try:
                        future.result()
                    except Exception as error:
                        reboot_errors[extender] = error
            for extender in extenders:
                if extender in reboot_errors:
                    failed_cycles.setdefault(extender, cycle)
                    recovered_extenders.discard(extender)
                    report_logger.print_error(f"FAIL: {extender}: cycle {cycle} reboot command failed: {reboot_errors[extender]}")
                else:
                    report_logger.print_info(f"INFO: Reboot command executed for {extender}")

            # Recover Extenders concurrently within the cycle's shared KPI window.
            report_logger.print_step(f"STEP {step}.{2 + step_offset}: Recover Extenders concurrently")
            recovery_times = {}
            threads = []
            for extender in extenders:
                thread = threading.Thread(
                    # Recover each extender within the configured KPI window.
                    target=recovery_utils.recover_device,
                    kwargs={
                        "initialize": initialize,
                        "device": extender,
                        "started_at": cycle_start,
                        "results": recovery_times,
                        "recovery_type": "agent",
                        "pre_reboot_boot_id": pre_reboot_boot_ids[extender],
                    },
                    name=f"recover-{extender}-cycle-{cycle}",
                )
                threads.append(thread)
                thread.start()
            for thread in threads:
                thread.join()

            # Collect Extenders that recovered and remain reachable.
            reachable_extenders = []
            for extender in extenders:
                result = recovery_times.get(extender)
                if isinstance(result, BaseException):
                    failed_cycles.setdefault(extender, cycle)
                    recovered_extenders.discard(extender)
                    continue
                if result is False:
                    failed_cycles.setdefault(extender, cycle)
                    recovered_extenders.discard(extender)
                    continue
                if result is None:
                    failed_cycles.setdefault(extender, cycle)
                    recovered_extenders.discard(extender)
                    report_logger.print_error(f"FAIL: {extender}: cycle {cycle} recovery result is unavailable")
                    continue
                if not initialize.is_device_alive(extender):
                    failed_cycles.setdefault(extender, cycle)
                    recovered_extenders.discard(extender)
                    report_logger.print_error(f"FAIL: {extender}: not reachable after cycle {cycle}")
                    continue
                reachable_extenders.append(extender)

            if reachable_extenders:
                report_logger.print_step(f"STEP {step}.{3 + step_offset}: Report reachable Extenders and recovery times after cycle {cycle}")
                for extender in reachable_extenders:
                    result = recovery_times[extender]
                    report_logger.print_success(f"PASS: {extender} is reachable and recovered in {result:.1f}s during cycle {cycle}")
            if not reachable_extenders:
                recovery_utils.print_recovery_summary(all_extenders, recovered_extenders, step=f"STEP {step}.{3 + step_offset}", scope=f"through cycle {cycle}", failed_cycles=failed_cycles)
                return

            extenders = reachable_extenders
        report_logger.print_info(f"INFO: All Extender reboot cycles completed; checking parent links after cycle {recovery_utils.REBOOT_CYCLES}")
        tail_step = recovery_utils.REBOOT_CYCLES + 2

        # Confirm each remaining Extender is attached to an expected upstream device.
        report_logger.print_step(f"STEP {tail_step}: Validate Extender parent links")
        for extender in extenders:
            try:
                # Match the backhaul BSSID to an upstream device.
                parent, _ = device_utils.get_extender_parent_device(initialize, extender, ["controller", *extenders])
                if not parent:
                    report_logger.print_error(f"FAIL: {extender}: upstream parent was not identified")
                else:
                    report_logger.print_success(f"PASS: {extender} is connected to {parent}")
            except Exception as error:
                report_logger.print_error(f"FAIL: {extender}: parent lookup failed: {error}")

        # Allow topology updates to propagate before stopping the capture.
        report_logger.print_step(f"STEP {tail_step + 1}: Wait for topology packets to propagate")
        time.sleep(60)
        report_logger.print_info("INFO: Topology propagation wait is over; proceeding to capture validation")

        # Stop and download the final-cycle controller capture.
        report_logger.print_step(f"STEP {tail_step + 2}: Stop and collect the controller packet capture")
        capture_paths["controller"] = device_utils.stop_and_collect_capture(initialize, "controller", capture_names["controller"])
        capture_started.remove("controller")
        report_logger.print_success(f"PASS: Controller capture collected at {capture_paths['controller']}")

        # Check captured topology messages against each remaining Extender AL MAC.
        report_logger.print_step(f"STEP {tail_step + 3}: Validate topology messages in the controller capture")
        # Reassemble the pcap for IEEE 1905 message validation.
        packets = reassemble_packets(capture_paths["controller"])
        for index, extender in enumerate(extenders, start=1):
            report_logger.print_step(f"STEP {tail_step + 3}.{index}: Validate topology traffic for {extender}")
            try:
                # Check for topology messages associated with this extender AL MAC.
                recovery_utils.validate_topology_capture(packets, extender, extender_al_macs[extender])
            except Exception as error:
                report_logger.print_error(f"FAIL: {extender}: capture validation failed: {error}")
        recovery_utils.print_recovery_summary(all_extenders, recovered_extenders, step=f"STEP {tail_step + 4}", scope=f"across {recovery_utils.REBOOT_CYCLES} consecutive reboot cycles", failed_cycles=failed_cycles)

    finally:
        # Collect captures left active after an early exit.
        for extender in capture_started:
            capture_name = capture_names.get(extender)
            if not capture_name:
                continue
            try:
                device_utils.stop_and_collect_capture(initialize, extender, capture_name)
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not stop {extender} capture during cleanup: {error}")
        report_logger.print_test("Exiting test_agent_recovery_consecutive_reboots")
