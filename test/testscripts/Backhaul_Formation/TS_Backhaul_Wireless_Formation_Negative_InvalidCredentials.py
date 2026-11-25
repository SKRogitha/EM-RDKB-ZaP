import threading
from concurrent.futures import ThreadPoolExecutor
import time
import backhaul_formation_utils
from packet_analyzer.ieee1905_utils import MSG_TYPE_TOPOLOGY_DISCOVERY, MSG_TYPE_TOPOLOGY_NOTIFICATION, MSG_TYPE_AP_TOPOLOGY_RESPONSE, MSG_TYPE_AP_AUTOCONFIGURATION_WSC
from packet_analyzer import packet_dissector
from rdkbmeshzap.common_utils import device_utils, report_logger, recovery_utils

def test_backhaul_wireless_formation_negative_invalidcredentials(initialize):
    """
    Verify no Agent forms the wireless backhaul when its backhaul passphrase is invalid, then let the Agent restore itself.
    """
    report_logger.print_test("Entering test_backhaul_wireless_formation_negative_invalidcredentials_noserial")
    capture_name = None
    changed_agents = []
    agent_ips = {}
    try:
        # Pick the Agents under test.
        report_logger.print_step("STEP 1: Get the enabled Agents")
        enabled_agents = device_utils.get_enabled_extenders(initialize)
        agents = []
        for agent in enabled_agents:
            parent, _ = device_utils.get_extender_parent_device(initialize, agent, ["controller", *enabled_agents])
            if parent is None:
                report_logger.print_error(f"FAIL: Cannot determine the parent of {agent}")
                return
            if parent == "controller":
                agents.append(agent)
            else:
                report_logger.print_info(f"INFO: Skipping {agent}: upstream device is {parent}")
        if not agents:
            report_logger.print_error("FAIL: No enabled Extenders are directly connected to the Controller")
            return
        report_logger.print_success(f"PASS: Agents under test: {agents}")

        # Confirm each Agent is connected and reachable from the Controller.
        report_logger.print_step("STEP 2: Verify the Agents are connected and reachable from the Controller")
        ready_agents = []
        for agent in agents:
            backhaul_iface = initialize.read_from_database(agent, "backhaul_interface")
            agent_ips[agent] = initialize.read_from_database(agent, "bridge_ip")
            if not initialize.get_wireless_backhaul_connection_status(agent, interface=backhaul_iface):
                report_logger.print_info(f"INFO: Skipping {agent}: {backhaul_iface} is not connected before the test")
                continue
            loss = backhaul_formation_utils.get_packet_loss(initialize, "controller", agent_ips[agent])
            if loss is None or loss >= 100:
                report_logger.print_info(f"INFO: Skipping {agent}: {agent} ({agent_ips[agent]}) is not reachable from the Controller before the test")
                continue
            report_logger.print_success(f"PASS: {agent} is connected on {backhaul_iface} and reachable from the Controller at {agent_ips[agent]}")
            ready_agents.append(agent)
        # The Agents that are not ready are skipped and the others are tested.
        agents = ready_agents
        if not agents:
            report_logger.print_error("FAIL: No Agent is connected and reachable from the Controller before the test")
            return

        # Apply the invalid passphrase in /tmp and arm the self-reboot timer.
        report_logger.print_step("STEP 3: Apply an invalid backhaul passphrase on the Agents without changing the saved config")
        agent_al_macs = {agent: initialize.get_al_mac_address(agent, "cli") for agent in agents}
        controller_al_mac = initialize.get_al_mac_address("controller", "cli")
        # Read the original passphrase of each Agent, it is compared after the self-reboot.
        original_passphrases = {}
        skipped_agents = []
        for agent in agents:
            passphrase = backhaul_formation_utils.get_backhaul_passphrase(initialize, agent)
            if not passphrase or passphrase == backhaul_formation_utils.INVALID_PASSPHRASE:
                # Nothing was changed on this Agent yet, so skip it and test the others.
                report_logger.print_info(f"INFO: Skipping {agent}: the original Backhaul_KeyPassphrase could not be read or is already the invalid one")
                skipped_agents.append(agent)
                continue
            original_passphrases[agent] = passphrase
        agents = [agent for agent in agents if agent not in skipped_agents]
        if not agents:
            report_logger.print_error("FAIL: No Agent has a usable original Backhaul_KeyPassphrase")
            return
        reboot_due = {}
        for agent in agents:
            try:
                applied = backhaul_formation_utils.apply_invalid_passphrase_temporarily(initialize, agent)
            except Exception as error:
                report_logger.print_error(f"FAIL: {agent}: could not apply the invalid passphrase: {error}")
                return
            if not applied:
                return
            # Record the Agent only after the change is applied, so only it is restored.
            changed_agents.append(agent)
            # The self-reboot timer was just armed. The recovery KPI is measured from the expected reboot time. recover_device accepts it as started_at because an Agent can only answer after the reboot, so the elapsed time is never negative. It uses started_at only as deadline = started_at + KPI and recovery_time = now - started_at, so a future value just starts the KPI window at the expected reboot.
            reboot_due[agent] = time.monotonic() + backhaul_formation_utils.SELF_REBOOT_DELAY_SECONDS

        # Start the Controller capture BEFORE the restart, so a brief Agent rejoin right after the restart is not missed. The old session is excluded later with each Agent's confirmed link-down time.
        capture_name = device_utils.start_capture(initialize, "controller", "test_backhaul_wireless_formation_negative_invalidcredentials_noserial", step="4", include_device=True)

        # Restart the EasyMesh services so the Agents read the invalid config and verify none of them stays connected.
        report_logger.print_step("STEP 5: Restart the Agent services and verify they go down")
        down_times = {}
        down_agents = backhaul_formation_utils.restart_and_verify_down(initialize, agents, agent_ips, down_times)
        not_down_agents = [agent for agent in agents if agent not in down_agents]
        if not_down_agents:
            # They keep the invalid config, so they stay in changed_agents and are recovered with the others, but they are left out of the observation.
            report_logger.print_error(f"FAIL: {not_down_agents} did not go down after the restart, they are left out of the observation")
        if not down_agents:
            return
        agents = down_agents

        # Give the Agents time to try the invalid credentials, then start the observation window.
        report_logger.print_info(f"INFO: Waiting {backhaul_formation_utils.ONBOARDING_SETTLE_SECONDS}s for the Agents to attempt the invalid credentials before the observation window")
        time.sleep(backhaul_formation_utils.ONBOARDING_SETTLE_SECONDS)
        observation_start = initialize.get_time_stamp("controller")

        # Ping every Agent for the whole window, every ping must be lost.
        report_logger.print_step(f"STEP 6: Verify the Agents stay unreachable for {backhaul_formation_utils.OBSERVATION_SECONDS}s")
        report_logger.print_info(f"INFO: Observing for {backhaul_formation_utils.OBSERVATION_SECONDS}s: pinging every {backhaul_formation_utils.POLL_INTERVAL_SECONDS}s, every ping must be lost")
        losses = {agent: [] for agent in agents}
        unevaluable = set()
        started = time.monotonic()
        while time.monotonic() - started < backhaul_formation_utils.OBSERVATION_SECONDS:
            for agent in agents:
                if agent in unevaluable:
                    continue
                loss = backhaul_formation_utils.get_packet_loss(initialize, "controller", agent_ips[agent])
                if loss is None:
                    report_logger.print_error(f"FAIL: The ping result for {agent} ({agent_ips[agent]}) could not be evaluated")
                    unevaluable.add(agent)
                    continue
                losses[agent].append(loss)
            time.sleep(backhaul_formation_utils.POLL_INTERVAL_SECONDS)
        for agent in agents:
            if agent in unevaluable:
                continue
            replied = [loss for loss in losses[agent] if loss < 100]
            if replied:
                report_logger.print_error(f"FAIL: {agent} answered {len(replied)} of {len(losses[agent])} pings during the observation")
            else:
                report_logger.print_success(f"PASS: {agent} did not answer any of the {len(losses[agent])} pings")
        # Stop the capture and collect it.
        report_logger.print_step("STEP 7: Stop the Controller capture")
        capture_path = device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
        capture_name = None
        # The Controller must still send Topology Discovery in the observation window, and no onboarding or topology exchange may involve any Agent after its confirmed link-down time.
        report_logger.print_step("STEP 8: Validate the IEEE 1905 messages in the Controller capture")
        all_packets = packet_dissector.reassemble_packets(capture_path)
        packets = [pkt for pkt in all_packets if pkt.time >= observation_start]
        report_logger.print_info(f"INFO: IEEE 1905 packets in capture: {len(all_packets)}; in the observation window: {len(packets)}")
        report_logger.print_info(f"INFO: Controller AL MAC: {controller_al_mac}")
        if packet_dissector.check_message_presence(packets, MSG_TYPE_TOPOLOGY_DISCOVERY, src_mac=controller_al_mac):
            controller_discovery_found = True
            report_logger.print_info(f"INFO: Topology Discovery from controller ({controller_al_mac}) was found in the capture")
        else:
            controller_discovery_found = False
            report_logger.print_info(f"INFO: Topology Discovery from controller ({controller_al_mac}) was NOT found in the capture")
        # The capture starts before the restart, so each Agent is searched from its own confirmed link-down time (Controller clock): the old session is excluded and a rejoin after the link went down is not missed, including during the settle time. Only the Controller Topology Discovery must be inside the observation window.
        unexpected_messages = {}
        for agent in agents:
            agent_al_mac = agent_al_macs[agent]
            agent_packets = [pkt for pkt in all_packets if float(pkt.time) >= down_times[agent]]
            for message_type, message_name, src_device, src_mac, dst_mac in (
                (MSG_TYPE_AP_AUTOCONFIGURATION_WSC, "AP Autoconfiguration WSC", "controller", controller_al_mac, agent_al_mac),
                (MSG_TYPE_AP_AUTOCONFIGURATION_WSC, "AP Autoconfiguration WSC", agent, agent_al_mac, controller_al_mac),
                (MSG_TYPE_AP_TOPOLOGY_RESPONSE, "Topology Response", agent, agent_al_mac, controller_al_mac),
                (MSG_TYPE_TOPOLOGY_DISCOVERY, "Topology Discovery", agent, agent_al_mac, None),
                (MSG_TYPE_TOPOLOGY_NOTIFICATION, "Topology Notification", agent, agent_al_mac, None),
            ):
                target_device, target_mac = (agent, agent_al_mac) if src_device == "controller" else ("controller", controller_al_mac)
                if packet_dissector.check_message_presence(agent_packets, message_type, src_mac=src_mac, dst_mac=dst_mac):
                    unexpected_messages.setdefault(agent, []).append(message_name)
                    report_logger.print_info(f"INFO: {message_name} from {src_device} ({src_mac}) for {target_device} ({target_mac}) was found in the capture after the link went down")
                else:
                    report_logger.print_info(f"INFO: {message_name} from {src_device} ({src_mac}) for {target_device} ({target_mac}) was not found in the capture after the link went down")
        if not controller_discovery_found:
            report_logger.print_error(f"FAIL: Topology Discovery from controller ({controller_al_mac}) was not found, the capture is not valid")
        if unexpected_messages:
            report_logger.print_error(f"FAIL: Unexpected messages found after the link went down: {unexpected_messages}")
        if controller_discovery_found and not unexpected_messages:
            report_logger.print_success(f"PASS: Controller Topology Discovery was found, and no onboarding or topology messages from any Agent were found after the link went down: {agents}")

        # The timer reboots each Agent, the reboot removes the bind mount, so the original config is back and the Agent must rejoin.
        report_logger.print_step("STEP 9: Recover the rebooted Agents concurrently")
        pending_agents = list(changed_agents)
        # The Agents are handled here, so the cleanup below must not wait for them again.
        changed_agents.clear()
        results = {}
        threads = []
        # Wait for the scheduled reboot first, so failed attempts before it do not use up the reconnect retry budget.
        time.sleep(max(0, max(reboot_due[agent] for agent in pending_agents) - time.monotonic()))
        for agent in pending_agents:
            thread = threading.Thread(target=recovery_utils.recover_device, kwargs={"initialize": initialize, "device": agent, "started_at": reboot_due[agent], "results": results, "recovery_type": "agent"}, name=f"recover-{agent}")
            threads.append(thread)
            thread.start()
        for thread in threads:
            thread.join()

        # Keep the recovered Agents in a list and report the recovery status of each Agent.
        recovered_agents = []
        for agent in pending_agents:
            result = results.get(agent)
            if isinstance(result, BaseException) or result is False or result is None:
                report_logger.print_error(f"FAIL: {agent} did not recover within the KPI")
                continue
            recovered_agents.append(agent)
        report_logger.print_step("STEP 10: Verify the Agents rejoin the mesh")
        rejoined_agents = []
        if recovered_agents:
            # All Agents are checked in parallel, so one slow Agent does not delay the others.
            with ThreadPoolExecutor(max_workers=len(recovered_agents)) as executor:
                rejoin_checks = list(executor.map(lambda agent: initialize.get_wireless_backhaul_connection_status(agent, interface=initialize.read_from_database(agent, "backhaul_interface")), recovered_agents))
            for agent, connected in zip(recovered_agents, rejoin_checks):
                backhaul_iface = initialize.read_from_database(agent, "backhaul_interface")
                if not connected:
                    report_logger.print_error(f"FAIL: {agent} {backhaul_iface} did not rejoin the mesh")
                    continue
                report_logger.print_success(f"PASS: {agent} rejoined the mesh on {backhaul_iface}")
                rejoined_agents.append(agent)
        # Agents that did not recover or rejoin already have a FAIL above, they are kept apart from the restore result.
        not_rejoined = [agent for agent in pending_agents if agent not in rejoined_agents]

        report_logger.print_step("STEP 11: Verify the original credentials are restored")
        # Only Agents that rejoined are checked, so this list holds only restore failures.
        not_restored = []
        for agent in rejoined_agents:
            try:
                if not backhaul_formation_utils.verify_original_config_restored(initialize, agent, original_passphrases[agent]):
                    not_restored.append(agent)
            except Exception as error:
                report_logger.print_error(f"FAIL: {agent}: could not verify the restored configuration: {error}")
                not_restored.append(agent)
        for agent in not_rejoined:
            report_logger.print_info(f"INFO: {agent}: restore not checked because it did not rejoin the mesh")
        if not_restored:
            report_logger.print_error(f"FAIL: The original configuration was not confirmed restored on: {not_restored}")

        # The Controller must have stayed healthy while the Agents rebooted and rejoined.
        report_logger.print_step("STEP 12: Verify the Controller stayed healthy")
        if device_utils.verify_controller_services(initialize, deadline=time.monotonic() + 30):
            report_logger.print_success("PASS: The Controller services are active")
    finally:
        # Stop the capture if the test ended before STEP 7 collected it.
        if capture_name:
            try:
                device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not stop Controller capture during cleanup: {error}")
        # Agents not handed to the recovery step: restore the config and cancel the timer only after the restore is verified, otherwise the self-reboot timer stays armed as the fallback.
        for agent in changed_agents:
            try:
                backhaul_formation_utils.restore_original_config(initialize, agent, original_passphrases.get(agent), restart_service=True)
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not restore the original config on {agent} during cleanup, the self-reboot timer is left armed: {error}")
        report_logger.print_test("Exiting test_backhaul_wireless_formation_negative_invalidcredentials_noserial")
