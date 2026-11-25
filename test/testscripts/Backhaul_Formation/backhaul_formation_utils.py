import re
import time
from concurrent.futures import ThreadPoolExecutor
from rdkbmeshzap.common_utils import report_logger
# Seconds to wait for the Agents to settle after onboarding.
ONBOARDING_SETTLE_SECONDS = 60
# Seconds to wait for an Agent to come up or go down.
ONBOARDING_TIMEOUT_SECONDS = 300
# Seconds between two checks while waiting.
POLL_INTERVAL_SECONDS = 10
# Valid MAC address format.
MAC_PATTERN = re.compile(r"^[0-9a-f]{2}(:[0-9a-f]{2}){5}$", re.I)
# File on the Agent that holds the provisioned backhaul credentials.
AGENT_BACKHAUL_CONFIG = "/nvram/EasymeshCfg.json"
# Deliberately wrong backhaul passphrase (must not contain / & or backslash, it is used in a sed expression).
INVALID_PASSPHRASE = "InvalidBackhaulPassphrase_TC10"
# Echo requests sent per ping from the Controller.
PING_COUNT = 2
# EasyMesh service restarted on the Agents so it re-reads the bind-mounted backhaul config.
# The code does not verify the re-read itself: this was validated experimentally on the platform (invalid passphrase + onewifi restart causes loss of connectivity), so it is platform-specific.
AGENT_SERVICES = "onewifi.service"
# Temporary copy of the backhaul config that is bind-mounted over the real one.
TEMP_CONFIG = "/tmp/EasymeshCfg.json.tc10"
# File that holds the PID of the self-reboot timer on the Agent.
TIMER_PID_FILE = "/tmp/tc10_timer.pid"
# Timing: the self-reboot must land strictly AFTER the observation window ends, otherwise the Agent would recover during the check.
# SELF_REBOOT_DELAY = expected link-down + settle + observation + safety margin; tune these values from platform measurements if the platform timing changes.
# Seconds to observe that the Agents stay disconnected.
OBSERVATION_SECONDS = 180
# Extra seconds for the capture collection, the analysis and the slower polls, so the reboot never lands inside the observation.
REBOOT_SAFETY_MARGIN_SECONDS = 60
# Seconds the Agent normally needs to go down after the service restart; the failure timeout stays ONBOARDING_TIMEOUT_SECONDS.
EXPECTED_LINK_DOWN_SECONDS = 30
# Seconds after which the Agent reboots itself to drop the temporary config: the expected link-down, the settle time, the observation and a safety margin.
SELF_REBOOT_DELAY_SECONDS = EXPECTED_LINK_DOWN_SECONDS + ONBOARDING_SETTLE_SECONDS + OBSERVATION_SECONDS + REBOOT_SAFETY_MARGIN_SECONDS
# Seconds to keep verifying the temporary mount and timer are gone after the Agent answers pings; SSH is usually ready later than ping after a reboot.
CLEANUP_VERIFY_SECONDS = 120
def get_packet_loss(initialize, device, ip):
    """
    Syntax : get_packet_loss(initialize, device, ip)
    Description : Pings the IP from the device and returns the packet loss percentage.
    Parameters :
        initialize - Testbed initialization object used to run the ping.
        device - Name of the device that sends the ping, such as 'controller'.
        ip - IPv4 address to ping.
    Return Value: Packet loss percentage as a float, or None if it is not found in the ping output.
    """
    connection = initialize.read_from_database(device, "connection")
    connection_obj = initialize.get_connection_module_object(connection)
    output = connection_obj.execute_command(device, f"ping -4 -c {PING_COUNT} -W 2 {ip}")
    match = re.search(r"(\d+(?:\.\d+)?)% packet loss", str(output))
    if not match:
        report_logger.print_error(f"FAIL: Packet loss not found in the ping output: {str(output).strip()!r}")
        return None
    return float(match.group(1))
def apply_invalid_passphrase_temporarily(initialize, agent):
    """
    Syntax : apply_invalid_passphrase_temporarily(initialize, agent)
    Description : Applies the invalid passphrase temporarily. If any command raises after the mount may have been created, the mount, temp copy and self-reboot timer are rolled back before the error is propagated.
    Parameters :
        initialize - Testbed initialization object used to run commands on the Agent.
        agent - Name of the Agent whose backhaul config is changed, such as 'extender1'.
    Return Value: True if the invalid config is mounted and the self-reboot timer is armed, otherwise False.
    """
    try:
        return _apply_invalid_passphrase(initialize, agent)
    except Exception:
        try:
            connection = initialize.read_from_database(agent, "connection")
            connection_obj = initialize.get_connection_module_object(connection)
            connection_obj.execute_command(agent, f"kill $(cat {TIMER_PID_FILE}) 2>/dev/null; rm -f {TIMER_PID_FILE}; umount {AGENT_BACKHAUL_CONFIG}; rm -f {TEMP_CONFIG}")
        except Exception:
            pass
        raise
def _apply_invalid_passphrase(initialize, agent):
    """
    Syntax : apply_invalid_passphrase_temporarily(initialize, agent)
    Description : Bind-mounts a /tmp copy of the Agent backhaul config that holds the invalid passphrase over the real config and arms a self-reboot timer.
    Parameters :
        initialize - Testbed initialization object used to run commands on the Agent.
        agent - Name of the Agent whose backhaul config is changed, such as 'extender1'.
    Return Value: True if the invalid config is mounted and the self-reboot timer is armed, otherwise False.
    """
    connection = initialize.read_from_database(agent, "connection")
    connection_obj = initialize.get_connection_module_object(connection)
    config = AGENT_BACKHAUL_CONFIG
    passphrase = INVALID_PASSPHRASE
    cleanup = f"umount {config}; rm -f {TEMP_CONFIG}"
    existing = connection_obj.execute_command(agent, f"grep -c {passphrase} {config}")
    if str(existing).strip().splitlines()[-1:] != ["0"]:
        report_logger.print_error(f"FAIL: {agent} already has the invalid passphrase or the config could not be read")
        return False
    # Copy the config to /tmp, replace the passphrase there and bind-mount it over the real config.
    pattern = r'\("Backhaul_KeyPassphrase"[[:space:]]*:[[:space:]]*"\)\([^"\\]\|\\.\)*"'
    replacement = r"\1" + passphrase + '"'
    mount_output = connection_obj.execute_command(agent, f"cp -f {config} {TEMP_CONFIG} && sed -i 's/" + pattern + "/" + replacement + f"/' {TEMP_CONFIG} && mount --bind {TEMP_CONFIG} {config} && echo MOUNT_OK")
    if "MOUNT_OK" not in str(mount_output):
        report_logger.print_error(f"FAIL: Could not mount the invalid config on {agent}: {str(mount_output).strip()!r}")
        connection_obj.execute_command(agent, cleanup)
        return False
    applied = connection_obj.execute_command(agent, "grep -c '\"Backhaul_KeyPassphrase\"[[:space:]]*:[[:space:]]*\"" + passphrase + "\"' " + config)
    if str(applied).strip().splitlines()[-1:] != ["1"]:
        report_logger.print_error(f"FAIL: The invalid passphrase is not visible in {config} on {agent}")
        connection_obj.execute_command(agent, cleanup)
        return False
    # BusyBox 'mount' output does not reliably list file bind mounts, so /proc/mounts is used.
    # The exact ' <config> ' entry is matched; confirm on the target platform (Filogic/OpenWrt) that /proc/mounts lists file bind mounts this way.
    mounted = connection_obj.execute_command(agent, f"grep -c ' {config} ' /proc/mounts")
    if str(mounted).strip().splitlines()[-1:] != ["1"]:
        report_logger.print_error(f"FAIL: {config} is not a bind mount on {agent}")
        connection_obj.execute_command(agent, cleanup)
        return False
    # Arm the self-reboot timer so the Agent drops the bind mount and recovers on its own.
    connection_obj.execute_command(agent, f"nohup sh -c 'echo $$ > {TIMER_PID_FILE}; sleep {SELF_REBOOT_DELAY_SECONDS}; reboot' >/dev/null 2>&1 &")
    time.sleep(2)
    armed = connection_obj.execute_command(agent, f"kill -0 $(cat {TIMER_PID_FILE}) && echo TIMER_OK")
    if "TIMER_OK" not in str(armed):
        report_logger.print_error(f"FAIL: The self-reboot timer is not running on {agent}")
        connection_obj.execute_command(agent, cleanup)
        return False
    report_logger.print_success(f"PASS: {agent}: invalid passphrase is mounted over {config} and the Agent reboots itself in {SELF_REBOOT_DELAY_SECONDS}s")
    return True
def get_em_ctrl_pid(initialize):
    """
    Syntax : get_em_ctrl_pid(initialize)
    Description : Reads the main PID of the em_ctrl service on the Controller. A different PID before and after a step means em_ctrl restarted, even if it is active again.
    Parameters :
        initialize - Testbed initialization object used to run the command on the Controller.
    Return Value: The PID as an int, or None if it cannot be read or the service is not running (PID 0).
    """
    connection = initialize.read_from_database("controller", "connection")
    connection_obj = initialize.get_connection_module_object(connection)
    output = connection_obj.execute_command("controller", "systemctl show -p MainPID --value em_ctrl")
    matches = re.findall(r"\d+", str(output))
    pid = int(matches[-1]) if matches else 0
    return pid or None
def collect_em_ctrl_diagnostics(initialize):
    """
    Syntax : collect_em_ctrl_diagnostics(initialize)
    Description : Logs the em_ctrl service status and its recent journal from the Controller, so a crash (for example a SEGV) is visible in the report.
    Parameters :
        initialize - Testbed initialization object used to run the commands on the Controller.
    Return Value: None.
    """
    connection = initialize.read_from_database("controller", "connection")
    connection_obj = initialize.get_connection_module_object(connection)
    for command in ("systemctl status em_ctrl --no-pager -l", "journalctl -u em_ctrl --no-pager -n 40"):
        try:
            report_logger.print_info(f"INFO: controller: {command}:\n{connection_obj.execute_command('controller', command)}")
        except Exception as error:
            report_logger.print_info(f"INFO: controller: {command} failed: {error}")
def verify_controller_after_agent_reboot(initialize, pid_before, services_ok):
    """
    Syntax : verify_controller_after_agent_reboot(initialize, pid_before, services_ok)
    Description : Checks the Controller stayed healthy while the Agents rebooted and rejoined: the em_ctrl PID is the one read before the Agents were restarted, so a crash and an automatic restart are also detected. On any failure the em_ctrl status and journal are logged.
    Parameters :
        initialize - Testbed initialization object used to run the commands on the Controller.
        pid_before - em_ctrl PID read before the Agents were restarted, or None if it could not be read.
        services_ok - Result of the Controller services check (all Controller services active).
    Return Value: True if the services are active and em_ctrl was not restarted, otherwise False.
    """
    ok = bool(services_ok)
    pid_after = get_em_ctrl_pid(initialize)
    if pid_before is None or pid_after is None:
        report_logger.print_info(f"INFO: em_ctrl PID comparison skipped (before: {pid_before}, after: {pid_after})")
    elif pid_after != pid_before:
        report_logger.print_error(f"FAIL: em_ctrl restarted during the test, PID changed from {pid_before} to {pid_after}")
        ok = False
    else:
        report_logger.print_success(f"PASS: em_ctrl kept running with the same PID {pid_after}")
    if not ok:
        collect_em_ctrl_diagnostics(initialize)
    return ok
def restart_and_verify_down(initialize, agents, agent_ips, down_times=None):
    """
    Syntax : restart_and_verify_down(initialize, agents, agent_ips, down_times=None)
    Description : Restarts the EasyMesh services on the Agents and verifies each one stops answering pings from the Controller.
    The restarted service is AGENT_SERVICES, it must re-read the bind-mounted backhaul config for the invalid passphrase to take effect.
    When down_times is given, the Controller clock time at which each Agent was first confirmed down is stored in it, so the caller can ignore the old session's traffic before that time without losing a later rejoin.
    Parameters :
        initialize - Testbed initialization object used to restart services and ping the devices.
        agents - List of Agent names.
        agent_ips - Dictionary mapping each Agent name to its IP address.
        down_times - Optional dictionary filled with the Controller timestamp of each Agent's confirmed link-down.
    Return Value: True if every Agent is unreachable after the restart, otherwise False.
    """
    if not agents:
        report_logger.print_error("FAIL: No Agents were given to restart")
        return False
    # The restart is sent to all Agents in parallel, like the self-reboot recovery, so no Agent restarts later than another.
    # The restart drops the SSH session, so do not wait for its output or exit code, that wait is what raised the error.
    with ThreadPoolExecutor(max_workers=len(agents)) as executor:
        futures = {agent: executor.submit(lambda agent: initialize.get_connection_module_object(initialize.read_from_database(agent, "connection")).execute_command(agent, f"systemctl restart {AGENT_SERVICES}", blocking_call=False), agent) for agent in agents}
    for agent, future in futures.items():
        # The restart drops the SSH session, so the command may end with a connection error.
        if future.exception() is not None:
            report_logger.print_info(f"INFO: {agent}: the restart command ended with: {future.exception()}")
    # All Agents are polled in one shared loop, so no Agent waits for another to finish; each Agent has the same deadline measured from the restart.
    pending = list(agents)
    failed = False
    deadline = time.monotonic() + ONBOARDING_TIMEOUT_SECONDS
    while pending and time.monotonic() < deadline:
        for agent in list(pending):
            loss = get_packet_loss(initialize, "controller", agent_ips[agent])
            if loss is None:
                failed = True
                pending.remove(agent)
            elif loss >= 100:
                report_logger.print_success(f"PASS: {agent} is down after the service restart")
                if down_times is not None:
                    down_times[agent] = initialize.get_time_stamp("controller")
                pending.remove(agent)
        if pending:
            time.sleep(POLL_INTERVAL_SECONDS)
    for agent in pending:
        report_logger.print_error(f"FAIL: {agent} did not go down within {ONBOARDING_TIMEOUT_SECONDS}s of the service restart")
    return not failed and not pending
def restore_agent(initialize, agent, agent_ip):
    """
    Syntax : restore_agent(initialize, agent, agent_ip)
    Description : Waits until the Agent is reachable and its temporary mount and self-reboot timer are verified gone. It is called for all Agents in parallel, matching the self-reboot timers that were armed together, so no Agent gets extra time from sequential processing. If the Agent answers while the timer is still pending, it did not self-reboot: the temporary config is removed over SSH, but the Agent is reported as failed because the recovery was not a self-reboot recovery.
    Parameters :
        initialize - Testbed initialization object used to run commands and ping.
        agent - Name of the Agent to restore, such as 'extender1'.
        agent_ip - IP address of the Agent.
    Return Value: True if the Agent rebooted itself and is reachable again with the original config, otherwise False.
    """
    deadline = time.monotonic() + SELF_REBOOT_DELAY_SECONDS + ONBOARDING_TIMEOUT_SECONDS
    timer_was_pending = False
    while time.monotonic() < deadline:
        loss = get_packet_loss(initialize, "controller", agent_ip)
        if loss is not None and loss < 100:
            # Reachable: cancel the timer and drop the mount over SSH and verify both are gone; after a self-reboot they already are. The verification is bounded, so it cannot hang until the deadline.
            last_result = None
            cleanup_deadline = time.monotonic() + CLEANUP_VERIFY_SECONDS
            while True:
                try:
                    connection = initialize.read_from_database(agent, "connection")
                    connection_obj = initialize.get_connection_module_object(connection)
                    # BusyBox 'mount' output does not reliably list file bind mounts, so the count is read from /proc/mounts.
                    # The cleanup below is intentionally idempotent and mixes recovery with verification: it succeeds both before a self-reboot (the timer and mount are still there and are removed) and after one (they are already gone, so every step is a no-op).
                    # TIMER_PENDING is read BEFORE the cleanup runs in the same command: the PID file lives in /tmp, which is cleared by a reboot, so the file can only exist if the Agent did not reboot, i.e. no self-reboot occurred.
                    cleaned = connection_obj.execute_command(agent, f"test -e {TIMER_PID_FILE} && echo TIMER_PENDING || echo TIMER_GONE; kill $(cat {TIMER_PID_FILE}) 2>/dev/null; rm -f {TIMER_PID_FILE}; umount {AGENT_BACKHAUL_CONFIG} 2>/dev/null; rm -f {TEMP_CONFIG}; grep -c ' {AGENT_BACKHAUL_CONFIG} ' /proc/mounts")
                    if "TIMER_PENDING" in str(cleaned):
                        timer_was_pending = True
                    if str(cleaned).strip().splitlines()[-1:] == ["0"]:
                        if timer_was_pending:
                            report_logger.print_error(f"FAIL: {agent} answered before its self-reboot, so the recovery was an SSH cleanup and not a self-reboot recovery; the temporary config and timer were removed")
                            return False
                        report_logger.print_success(f"PASS: {agent} rebooted itself and is reachable again with the valid config")
                        return True
                    last_result = f"cleanup output {str(cleaned).strip()!r}"
                except Exception as error:
                    # The SSH session opened before the reboot is dead and sshd may still be starting, so drop the session and reconnect before the next attempt.
                    last_result = f"SSH error: {error}"
                    try:
                        initialize.close_connection(agent)
                        if initialize.connect_with_device(agent) is False:
                            last_result = f"{last_result}; reconnect returned False"
                    except Exception as reconnect_error:
                        last_result = f"{last_result}; reconnect failed: {reconnect_error}"
                if time.monotonic() >= cleanup_deadline:
                    break
                time.sleep(POLL_INTERVAL_SECONDS)
            report_logger.print_error(f"FAIL: {agent} is reachable but the mount or timer could not be verified as removed within {CLEANUP_VERIFY_SECONDS}s ({last_result})")
            return False
        time.sleep(POLL_INTERVAL_SECONDS)
    report_logger.print_error(f"FAIL: {agent} did not come back within {SELF_REBOOT_DELAY_SECONDS + ONBOARDING_TIMEOUT_SECONDS}s, restore it manually")
    return False
def get_backhaul_passphrase(initialize, agent):
    """
    Syntax : get_backhaul_passphrase(initialize, agent)
    Description : Reads the Backhaul_KeyPassphrase value from the Agent backhaul config.
    Parameters :
        initialize - Testbed initialization object used to run commands on the Agent.
        agent - Name of the Agent, such as 'extender1'.
    Return Value: The passphrase string, or None if it cannot be read.
    """
    connection = initialize.read_from_database(agent, "connection")
    connection_obj = initialize.get_connection_module_object(connection)
    output = connection_obj.execute_command(agent, 'grep -o \'"Backhaul_KeyPassphrase"[[:space:]]*:[[:space:]]*"[^"]*"\' ' + AGENT_BACKHAUL_CONFIG)
    for line in str(output).splitlines():
        values = re.findall(r'"([^"]*)"', line)
        if "Backhaul_KeyPassphrase" in values and values.index("Backhaul_KeyPassphrase") + 1 < len(values):
            return values[values.index("Backhaul_KeyPassphrase") + 1]
    return None
def verify_original_config_restored(initialize, agent, original_passphrase):
    """
    Syntax : verify_original_config_restored(initialize, agent, original_passphrase)
    Description : Verifies the bind mount and the self-reboot timer are gone and the backhaul passphrase is the original one.
    Parameters :
        initialize - Testbed initialization object used to run commands on the Agent.
        agent - Name of the Agent, such as 'extender1'.
        original_passphrase - Passphrase read from the Agent before the invalid one was applied.
    Return Value: True if the original config is back in place, otherwise False.
    """
    connection = initialize.read_from_database(agent, "connection")
    connection_obj = initialize.get_connection_module_object(connection)
    ok = True
    mounted = connection_obj.execute_command(agent, f"grep -c ' {AGENT_BACKHAUL_CONFIG} ' /proc/mounts")
    if str(mounted).strip().splitlines()[-1:] != ["0"]:
        report_logger.print_error(f"FAIL: {agent}: the bind mount over {AGENT_BACKHAUL_CONFIG} is still present")
        ok = False
    timer = connection_obj.execute_command(agent, f"test -e {TIMER_PID_FILE} && echo STILL_THERE || echo GONE")
    if "GONE" not in str(timer):
        report_logger.print_error(f"FAIL: {agent}: the self-reboot timer file {TIMER_PID_FILE} still exists, the Agent did not reboot")
        ok = False
    current = get_backhaul_passphrase(initialize, agent)
    if current == INVALID_PASSPHRASE or current != original_passphrase:
        report_logger.print_error(f"FAIL: {agent}: Backhaul_KeyPassphrase is not the original one after the reboot")
        ok = False
    if ok:
        report_logger.print_success(f"PASS: {agent}: the bind mount is gone and the original Backhaul_KeyPassphrase is restored")
    return ok
