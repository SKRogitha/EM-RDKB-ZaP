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
from rdkbmeshzap.common_utils import *
from rdkbmeshzap.common_utils import recovery_utils
from rdkbmeshzap.common_utils.topology_utils import *

def test_agent_recovery_daisy_chain_reboot(initialize):
    """
    Verify daisy chain recovery by rebooting extenders in the chain while leaving
    other mesh extenders untouched, then validating all extenders recover.
    """
    report_logger.print_test("Entering test_agent_recovery_daisy_chain_reboot")
    stop_monitoring = threading.Event()
    monitor_threads = []
    poll_failures = {}

    try:
        # Discover all enabled extenders
        report_logger.print_step("STEP 1: Discover all enabled Extenders")
        all_extenders = device_utils.get_enabled_extenders(initialize)
        if not all_extenders:
            report_logger.print_error("FAIL: No enabled Extenders found in infra.yaml")
            return
        report_logger.print_info(f"INFO: Total enabled extenders: {all_extenders}")

        # Determine the Mesh topology and identify the daisy chain.
        report_logger.print_step("STEP 2: Determine the Mesh Topology and Identify the Daisy Chain")

        # Require a hybrid topology with both daisy-chain and star Extenders.
        report_logger.print_step("STEP 2.1: Classify Mesh topology")
        extender_parents = {}
        devices = ["controller", *all_extenders]
        for extender in all_extenders:
            parent, bssid = device_utils.get_extender_parent_device(initialize, extender, devices)
            if not parent or parent == extender:
                report_logger.print_error(f"FAIL: {extender} is not connected to a testbed device (BSSID: {bssid or 'unknown'})")
                return
            extender_parents[extender] = parent
        for extender, parent in extender_parents.items():
            report_logger.print_info(f"INFO: {extender} parent is {parent}")
        topology_type = classify_topology(["controller"] + all_extenders, extender_parents)
        if topology_type is None:
            report_logger.print_error("FAIL: Could not classify topology")
            return
        if topology_type != "hybrid":
            report_logger.print_error(f"FAIL: Topology is {topology_type}, not hybrid")
            report_logger.print_error("FAIL: This test requires a hybrid topology (daisy chain + star branches)")
            return
        report_logger.print_success(f"PASS: Topology is hybrid (daisy chain + star branches)")

        # Validate parent paths and build the graph used to identify the daisy chain.
        report_logger.print_step("STEP 2.2: Validate Parent Paths and Build the Graph to Identify the Daisy Chain")
        if not validate_parent_chains(extender_parents):
            return
        children_map = {extender: [] for extender in all_extenders}
        for extender, parent in extender_parents.items():
            if parent and parent in all_extenders:
                children_map[parent].append(extender)
        report_logger.print_info(f"INFO: Parent-child relationships established")

        # Extract daisy-chain Extenders from the parent-child graph.
        report_logger.print_step("STEP 2.3: Extract daisy chain Extenders from Hybrid Topology")
        chain_roots = [
            extender
            for extender in all_extenders
            if extender_parents.get(extender) == "controller"
            and children_map[extender]
        ]
        if len(chain_roots) != 1:
            report_logger.print_error(f"FAIL: Expected one daisy-chain root, found {len(chain_roots)}: {chain_roots}")
            return
        daisy_chain_extenders = [chain_roots[0]]
        current = chain_roots[0]
        while children_map[current]:
            if len(children_map[current]) != 1:
                report_logger.print_error(f"FAIL: Daisy-chain path branches at {current}: {children_map[current]}")
                return
            next_extender = children_map[current][0]
            daisy_chain_extenders.append(next_extender)
            current = next_extender
        # The hybrid baseline requires separate Controller-connected star Extenders.
        star_extenders = [e for e in all_extenders if extender_parents.get(e) == "controller" and e not in daisy_chain_extenders]
        non_chain_extenders = [e for e in all_extenders if e not in daisy_chain_extenders]
        if not star_extenders or len(star_extenders) != len(non_chain_extenders):
            report_logger.print_error(f"FAIL: Hybrid topology must include a daisy chain and Controller-connected star Extenders; found {star_extenders}")
            return
        report_logger.print_success(f"PASS: Identified daisy chain: {daisy_chain_extenders}")
        report_logger.print_info(f"INFO: Star Extenders to monitor: {star_extenders}")

        # Poll star Extenders while rebooting and recovering the chain.
        report_logger.print_step("STEP 3: Monitor star Extenders during chain recovery")
        for extender in star_extenders:
            poll_failures[extender] = threading.Event()
            monitor_thread = threading.Thread(
                target=recovery_utils.monitor_device_reachability,
                kwargs={
                    "initialize": initialize,
                    "device": extender,
                    "stop_event": stop_monitoring,
                    "status_context": "during daisy-chain reboot and recovery",
                    "poll_failure_event": poll_failures[extender],
                },
                name=f"monitor-{extender}",
            )
            monitor_threads.append(monitor_thread)
            monitor_thread.start()
            report_logger.print_info(f"INFO: Started reachability monitoring for star Extender {extender}")

        # Reboot daisy-chain Extenders concurrently.
        report_logger.print_step("STEP 4: Reboot daisy-chain Extenders concurrently")
        # Record each Extender's boot ID to verify it changes after reboot.
        pre_reboot_boot_ids = {
            extender: initialize.get_device_boot_id(extender, method="cli")
            for extender in daisy_chain_extenders
        }
        cycle_start = time.monotonic()
        reboot_errors = {}
        with ThreadPoolExecutor(max_workers=len(daisy_chain_extenders)) as executor:
            reboot_futures = {
                executor.submit(initialize.reboot_device, extender, method="cli"): extender
                for extender in daisy_chain_extenders
            }
            for future in as_completed(reboot_futures):
                extender = reboot_futures[future]
                try:
                    future.result()
                except Exception as error:
                    reboot_errors[extender] = error

        for extender in daisy_chain_extenders:
            if extender in reboot_errors:
                report_logger.print_error(f"FAIL: {extender}: reboot command failed: {reboot_errors[extender]}")
            else:
                report_logger.print_info(f"INFO: Reboot command executed for {extender}")

        # Recover every Extender whose reboot command succeeded.
        report_logger.print_step("STEP 5: Recover daisy-chain Extenders concurrently")
        recovery_results = {}
        rebooted_extenders = [
            extender for extender in daisy_chain_extenders
            if extender not in reboot_errors
        ]
        if rebooted_extenders:
            with ThreadPoolExecutor(max_workers=len(rebooted_extenders)) as executor:
                recovery_futures = {
                    executor.submit(
                        recovery_utils.recover_device,
                        initialize=initialize,
                        device=extender,
                        started_at=cycle_start,
                        results=recovery_results,
                        recovery_type="agent",
                        pre_reboot_boot_id=pre_reboot_boot_ids[extender]
                    ): extender
                    for extender in rebooted_extenders
                }
                for future in as_completed(recovery_futures):
                    extender = recovery_futures[future]
                    try:
                        future.result()
                    except Exception as error:
                        recovery_results[extender] = error
                        report_logger.print_error(f"FAIL: {extender}: recovery worker failed: {error}")

        report_logger.print_info("INFO: Recovery checks completed for rebooted daisy-chain Extenders")
        # Stop polling after chain recovery has completed.
        stop_monitoring.set()
        for monitor_thread in monitor_threads:
            monitor_thread.join()

        # Validate recovery results and final reachability.
        report_logger.print_step("STEP 6: Validate recovery and reachability of rebooted Extenders")
        for extender in rebooted_extenders:
            result = recovery_results.get(extender)
            if isinstance(result, BaseException):
                report_logger.print_error(f"FAIL: {extender}: recovery failed: {result}")
                continue
            if result is False:
                report_logger.print_error(f"FAIL: {extender}: recovery did not complete within the KPI")
                continue
            if result is None:
                report_logger.print_error(f"FAIL: {extender}: recovery result is unavailable")
                continue
            try:
                is_reachable = initialize.is_device_alive(extender)
            except Exception as error:
                report_logger.print_error(f"FAIL: {extender}: final reachability check failed: {error}")
                continue
            if not is_reachable:
                report_logger.print_error(f"FAIL: {extender}: not reachable after recovery")
                continue
            report_logger.print_success(f"PASS: {extender} recovered in {result:.1f}s and is reachable")

        # Check star Extender polling and final reachability.
        report_logger.print_step("STEP 7: Validate star Extender polling and reachability")
        for extender in star_extenders:
            if poll_failures[extender].is_set():
                report_logger.print_error(f"FAIL: {extender}: one or more reachability polls failed during chain recovery")
            try:
                if not initialize.is_device_alive(extender):
                    report_logger.print_error(f"FAIL: {extender}: is not reachable after chain recovery")
                elif not poll_failures[extender].is_set():
                    report_logger.print_success(f"PASS: {extender}: remained reachable during chain recovery")
            except Exception as error:
                report_logger.print_error(f"FAIL: {extender}: final reachability check failed: {error}")

    finally:
        stop_monitoring.set()
        for monitor_thread in monitor_threads:
            if monitor_thread.is_alive():
                monitor_thread.join()
        report_logger.print_test("Exiting test_agent_recovery_daisy_chain_reboot")
