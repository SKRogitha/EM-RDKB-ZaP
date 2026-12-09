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
from concurrent.futures import ThreadPoolExecutor
from rdkbmeshzap.common_utils import *
from rdkbmeshzap.common_utils import recovery_utils
from rdkbmeshzap.common_utils.topology_utils import *

def test_agent_recovery_daisy_chain_parent_reboot(initialize):
    """
    Reboot the parent in one linear daisy chain, validate its recovery, and
    check that its child is reachable afterward.
    """
    report_logger.print_test("Entering test_agent_recovery_daisy_chain_parent_reboot")

    all_extenders = []
    try:
        # Discover all enabled extenders
        report_logger.print_step("STEP 1: Discover all enabled Extenders")
        all_extenders = device_utils.get_enabled_extenders(initialize)
        if not all_extenders:
            report_logger.print_error("FAIL: No enabled Extenders found in infra.yaml")
            return
        report_logger.print_info(f"INFO: Total enabled extenders: {all_extenders}")

        # Determine the Mesh topology and identify a daisy chain.
        report_logger.print_step("STEP 2: Determine the Mesh Topology and Identify a Daisy Chain")

        # Identify and report each Extender's direct parent.
        report_logger.print_step("STEP 2.1: Identify Extender Parent Connections")
        extender_parents = {}
        devices = ["controller", *all_extenders]
        for extender in all_extenders:
            parent, bssid = device_utils.get_extender_parent_device(initialize, extender, devices)
            if not parent:
                report_logger.print_error(f"FAIL: {extender} is not connected to a testbed device (BSSID: {bssid or 'unknown'})")
                return
            extender_parents[extender] = parent
        for extender, parent in extender_parents.items():
            report_logger.print_info(f"INFO: {extender} parent is {parent}")
        topology_type = classify_topology(["controller"] + all_extenders, extender_parents)
        if topology_type is None:
            report_logger.print_error("FAIL: Could not classify topology")
            return
        if topology_type not in ["daisy", "hybrid"]:
            report_logger.print_error(f"FAIL: Topology is {topology_type}, not daisy chain or hybrid")
            return
        report_logger.print_success(f"PASS: Topology is {topology_type}")

        # Validate parent paths and build the graph used to identify a daisy chain.
        report_logger.print_step("STEP 2.2: Validate Parent Paths and Build the Graph to Identify a Daisy Chain")
        if not validate_parent_chains(extender_parents):
            return
        children_map = {extender: [] for extender in all_extenders}
        for extender, parent in extender_parents.items():
            if parent and parent in all_extenders:
                children_map[parent].append(extender)
        report_logger.print_info(f"INFO: Parent-child relationships established")

        # Select the first valid linear daisy-chain path for this test.
        report_logger.print_step("STEP 2.3: Find a daisy-chain path to test")
        daisy_chains = []
        chain_roots = [
            extender for extender in all_extenders
            if extender_parents.get(extender) == "controller" and children_map[extender]
        ]
        for chain_root in chain_roots:
            chain = [chain_root]
            current = chain_root
            while children_map[current]:
                if len(children_map[current]) != 1:
                    report_logger.print_info(f"INFO: Skipping branched path at {current}: {children_map[current]}")
                    chain = []
                    break
                current = children_map[current][0]
                chain.append(current)
            if len(chain) < 2:
                continue
            daisy_chains.append(chain)
            break
        if not daisy_chains:
            report_logger.print_error("FAIL: No linear daisy-chain path with a parent and child was found")
            return
        report_logger.print_success(f"PASS: Daisy chain selected for test: parent {daisy_chains[0][0]}, child {daisy_chains[0][1]} (path: {daisy_chains[0]})")
        if len(chain_roots) > 1:
            report_logger.print_info("INFO: Testing one discovered daisy chain; other chains will not be rebooted")

        # Reboot the selected chain root, wait for recovery, then check its child.
        parent_extender = daisy_chains[0][0]
        child_extender = daisy_chains[0][1]
        parent_recovered = False
        for chain in daisy_chains:
            parent_extender = chain[0]
            report_logger.print_step(f"STEP 3: Reboot parent {parent_extender}")
            # Record the parent's boot ID to verify it changes after reboot.
            pre_reboot_boot_id = initialize.get_device_boot_id(parent_extender, method="cli")
            parent_start = time.monotonic()
            reboot_errors = {}
            with ThreadPoolExecutor(max_workers=1) as executor:
                reboot_future = executor.submit(initialize.reboot_device, parent_extender, method="cli")
                try:
                    reboot_future.result()
                except Exception as error:
                    reboot_errors[parent_extender] = error
                    report_logger.print_error(f"FAIL: Reboot command failed for {parent_extender}: {error}")
            if parent_extender in reboot_errors:
                continue
            report_logger.print_info(f"INFO: Reboot command issued for {parent_extender}")

            report_logger.print_step("STEP 4: Wait 30 seconds after parent reboot")
            time.sleep(30)
            report_logger.print_info("INFO: 30-second wait after parent reboot completed")

            report_logger.print_step(f"STEP 5: Monitor parent {parent_extender} recovery")
            recovery_times = {}
            recovery_thread = threading.Thread(
                target=recovery_utils.recover_device,
                kwargs={
                    "initialize": initialize,
                    "device": parent_extender,
                    "started_at": parent_start,
                    "results": recovery_times,
                    "recovery_type": "agent",
                    "pre_reboot_boot_id": pre_reboot_boot_id
                },
                name=f"recover-{parent_extender}",
            )
            recovery_thread.start()
            recovery_thread.join()
            report_logger.print_info(f"INFO: Recovery check completed for parent Extender {parent_extender}")

            result = recovery_times.get(parent_extender)
            if isinstance(result, BaseException):
                report_logger.print_error(f"FAIL: {parent_extender}: recovery check failed: {result}")
                continue
            if result is False:
                continue
            if result is None:
                report_logger.print_error(f"FAIL: {parent_extender}: recovery result is unavailable")
                continue
            try:
                if not initialize.is_device_alive(parent_extender):
                    report_logger.print_error(f"FAIL: {parent_extender}: not reachable after recovery completed")
                    continue
            except Exception as error:
                report_logger.print_error(f"FAIL: {parent_extender}: reachability check failed: {error}")
                continue
            parent_recovered = True

        report_logger.print_step("STEP 6: Report parent Extender recovery result")
        if parent_recovered:
            report_logger.print_success(f"PASS: Parent Extender {parent_extender} recovered successfully")
        else:
            report_logger.print_error(f"FAIL: Parent Extender {parent_extender} did not recover successfully")

        report_logger.print_step(f"STEP 7: Check child {child_extender} reachability")
        try:
            if not initialize.is_device_alive(child_extender):
                report_logger.print_error(f"FAIL: Child {child_extender} is not reachable after {parent_extender} recovery")
            else:
                report_logger.print_success(f"PASS: Child {child_extender} is reachable after {parent_extender} recovery")
        except Exception as error:
            report_logger.print_error(f"FAIL: {child_extender}: reachability check failed: {error}")

    except Exception as error:
        report_logger.print_error(f"FAIL: Unexpected exception during test execution: {error}")
    finally:
        report_logger.print_test("Exiting test_agent_recovery_daisy_chain_parent_reboot")
