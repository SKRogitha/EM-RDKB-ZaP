import re
import time
from concurrent.futures import ThreadPoolExecutor
from rdkbmeshzap.common_utils import report_logger
import json
# Seconds to wait for the Agents to settle after onboarding.
ONBOARDING_SETTLE_SECONDS = 60
# Seconds to wait for an Agent to come up, and the failure timeout when waiting for it to go down.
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
# Seconds to wait for the EasyMesh service to be active again after the restore.
SERVICE_RESTORE_TIMEOUT_SECONDS = 120
# Timing: the self-reboot must land strictly AFTER the observation window ends, otherwise the Agent would recover during the check.
# Timing assumption: the Agent goes down within EXPECTED_LINK_DOWN_SECONDS of the service restart. SELF_REBOOT_DELAY = expected link-down + settle + observation + safety margin, so the reboot lands after the observation window. A slower link-down is not handled: the observation would then end after the reboot. Increase EXPECTED_LINK_DOWN_SECONDS if the platform needs longer, and tune these values from platform measurements if the platform timing changes.
# Seconds to observe that the Agents stay disconnected.
OBSERVATION_SECONDS = 180
# Extra seconds for the capture collection, the analysis and the slower polls, so the reboot never lands inside the observation.
REBOOT_SAFETY_MARGIN_SECONDS = 60
# Seconds the Agent normally needs to go down after the service restart (platform-measured); used only to compute SELF_REBOOT_DELAY_SECONDS.
EXPECTED_LINK_DOWN_SECONDS = 60
# Seconds after which the Agent reboots itself to drop the temporary config: the expected link-down, the settle time, the observation and a safety margin.
SELF_REBOOT_DELAY_SECONDS = EXPECTED_LINK_DOWN_SECONDS + ONBOARDING_SETTLE_SECONDS + OBSERVATION_SECONDS + REBOOT_SAFETY_MARGIN_SECONDS
def get_packet_loss(initialize, device, ip):
    """
    Syntax : get_packet_loss(initialize, device, ip)
    Description : Pings the IP from the device and returns the packet loss percentage.
    Parameters :
        initialize - Testbed initialization object used to run the ping.
        device - Name of the device that sends the ping, such as 'controller'.
        ip - IPv4 address to ping.
    Return Value: Packet loss percentage as a float, or None if it is not found in the ping output.

    Example:
        loss = get_packet_loss(initialize, "controller", "192.168.1.10")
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

    Example:
        applied = apply_invalid_passphrase_temporarily(initialize, "extender1")
    """
    try:
        return apply_invalid_passphrase(initialize, agent)
    except Exception:
        try:
            restore_original_config(initialize, agent)
        except Exception:
            pass
        raise
def apply_invalid_passphrase(initialize, agent):
    """
    Syntax : apply_invalid_passphrase(initialize, agent)
    Description : Bind-mounts a /tmp copy of the Agent backhaul config that holds the invalid passphrase over the real config and arms a self-reboot timer.
    Parameters :
        initialize - Testbed initialization object used to run commands on the Agent.
        agent - Name of the Agent whose backhaul config is changed, such as 'extender1'.
    Return Value: True if the invalid config is mounted and the self-reboot timer is armed, otherwise False.

    Example:
        applied = apply_invalid_passphrase(initialize, "extender1")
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
def restore_original_config(initialize, agent, original_passphrase=None, restart_service=False):
    """
    Syntax : restore_original_config(initialize, agent, original_passphrase=None, restart_service=False)
    Description : Removes the temporary bind mount and verifies the original config is back and, when restart_service is True, that the EasyMesh service is active again. The self-reboot timer is cancelled only after these checks pass, so the Agent still reboots itself if the restore fails.
    Parameters :
        initialize - Testbed initialization object used to run commands on the Agent.
        agent - Name of the Agent, such as 'extender1'.
        original_passphrase - Passphrase read before the invalid one was applied; when None, only the invalid passphrase is rejected.
        restart_service - True to restart the EasyMesh service after the unmount, so the running service stops using the invalid passphrase.
    Return Value: True if the original config is restored and the timer is cancelled, otherwise False with the timer left armed.

    Example:
        restored = restore_original_config(initialize, "extender1", "OriginalPassphrase", restart_service=True)
    """
    connection = initialize.read_from_database(agent, "connection")
    connection_obj = initialize.get_connection_module_object(connection)
    connection_obj.execute_command(agent, f"umount {AGENT_BACKHAUL_CONFIG} 2>/dev/null; rm -f {TEMP_CONFIG}")
    mounted = connection_obj.execute_command(agent, f"grep -c ' {AGENT_BACKHAUL_CONFIG} ' /proc/mounts")
    if str(mounted).strip().splitlines()[-1:] != ["0"]:
        report_logger.print_error(f"FAIL: {agent}: the bind mount over {AGENT_BACKHAUL_CONFIG} could not be removed, the self-reboot timer is left armed")
        return False
    current = get_backhaul_passphrase(initialize, agent)
    if current is None or current == INVALID_PASSPHRASE or (original_passphrase is not None and current != original_passphrase):
        report_logger.print_error(f"FAIL: {agent}: the original Backhaul_KeyPassphrase is not in place, the self-reboot timer is left armed")
        return False
    if restart_service:
        try:
            connection_obj.execute_command(agent, f"systemctl restart {AGENT_SERVICES}", blocking_call=False)
        except Exception as error:
            # The restart can drop the SSH session, so an error here is expected.
            report_logger.print_info(f"INFO: {agent}: the service restart ended with: {error}")
        active = False
        deadline = time.monotonic() + SERVICE_RESTORE_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            time.sleep(POLL_INTERVAL_SECONDS)
            try:
                state = connection_obj.execute_command(agent, f"systemctl is-active {AGENT_SERVICES}")
            except Exception:
                continue
            if str(state).strip().splitlines()[-1:] == ["active"]:
                active = True
                break
        if not active:
            report_logger.print_error(f"FAIL: {agent}: {AGENT_SERVICES} is not active within {SERVICE_RESTORE_TIMEOUT_SECONDS}s of the restart, the self-reboot timer is left armed")
            return False
    connection_obj.execute_command(agent, f"kill $(cat {TIMER_PID_FILE}) 2>/dev/null; rm -f {TIMER_PID_FILE}")
    return True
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
    Return Value: List of the Agents that are unreachable after the restart. An Agent that did not go down, or whose ping result could not be evaluated, is left out and a FAIL is reported for it.

    Example:
        down_times = {}
        down_agents = restart_and_verify_down(initialize, ["extender1"], {"extender1": "192.168.1.10"}, down_times)
    """
    if not agents:
        report_logger.print_error("FAIL: No Agents were given to restart")
        return []
    # The restart is sent to all Agents in parallel, like the self-reboot recovery, so no Agent restarts later than another.
    # The restart drops the SSH session, so do not wait for its output or exit code, that wait is what raised the error.
    with ThreadPoolExecutor(max_workers=len(agents)) as executor:
        futures = {}
        for agent in agents:
            connection = initialize.read_from_database(agent, "connection")
            connection_obj = initialize.get_connection_module_object(connection)
            futures[agent] = executor.submit(connection_obj.execute_command, agent, f"systemctl restart {AGENT_SERVICES}", blocking_call=False)
    for agent, future in futures.items():
        # The restart drops the SSH session, so the command may end with a connection error.
        if future.exception() is not None:
            report_logger.print_info(f"INFO: {agent}: the restart command ended with: {future.exception()}")
    # All Agents are polled in one shared loop, so no Agent waits for another to finish; each Agent has the same deadline measured from the restart.
    pending = list(agents)
    down_agents = []
    deadline = time.monotonic() + ONBOARDING_TIMEOUT_SECONDS
    while pending and time.monotonic() < deadline:
        for agent in list(pending):
            loss = get_packet_loss(initialize, "controller", agent_ips[agent])
            if loss is None:
                report_logger.print_error(f"FAIL: The ping result for {agent} ({agent_ips[agent]}) could not be evaluated")
                pending.remove(agent)
            elif loss >= 100:
                report_logger.print_success(f"PASS: {agent} is down after the service restart")
                down_agents.append(agent)
                if down_times is not None:
                    down_times[agent] = initialize.get_time_stamp("controller")
                pending.remove(agent)
        if pending:
            time.sleep(POLL_INTERVAL_SECONDS)
    for agent in pending:
        report_logger.print_error(f"FAIL: {agent} did not go down within {ONBOARDING_TIMEOUT_SECONDS}s of the service restart")
    return down_agents
def get_backhaul_passphrase(initialize, agent):
    """
    Syntax : get_backhaul_passphrase(initialize, agent)
    Description : Reads the Backhaul_KeyPassphrase value from the Agent backhaul config. The complete JSON string, including escaped characters such as ", is extracted and JSON-decoded, so passphrases that share a prefix are not compared as equal.
    Parameters :
        initialize - Testbed initialization object used to run commands on the Agent.
        agent - Name of the Agent, such as 'extender1'.
    Return Value: The decoded passphrase string, or None if it cannot be read or decoded.

    Example:
        passphrase = get_backhaul_passphrase(initialize, "extender1")
    """
    connection = initialize.read_from_database(agent, "connection")
    connection_obj = initialize.get_connection_module_object(connection)
    # The pattern accepts escaped characters inside the string, the same way as the sed expression that applies the invalid passphrase.
    output = connection_obj.execute_command(agent, r'''grep -o '"Backhaul_KeyPassphrase"[[:space:]]*:[[:space:]]*"\([^"\\]\|\\.\)*"' ''' + AGENT_BACKHAUL_CONFIG)
    for line in str(output).splitlines():
        match = re.search(r'"Backhaul_KeyPassphrase"\s*:\s*("(?:[^"\\]|\\.)*")', line)
        if match:
            try:
                return json.loads(match.group(1))
            except ValueError:
                return None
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

    Example:
        restored = verify_original_config_restored(initialize, "extender1", "OriginalPassphrase")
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
