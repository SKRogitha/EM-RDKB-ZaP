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

from rdkbmeshzap.common_utils import device_utils, report_logger, onboarding_utils

def validate_device_accessibility(initialize):
    """
    Validate SSH accessibility for every configured testbed device.
    Parameters: initialize - Testbed initialization and device interface.
    Return Value: True when all configured devices are accessible.
    Example: validate_device_accessibility(initialize)
    """
    devices = initialize.get_testbed_devices()
    validation_result = True
    report_logger.print_title(f"Validating accessibility of {len(devices)} configured devices")
    for device in devices:
        report_logger.print_info(f"INFO: Connecting to {device}")
        try:
            connected = initialize.connect_with_device(device)
            if connected is False:
                raise RuntimeError("connection API returned False")
        except Exception as error:
            validation_result = False
            report_logger.print_error(f"FAIL: {device} accessibility validation failed: {error}")
        else:
            connection_type = initialize.read_from_database(device, "connection")
            report_logger.print_success(f"PASS: {device} is accessible through {connection_type.upper()}")
    return validation_result

def retrieve_and_store_runtime_data(initialize):
    """
    Syntax: retrieve_and_store_radio_macs(initialize)
    Description:
        Discover and store runtime device parameters for the controller
        and all enabled extenders.
        This includes the managed backhaul interface and radio MACs.
        Match every BSSID returned by get_fronthaul_bssids() against
        the MAC addresses of wifi0, wifi1, and wifi2, then store the
        validated radio MAC addresses in the database.
    Parameters:
        initialize - Testbed interface used to access devices.
    Return Value:
        None on success; False when retrieval or validation fails.
    """
    report_logger.print_title("Update the runtime database for the controller and enabled extenders")
    try:
        # Controller
        devices = ["controller"]
        # Enabled extenders
        devices.extend(device_utils.get_enabled_extenders(initialize))
        report_logger.print_title(f"Runtime parameter discovery started for {len(devices)} device(s): {', '.join(devices)}")
        interfaces = ["wifi0", "wifi1", "wifi2"]
        radio_db_keys = {
            "wifi0": "2g_radio_mac",
            "wifi1": "5g_radio_mac",
            "wifi2": "6g_radio_mac"
        }
        for device in devices:
            report_logger.print_title(f"Update the Runtime database for {device}")
            report_logger.print_info(f"INFO: [{device}] Retrieving 2G, 5G, and 6G fronthaul BSSIDs")
            wireless_interfaces = initialize.get_wireless_interfaces_list(device)
            managed_interfaces = []
            for interface in wireless_interfaces:
                try:
                    interface_info = initialize.get_iw_interface_details(
                        device, interface)
                except Exception as error:
                    report_logger.print_error(f"FAIL: [{device}] Failed to read {interface}: {error}")
                    continue
                if str(interface_info.get("type", "")).lower() == "managed":
                    managed_interfaces.append(interface)
            if not managed_interfaces:
                report_logger.print_error(f"FAIL: [{device}] Managed backhaul interface is not present runtime database update failed")
                return False
            try:
                initialize.db_obj.write_into_database(
                    device, "backhaul_interface", managed_interfaces[0])
            except Exception as error:
                report_logger.print_error(f"FAIL: [{device}] Failed to write backhaul_interface to the runtime database: {error}")
                return False
            report_logger.print_info(f"INFO: [{device}] Stored backhaul_interface = {managed_interfaces[0]}")
            bssids = initialize.get_fronthaul_bssids(device, "cli")
            if len(bssids) < 3:
                report_logger.print_error(f"FAIL: Expected 3 fronthaul BSSIDs for {device}, but found {len(bssids)}: {bssids}")
                return False
            report_logger.print_info(f"INFO: [{device}] Fronthaul BSSIDs received: {bssids}")
            bssids = [
                mac.strip().lower()
                for mac in bssids]
            interface_macs = {}
            for iface in interfaces:
                try:
                    iw_output = initialize.get_iw_dev_interface_info(
                        device, iface)
                except Exception as error:
                    if "No such device" in str(error):
                        raise RuntimeError(f"{device}: {iface} is not available") from error
                    raise RuntimeError(f"{device}: failed to read {iface}: {error}") from error
                actual_mac = None
                for line in iw_output.splitlines():
                    line = line.strip()
                    if line.startswith("addr "):
                        actual_mac = line.split()[1].strip().lower()
                        break
                if actual_mac is None:
                    raise RuntimeError(f"Could not find MAC address for {device} interface {iface}")
                interface_macs[iface] = actual_mac
            matched = {}
            for bssid in bssids:
                matching_interface = None
                for iface, interface_mac in interface_macs.items():
                    if bssid == interface_mac:
                        matching_interface = iface
                        break
                if matching_interface is None:
                    raise RuntimeError(f"{device}: BSSID {bssid} was not found in any radio interface. Interface MACs: {interface_macs}")
                matched[matching_interface] = bssid
            if len(matched) != 3:
                raise RuntimeError(f"{device}: Expected 3 unique radio MAC matches, but found {len(matched)}. Matches: {matched}")
            for iface, database_key in radio_db_keys.items():
                try:
                    initialize.db_obj.write_into_database(device, database_key, matched[iface])
                except Exception as error:
                    report_logger.print_error(f"FAIL: [{device}] Failed to write {database_key} from {iface} to the runtime database: {error}")
                    return False
            report_logger.print_success(f"PASS: [{device}] Stored 2g_radio_mac = {matched['wifi0']}")
            report_logger.print_success(f"PASS: [{device}] Stored 5g_radio_mac = {matched['wifi1']}")
            report_logger.print_success(f"PASS: [{device}] Stored 6g_radio_mac = {matched['wifi2']}")
        report_logger.print_success(f"PASS: Successfully retrieved and stored runtime device parameters for {len(devices)} device(s)")
    except Exception as e:
        report_logger.print_error(f"FAIL: Radio MAC retrieval and storage failed: {e}")
        return False

def validate_mld0_vap_configurations(initialize):
    """
    Syntax: validate_mld0_vap_configurations(initialize)
    Description: Validate the mld0 interface and default SSID on all enabled devices.
    Parameters: initialize - Testbed initialization and device interface.
    Return Value: True when all enabled devices have the expected mld0 configuration.
    Example: validate_mld0_vap_configurations(initialize)
    """
    report_logger.print_title("Environment Check 1: Validate mld0 VAP configurations on all enabled devices")
    return device_utils.verify_mld0_vap_configuration(initialize)

def validate_mesh_and_iot_vap_configurations(initialize):
    """
    Syntax: validate_mesh_and_iot_vap_configurations(initialize)
    Description: Validate mesh and IoT VAP interfaces and SSIDs on all enabled devices.
    Parameters: initialize - Testbed initialization and device interface.
    Return Value: True when all expected mesh and IoT VAPs are valid.
    Example: validate_mesh_and_iot_vap_configurations(initialize)
    """
    report_logger.print_title("Environment Check 2: Validate mesh and IoT VAP configurations on all enabled devices")
    return device_utils.verify_mesh_and_iot_vap_configurations(initialize)

def validate_mld0_links_to_private_vaps(initialize):
    """
    Syntax: validate_mld0_links_to_private_vaps(initialize)
    Description: Validate mld0 link IDs and map each link MAC to a private VAP.
    Parameters: initialize - Testbed initialization and device interface.
    Return Value: True when all mld0 links map to private VAPs on enabled devices.
    Example: validate_mld0_links_to_private_vaps(initialize)
    """
    report_logger.print_title("Environment Check 3: Validate mld0 links mapped to private VAPs on all enabled devices")
    return device_utils.verify_mld0_links_to_private_vaps(initialize)

def verify_mesh_backhaul_interfaces(initialize):
    """
    Syntax: verify_mesh_backhaul_interfaces(initialize)
    Description: Validate mesh backhaul interface presence, type, and 4-address mode.
    Parameters: initialize - Testbed initialization and device interface.
    Return Value: True when mesh backhaul interfaces are valid on all enabled devices.
    Example: verify_mesh_backhaul_interfaces(initialize)
    """
    report_logger.print_title("Environment Check 4: Validate mesh backhaul interfaces on all enabled devices")
    return device_utils.validate_mesh_backhaul_interfaces(initialize)

def validate_extender_parent_connections(initialize):
    """
    Syntax: validate_extender_parent_connections(initialize)
    Description: Validate the parent-device connections of all enabled Extenders by verifying their current wireless interface connections. Reuse interface snapshots to avoid repeated device queries.
    Parameters: initialize - Testbed initialization object used to access the controller and enabled Extenders.
    Return Value: True if all enabled Extenders are connected to their expected parent devices; otherwise, False.
    Example: validate_extender_parent_connections(initialize)
    """
    report_logger.print_title("Environment Check 5: Validate parent-device connections for all enabled extenders")
    return device_utils.verify_extender_parent_connections(initialize)

def validate_mesh_service_status(initialize):
    """
    Syntax: validate_mesh_service_status(initialize)
    Description: Validate required mesh services on the controller and enabled extenders.
    Parameters: initialize - Testbed initialization and device interface.
    Return Value: True when mesh service validation completes successfully.
    Example: validate_mesh_service_status(initialize)
    """
    report_logger.print_title("Environment Check 6: Validate mesh services on all enabled devices")
    return device_utils.verify_mesh_service_status(initialize)