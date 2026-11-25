import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import backhaul_formation_utils
from packet_analyzer.ieee1905_utils import MSG_TYPE_TOPOLOGY_DISCOVERY, MSG_TYPE_AP_AUTOCONFIG_SEARCH, MSG_TYPE_AP_TOPOLOGY_QUERY, MSG_TYPE_AP_TOPOLOGY_RESPONSE
from packet_analyzer import packet_dissector
from rdkbmeshzap.common_utils import device_utils, report_logger, recovery_utils
 
def test_backhaul_wireless_formation_linktype(initialize):
    """
    Verify every enabled Agent forms a wireless backhaul to the Controller after reboot.
    """
    report_logger.print_test("Entering test_backhaul_wireless_formation_linktype")
    capture_name = None
    try:
        # Pick the Agents under test.
        report_logger.print_step("STEP 1: Get the enabled Agents")
        agents = device_utils.get_enabled_extenders(initialize)
        if not agents:
            report_logger.print_error("FAIL: No enabled Extenders found in infra.yaml")
            return
        report_logger.print_success(f"PASS: Agents under test: {agents}")
        # Start the Controller capture first so nothing sent after the reboot is missed.
        capture_name = device_utils.start_capture(initialize, "controller", "test_backhaul_wireless_formation_linktype", step="2", include_device=True)
        # Reboot each Agent; the recovery timer starts here.
        report_logger.print_step("STEP 3: Reboot the Agents and wait 30 seconds")
        # Record the reboot time, then reboot all Agents at once.
        started_at = time.monotonic()
        # The capture is timestamped by the Controller, so take the boundary from the Controller clock.
        reboot_time = initialize.get_time_stamp("controller")
        reboot_errors = {}
        with ThreadPoolExecutor(max_workers=len(agents)) as executor:
            reboot_futures = {executor.submit(initialize.reboot_device, agent, method="cli"): agent for agent in agents}
            for future in as_completed(reboot_futures):
                try:
                    future.result()
                except Exception as error:
                    reboot_errors[reboot_futures[future]] = error
        for agent in agents:
            if agent in reboot_errors:
                report_logger.print_error(f"FAIL: {agent}: reboot command failed: {reboot_errors[agent]}")
            else:
                report_logger.print_success(f"PASS: Reboot command executed for {agent}")
        time.sleep(30)
        report_logger.print_info("INFO: 30-second wait after reboot completed")
        # Recover the rebooted Agents in parallel within the KPI.
        report_logger.print_step("STEP 4: Recover the rebooted Agents concurrently")
        results = {}
        threads = []
        for agent in agents:
            if agent in reboot_errors:
                report_logger.print_info(f"INFO: Skipping recovery for {agent} because its reboot command failed")
                continue
            thread = threading.Thread(target=recovery_utils.recover_device, kwargs={"initialize": initialize, "device": agent, "started_at": started_at, "results": results, "recovery_type": "agent"}, name=f"recover-{agent}")
            threads.append(thread)
            thread.start()
        for thread in threads:
            thread.join()
        # Keep the recovered Agents in a list and report the recovery status of each Agent.
        recovered = []
        for agent in agents:
            if agent in reboot_errors:
                continue
            result = results.get(agent)
            if isinstance(result, BaseException) or result is False or result is None:
                report_logger.print_error(f"FAIL: {agent} did not recover within the KPI")
                continue
            recovered.append(agent)
        # Poll each backhaul link until it is connected, then check BSSID and SSID.
        report_logger.print_step("STEP 5: Verify wireless backhaul association")
        expected_ssid = initialize.read_from_database("controller", "mesh_backhaul_ssid")
        connected_agents = []
        backhaul_ifaces = {}
        association_ok = True
        for agent in recovered:
            backhaul_iface = initialize.read_from_database(agent, "backhaul_interface")
            backhaul_ifaces[agent] = backhaul_iface
            report_logger.print_info(f"INFO: {agent} backhaul interface: {backhaul_iface}; expected SSID: {expected_ssid}")
        # Each Agent gets its own deadline for the link to come up, then its BSSID and SSID are checked.
        for agent in recovered:
            backhaul_iface = backhaul_ifaces[agent]
            deadline = time.monotonic() + backhaul_formation_utils.ONBOARDING_TIMEOUT_SECONDS
            connected = False
            while time.monotonic() < deadline:
                if initialize.get_wireless_backhaul_connection_status(agent, interface=backhaul_iface):
                    connected = True
                    break
                report_logger.print_info(f"INFO: {agent} {backhaul_iface} is not connected yet")
                time.sleep(backhaul_formation_utils.POLL_INTERVAL_SECONDS)
            if not connected:
                association_ok = False
                report_logger.print_error(f"FAIL: {agent} {backhaul_iface} did not connect within {backhaul_formation_utils.ONBOARDING_TIMEOUT_SECONDS}s")
                continue
            connected_agents.append(agent)
            bssids = [bssid for bssid in initialize.get_iw_link_details(agent, backhaul_iface, "bssid") if backhaul_formation_utils.MAC_PATTERN.match(bssid)]
            if not bssids:
                association_ok = False
                report_logger.print_error(f"FAIL: {agent} reported no valid BSSID on {backhaul_iface}")
            ssids = initialize.get_iw_link_details(agent, backhaul_iface, "ssid")
            if expected_ssid not in ssids:
                association_ok = False
                report_logger.print_error(f"FAIL: {agent} backhaul SSID is {ssids}, expected {expected_ssid}")
            if bssids and expected_ssid in ssids:
                report_logger.print_success(f"PASS: {agent} is connected on {backhaul_iface} to BSSID {bssids[0]} with SSID {expected_ssid}")
        # The Controller AL MAC must be learned on the wireless backhaul port, not a wired one.
        report_logger.print_step("STEP 6: Verify the backhaul link type is wireless")
        controller_al_mac = initialize.get_al_mac_address("controller", "cli")
        report_logger.print_info(f"INFO: Controller AL MAC: {controller_al_mac}")
        for agent in connected_agents:
            try:
                port = initialize.get_bridge_fdb_port(agent, controller_al_mac)
            except Exception as error:
                port = None
                report_logger.print_error(f"FAIL: {agent}: Controller AL MAC is not learned on any port: {error}")
            if port == backhaul_ifaces[agent]:
                report_logger.print_success(f"PASS: {agent}: Controller AL MAC is learned on wireless backhaul {port}")
            elif port:
                report_logger.print_error(f"FAIL: {agent}: Controller AL MAC is learned on {port}, expected {backhaul_ifaces[agent]}")
        # Let topology messages settle, then collect the capture taken since the reboot.
        report_logger.print_step("STEP 7: Stop the Controller packet capture")
        report_logger.print_info(f"INFO: Waiting {backhaul_formation_utils.ONBOARDING_SETTLE_SECONDS}s for topology messages")
        time.sleep(backhaul_formation_utils.ONBOARDING_SETTLE_SECONDS)
        capture_path = device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
        capture_name = None
        report_logger.print_step("STEP 8: Validate IEEE 1905 messages in the Controller capture")
        # Reassemble the capture and keep only packets seen at or after the recorded reboot time.
        all_packets = packet_dissector.reassemble_packets(capture_path)
        packets = [packet for packet in all_packets if float(packet.time) >= reboot_time]
        report_logger.print_info(f"INFO: IEEE 1905 packets in capture: {len(all_packets)}; at or after the reboot: {len(packets)}")
        if all_packets and not packets:
            report_logger.print_error("FAIL: No packets are timestamped after the reboot time; check that the Controller and test host clocks match")
        capture_ok = True
        for agent in recovered:
            agent_al_mac = initialize.get_al_mac_address(agent, "cli")
            report_logger.print_info(f"INFO: {agent} AL MAC: {agent_al_mac}")
            # Each Agent's topology and autoconfiguration messages must be seen to or from the Agent in the Controller capture.
            # Topology Discovery is link-local, so the Controller only sees it from its direct children.
            parent, _ = device_utils.get_extender_parent_device(initialize, agent, ["controller", *agents])
            if parent is None:
                capture_ok = False
                report_logger.print_error(f"FAIL: Cannot determine the parent of {agent}")
                continue
            expected_messages = [(MSG_TYPE_AP_AUTOCONFIG_SEARCH, "AP Autoconfig Search")]
            if parent == "controller":
                expected_messages.insert(0, (MSG_TYPE_TOPOLOGY_DISCOVERY, "Topology Discovery"))
            for message_type, message_name in expected_messages:
                if packet_dissector.check_message_presence(packets, message_type, src_mac=agent_al_mac) or packet_dissector.check_message_presence(packets, message_type, dst_mac=agent_al_mac):
                    report_logger.print_info(f"INFO: {message_name} for {agent} ({agent_al_mac}) was found in the capture")
                else:
                    capture_ok = False
                    report_logger.print_error(f"FAIL: {message_name} for {agent} ({agent_al_mac}) was not found in the capture")
            # A topology exchange is a Controller to Agent Query and an Agent to Controller Response with the same CMDU message ID (payload bytes 4 and 5).
            queries = packet_dissector.check_message_presence(packets, MSG_TYPE_AP_TOPOLOGY_QUERY, src_mac=controller_al_mac, dst_mac=agent_al_mac) or []
            responses = packet_dissector.check_message_presence(packets, MSG_TYPE_AP_TOPOLOGY_RESPONSE, src_mac=agent_al_mac, dst_mac=controller_al_mac) or []
            query_ids = {bytes(payload[4:6]) for payload in queries}
            if any(bytes(payload[4:6]) in query_ids for payload in responses):
                report_logger.print_info(f"INFO: Topology Query from the Controller and the matching Topology Response from {agent} were found in the capture")
            else:
                capture_ok = False
                report_logger.print_error(f"FAIL: No Topology Query from the Controller with a matching Topology Response from {agent} ({agent_al_mac}) was found in the capture")
        if recovered and capture_ok:
            report_logger.print_success("PASS: The expected IEEE1905 messages were found in the Controller capture for all Agents")
    finally:
        # Stop the capture if the test ended before STEP 7 collected it.
        if capture_name:
            try:
                device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not stop Controller capture during cleanup: {error}")
        report_logger.print_test("Exiting test_backhaul_wireless_formation_linktype")