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

from rdkbmeshzap.common_utils import report_logger
import time

def test_sample_pdu(initialize):
    report_logger.print_test("Entering test_sample_pdu")
    try:
        step_index = 1
        initialize.connect_with_device("pdu")
        report_logger.print_step(f"Step {step_index}: Turn on all ports of PDU")
        initialize.pdu_switch_all("pdu")
        report_logger.print_step(f"Step {step_index}: Turn off Extender port ")
        extender_port = initialize.read_from_database('pdu', 'extender1')
        initialize.pdu_off("pdu", extender_port)
        time.sleep(10)
        report_logger.print_step(f"Step {step_index}: Turn on Extender port ")
        initialize.pdu_on("pdu", extender_port)
        time.sleep(10)
    except Exception as e:
        report_logger.print_error(f"FAIL: Exception occurred during test execution: {str(e)}")
    finally:
        initialize.close_connection("pdu")
        report_logger.print_test("Exiting test_sample_pdu")