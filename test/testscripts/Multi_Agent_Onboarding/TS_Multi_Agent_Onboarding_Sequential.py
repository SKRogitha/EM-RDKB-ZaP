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

from rdkbmeshzap.common_utils import report_logger, onboarding_utils, device_utils

def test_multi_agent_sequential_onboarding(initialize):
    """
    Verify that 3 EasyMesh Agents can successfully complete Multi-Agent onboarding  when onboarded one at a time, in sequence, and that the Controller's Data Elements model reflects each Agent immediately after it joins.
    """
    report_logger.print_test("Entering test_multi_agent_sequential_onboarding")
    try:
        step_index = 1
        report_logger.print_step(f"STEP {step_index}: Get Enabled Extenders ")
        extenders = device_utils.get_enabled_extenders(initialize)
        report_logger.print_info(f"INFO: Enabled extenders for sequential onboarding: {extenders}")
        onboarding_utils.perform_onboarding_and_verify(initialize,onboarding_type="sequential", step_index=step_index)
        step_index += 1
        onboarding_utils.validate_mesh_ap_configurations(initialize, step_index)
    finally:
        report_logger.print_test("Exiting test_multi_agent_sequential_onboarding")