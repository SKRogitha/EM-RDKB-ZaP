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

import io
import os
import sys
import time
import pytest
from contextlib import redirect_stdout
from html import escape
from pathlib import Path
from urllib.parse import quote
from datetime import datetime

from playwright.sync_api import Error as PlaywrightError
from zaero.utils import zi_logger
from zaero.utils.database import Database
from packet_analyzer.protocol_validation import common_protocol_validation
from packet_analyzer.packet_dissector import error_list
from rdkbmeshzap.common_utils import failure_diagnostics, report_logger, test_environment_checks
from rdkbmeshzap.framework_extensions.framework_extension import Framework_Extension
from rdkbmeshzap.common_utils.test_report_utils import TeeOutput

setup_sections = {
	"setup_accessibility": "",
	"database_update": "",
	"test_environment_check": "",
}
protocol_validation_results = []
setup_failure = ""

def open_device_connections(initialize):
	# Collect connection failures so setup can report all affected devices.
	failed_connections = []
	for device in initialize.get_testbed_devices():
		try:
			connected = initialize.connect_with_device(device)
			if connected is False:
				failed_connections.append(f"Could not open {device} connection: connection API returned False")
		except Exception as error:
			failed_connections.append(f"Could not open {device} connection: {error}")
	return failed_connections

def close_device_connections(initialize):
	# Best-effort cleanup is shared by session and per-test fixtures.
	for device in initialize.get_testbed_devices():
		try:
			initialize.close_connection(device)
		except Exception:
			pass

@pytest.fixture(scope="session", autouse=True)
def initialize():
	# Use the extended Zaero object for the test session.
	zaero_obj = Framework_Extension()
	current_directory = Path(__file__).parent / "config"
	zaero_obj.initialize_database(current_directory)
	platform = zaero_obj.read_from_database("controller", "platform")
	zaero_obj.configure_platform(platform)
	for device_name, device_data in Database._Database__database.items():
		device_data.setdefault(
			"device_present", device_name not in {"protocol", "test_parameters", "profile_type", "em_services"})
	pcap_log_dir = zaero_obj.read_from_database("controller", "pcap_remote_dir")
	pcap_local_dir = zaero_obj.read_from_database("controller", "pcap_local_dir")
	Path(pcap_local_dir).mkdir(parents=True, exist_ok=True)
	zaero_obj.pcap_log_dir = pcap_log_dir
	yield zaero_obj

@pytest.fixture(scope="session", autouse=True)
def validate_setup_accessibility(initialize):
	captured_output = io.StringIO()
	with redirect_stdout(TeeOutput(sys.stdout, captured_output)):
		accessibility_result = test_environment_checks.validate_device_accessibility(initialize)
	setup_sections["setup_accessibility"] = captured_output.getvalue()
	if accessibility_result is False:
		global setup_failure
		setup_failure = "Setup Accessibility validation failed"
		pytest.exit(setup_failure, returncode=1)
	initialize.accessibility_validated = True
	report_logger.print_success("PASS: All configured devices passed accessibility validation")

@pytest.fixture(scope="session", autouse=True)
def update_runtime_database(initialize, validate_setup_accessibility):
	global setup_failure
	captured_output = io.StringIO()
	with redirect_stdout(TeeOutput(sys.stdout, captured_output)):
		database_update_result = test_environment_checks.retrieve_and_store_runtime_data(initialize)
	setup_sections["database_update"] = captured_output.getvalue()
	if database_update_result is False:
		setup_failure = "Runtime Database Configuration Update failed"

@pytest.fixture(scope="session", autouse=True)
def verify_test_environment(initialize, update_runtime_database):
	global setup_failure
	validation_result = True
	failed_checks = []
	captured_output = io.StringIO()
	with redirect_stdout(TeeOutput(sys.stdout, captured_output)):
		report_logger.print_title("Test Environment Prerequisite Check")
		try:
			for check in (
				test_environment_checks.validate_mld0_vap_configurations,
				test_environment_checks.validate_mesh_and_iot_vap_configurations,
				test_environment_checks.validate_mld0_links_to_private_vaps,
				test_environment_checks.verify_mesh_backhaul_interfaces,
				test_environment_checks.validate_extender_parent_connections,
				test_environment_checks.validate_mesh_service_status,
			):
				try:
					check_result = check(initialize)
					if check_result is False:
						validation_result = False
						failed_checks.append(check.__name__)
				except Exception as error:
					validation_result = False
					failed_checks.append(f"{check.__name__}: {error}")
		finally:
			# Release prerequisite SSH aliases before per-test connections start.
			close_device_connections(initialize)
	setup_sections["test_environment_check"] = captured_output.getvalue()
	if validation_result is False or setup_failure:
		failure_messages = failed_checks
		if validation_result is False:
			failure_messages.append("Test Environment Check failed")
		if setup_failure:
			failure_messages.append(setup_failure)
		setup_failure = "; ".join(failure_messages)
		pytest.exit(setup_failure, returncode=1)
	initialize.setup_validated = True

@pytest.fixture(scope="function", autouse=True)
def test_setup(request, initialize, verify_test_environment):
	if not getattr(initialize, "setup_validated", False):
		pytest.skip("Test Environment validation did not pass")

	playwright_started = browser_started = False
	try:
		# Open fresh device sessions; teardown owns closing them after each test.
		report_logger.print_info(f"INFO: Checking device connections before execution of test case: {request.node.name}")
		connection_errors = open_device_connections(initialize)
		for error in connection_errors:
			report_logger.print_error(f"FAIL: {error}")
		if connection_errors:
			pytest.fail("Could not open all device connections:\n" + "\n".join(connection_errors))
		initialize.set_sniffer_log_location("controller", initialize.pcap_log_dir)
		initialize.ui_start_playwright("controller")
		playwright_started = True
		time.sleep(1)
		initialize.ui_open_browser("controller")
		browser_started = True
		time.sleep(1)
		initialize.ui_open_context("controller")
		time.sleep(1)
		initialize.ui_open_page("controller")
		time.sleep(1)
		yield initialize
	finally:
		try:
			initialize.ui_close_page("controller")
		except Exception:
			pass
		try:
			initialize.ui_close_context("controller")
		except Exception:
			pass
		if browser_started:
			try:
				initialize.ui_close_browser("controller")
			except Exception:
				pass
		if playwright_started:
			try:
				initialize.ui_stop_playwright("controller")
			except Exception:
				pass
		# Close test-owned SSH aliases before the next test starts.
		close_device_connections(initialize)

@pytest.fixture
def resource_usage_dir(request):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    reports_dir = (
        Path(__file__).resolve().parent.parent
        / "Reports"
        / "Resource_usage_report"
    )
    reports_dir.mkdir(parents=True, exist_ok=True)
    test_name = request.node.name
    resource_usage_dir = (
        reports_dir / f"{test_name}_{timestamp}"
    )
    resource_usage_dir.mkdir(parents=True, exist_ok=True)
    return str(resource_usage_dir)

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_setup(item):
	report_logger.clear_error_logs()
	zi_logger.clear_error_logs()
	yield

@pytest.hookimpl(hookwrapper=True, trylast=True)
def pytest_runtest_makereport(item, call):
	outcome = yield
	report = outcome.get_result()
	if report.when != "call":
		return
	excinfo = getattr(call, "excinfo", None)
	playwright_exception = getattr(excinfo, "value", None)
	if not isinstance(playwright_exception, PlaywrightError):
		playwright_exception = None
	if report.longrepr:
		# Preserve traceback details for the custom HTML cell before Console output is shortened.
		report.user_properties.append(("failure_details", str(report.longrepr)))
	errors = report_logger.get_error_logs() + zi_logger.get_error_logs()
	if errors:
		report.outcome = "failed"
		formatted_errors = "\n".join(str(error) for error in errors)
		report.longrepr = "Error logs found:\n" + formatted_errors
		report.user_properties.append(("error_logs", formatted_errors))
	if playwright_exception is not None:
		report.user_properties.append(("playwright_failure", f"ERROR: {type(playwright_exception).__name__}: {playwright_exception}"))
	captured_output = "\n".join(
		content
		for section_name, content in report.sections
		if section_name in ("Captured stdout call", "Captured log call")
	)
	if captured_output:
		report.user_properties.append(("captured_test_output", captured_output))
		report.sections = [
			(section_name, content)
			for section_name, content in report.sections
			if section_name not in ("Captured stdout call", "Captured log call")
		]
	html_path = item.config.getoption("htmlpath", default=None)
	if report.failed:
		if not errors and html_path:
			# Keep the Console concise; the original traceback remains available in failure_details.
			report.longrepr = ""
		try:
			initialize = item.funcargs.get("initialize")
			if initialize is None:
				return
			diagnostic_result = (
				failure_diagnostics.collect_failure_diagnostics(
					initialize,
					Path(html_path).resolve().parent,
					item.name,
				)
				if html_path
				else None
			)
			if diagnostic_result:
				scenario_dir, diagnostic_paths = diagnostic_result
				report_dir = Path(html_path).resolve().parent
				# Link to the device-log folder relative to the generated HTML report.
				relative_diagnostics = scenario_dir.relative_to(report_dir).as_posix() + "/"
				report.user_properties.append(
					(
						"failure_diagnostics_link:Device logs",
						quote(relative_diagnostics, safe="/"),
					)
				)
				report.sections.append(
					("Failure diagnostics", "\n".join(str(path) for path in diagnostic_paths))
				)
				report.longrepr = report.longrepr or "Test failed"
		except Exception as error:
			diagnostics_error = f"{type(error).__name__}: {error}"
			report.user_properties.append(("failure_diagnostics_error", diagnostics_error))
			try:
				report.sections.append(("Failure diagnostics collection error", diagnostics_error))
			except Exception:
				# Ignore this reporting error so it does not hide the test failure.
				pass
		# Include errors raised while collecting diagnostics in the HTML report.
		updated_errors = report_logger.get_error_logs() + zi_logger.get_error_logs()
		if updated_errors:
			formatted_errors = "\n".join(str(error) for error in updated_errors)
			report.user_properties = [
				(name, value)
				for name, value in report.user_properties
				if name != "error_logs"
			]
			report.user_properties.append(("error_logs", formatted_errors))
			report.longrepr = "Error logs found:\n" + formatted_errors

def pytest_html_results_table_html(report, data):
	if report.when == "teardown" or (report.when == "setup" and not report.failed):
		data.clear()
		return
	new_data = []
	properties = getattr(report, "user_properties", [])
	captured_output = "\n".join(value for name, value in properties if name == "captured_test_output")
	captured_output += "\n" + "\n".join(content for section_name, content in getattr(report, "sections", []) if section_name in (f"Captured stdout {report.when}", f"Captured log {report.when}"))
	failure_html = ""
	if report.failed and hasattr(report, "longrepr"):
		property_values = {
			key: "\n".join(value for name, value in properties if name == key)
			for key in ("failure_details", "playwright_failure", "error_logs", "failure_diagnostics_error")
		}
		failure_details = property_values["failure_details"]
		if not failure_details and report.when == "setup":
			failure_details = str(report.longrepr or "")
		playwright_error = property_values["playwright_failure"]
		error_logs = property_values["error_logs"]
		diagnostics_error = property_values["failure_diagnostics_error"]
		error_details = [failure_details] if failure_details else []
		if playwright_error and not failure_details:
			error_details.append(playwright_error)
		if error_logs:
			error_details.append(error_logs)
		if diagnostics_error:
			error_details.append(f"Failure diagnostics collection error: {diagnostics_error}")
		failure_text = (
			"<strong>Error logs:</strong><br>"
			+ "<br><br>".join(escape(details) for details in error_details)
			if error_details
			else escape("Test failed")
		)
		diagnostics_links = [
			(name.partition(":")[2], value)
			for name, value in properties
			if name.startswith("failure_diagnostics_link:")
		]
		if diagnostics_links:
			links_html = "<br>".join(
				f'<button type="button" style="margin:4px 0;padding:4px 12px;'
				f'border:1px solid #d9152e;border-radius:20px;'
				f'background:linear-gradient(110deg,#f35669,#e60012);color:#fff;'
				f'font-size:11px;font-weight:700;letter-spacing:.03em;'
				f'text-transform:uppercase;box-shadow:0 2px 4px rgba(180,20,40,.25);'
				f'cursor:pointer;transition:filter .15s,box-shadow .15s;" '
				f'onmouseover="this.style.filter=\'brightness(.94)\';'
				f'this.style.boxShadow=\'0 3px 6px rgba(180,20,40,.32)\'" '
				f'onmouseout="this.style.filter=\'none\';'
				f'this.style.boxShadow=\'0 2px 4px rgba(180,20,40,.25)\'" '
				f'data-url="{escape(url, quote=True)}" '
				f'onclick="window.open(this.dataset.url, \'_blank\')">'
				f'{escape(label)}</button>'
				for label, url in diagnostics_links
			)
			with redirect_stdout(io.StringIO()):
				diagnostics_title = report_logger.print_title("Failure diagnostics:")
			diagnostics_title = f'<span style="font-size:1.1em;">{diagnostics_title}</span>'
			failure_text += f"<br><br>{diagnostics_title} {links_html}"
		failure_html = (
			'<div><span style="color:red; font-weight:bold; '
			f'white-space:pre-wrap;">{failure_text}</span></div>'
		)
	captured_html = ""
	if captured_output.strip():
		html = "<br>".join(
			report_logger.format_report_line(line)
			for line in captured_output.splitlines()
		)
		captured_html = f"<div>{html}</div>"
	new_data.extend(value for value in (failure_html, captured_html) if value)
	data.clear()
	data.extend(new_data)

def pytest_html_results_table_row(report, cells):
	if report.when == "teardown" or (report.when == "setup" and not report.failed):
		cells.clear()
	elif cells:
		test_name = report.location[2]
		cells[1] = f'<td class="col-testId">{escape(test_name)}</td>'
		cells.pop()

def pytest_html_results_table_header(cells):
	if cells:
		cells.pop()

def pytest_html_results_summary(prefix, summary, postfix):
	prefix.append(report_logger.get_report_style())
	prefix.append('<h2>Testbed Readiness Check</h2>')
	for section_name, title in (
		("setup_accessibility", "Setup Accessibility Validation"),
		("test_environment_check", "Test Environment Prerequisite Check"),
	):
		if not setup_sections[section_name]:
			continue
		section_html = "<br>".join(
			report_logger.format_report_line(line)
			for line in setup_sections[section_name].splitlines()
		)
		section_failure = "<br>".join(
			report_logger.format_report_line(line)
			for line in setup_sections[section_name].splitlines()
			if "FAIL:" in line
		)
		failure_html = (
			f'<div style="margin:0;">'
			f'{report_logger.print_title("Execution Error:")}<br>'
			f'{section_failure}</div>'
			if section_failure
			else ""
		)
		section_html += '<br><div>-------------------------------------------------------</div>'
		prefix.append(
			f'<details class="{section_name}" style="margin-bottom:{0 if section_failure else 10}px;">'
			f'<summary><strong style="color:#003366;">{title}</strong></summary>'
			f"<div>{section_html}</div>"
			"</details>"
		)
		if failure_html:
			prefix.append(failure_html)
		if section_name == "test_environment_check" and setup_failure:
			postfix.append(
				f'<div style="margin:10px 0;">'
				f'<strong style="color:red;">{escape(setup_failure)}</strong></div>'
			)
	if protocol_validation_results:
		test_sections = []
		failed_test_names = "<br>".join(
			f'<strong style="color:red;">FAIL: {escape(result["test_name"])}</strong>'
			for result in protocol_validation_results
			if result["errors"]
		)
		for result in protocol_validation_results:
			analysis_html = "<br>".join(
				report_logger.format_report_line(line)
				for line in result["analysis"].splitlines()
			)
			error_html = "<br>".join(
				report_logger.format_report_line(line)
				for line in result["errors"]
			)
			errors_section = (
				f'<div style="margin-top:8px;"><strong style="color:red;">'
				f"Protocol Validation Errors</strong><br>{error_html}</div>"
				if error_html
				else ""
			)
			test_sections.append(
				f'<details class="protocol_validation_test" style="margin:6px 0;">'
				f'<summary><strong style="color:#003366;">{escape(result["test_name"])}</strong></summary>'
				f"<div>{analysis_html}{errors_section}</div>"
				"</details>"
			)
		prefix.append(
			'<details class="protocol_validation" style="margin-bottom:10px;">'
			'<summary>'
			'<strong style="color:#003366;">Common Protocol Validation</strong> <br>'
			f'{failed_test_names}'
			'</summary>'
			f'<div style="margin-top:8px;">{"".join(test_sections)}</div>'
			'</details>'
		)

@pytest.fixture(scope="function", autouse=True)
def protocol_validation(request, initialize, test_setup):
	capture_name = f"{request.node.name}.pcap"
	report_logger.print_title("========== Start Frame Capture ==========")
	backhaul_iface = initialize.read_from_database("controller", "backhaul_capture_iface")
	frame_filter = initialize.read_from_database("controller", "filter_1905")
	pcap_local_directory = initialize.read_from_database("controller","pcap_local_dir")
	initialize.start_frame_capture(
		"controller", backhaul_iface, frame_filter, capture_name
	)
	yield True
	report_logger.print_title("========== Stop Frame Capture ==========")
	initialize.stop_frame_capture("controller")
	report_logger.print_info(f"INFO: Frame Capture saved as {capture_name}")
	initialize.download_captured_pcap("controller", capture_name)
	initialize.delete_captured_pcap("controller", capture_name)
	capture_path = os.path.join(pcap_local_directory, capture_name)
	if initialize.read_from_database("protocol", "common_protocol_validation"):
		report_logger.print_title("========== Start Common Protocol Validation ==========")
		error_list.clear()
		try:
			analysis_output = common_protocol_validation(capture_path, initialize)
			protocol_validation_results.append(
				{
					"test_name": request.node.name,
					"analysis": analysis_output,
					"errors": list(error_list),
				}
			)
		except Exception as error:
			report_logger.print_error(f"Protocol Validation Failed: {error}")
			pytest.fail(f"Protocol Validation Failed: {error}")
		report_logger.print_title("========== Stop Common Protocol Validation ==========")
	if hasattr(request.node, 'protocol_specific_function'):
		try:
			request.node.protocol_specific_function(capture_name)
		except Exception as ERR:
			raise RuntimeError(f"{ERR}")
