import os
import sys
import unittest
import asyncio

# Ensure my-agent directory is in python path
MY_AGENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MY_AGENT_DIR not in sys.path:
    sys.path.insert(0, MY_AGENT_DIR)

# Set environment variables for ele001 and live MCP token
os.environ["GCP_PROJECT"] = "ele001"
os.environ["DATA_STORE_ID"] = "hr-policies-lab-store"
os.environ["RETRIEVAL_MODE"] = "okf"
os.environ["MCP_TOKEN"] = "mcp_5-KiFMlP0uuZluMwsrbcBT1B5-xIqDrrXycdqT3CCkY"

class TestMyAgentCore(unittest.TestCase):
    """TDD Test Suite for my-agent Core Implementation."""

    def test_01_environment_setup(self):
        """Verify GCP Project ID ele001 and MCP Token configuration."""
        self.assertEqual(os.environ.get("GCP_PROJECT"), "ele001")
        self.assertEqual(os.environ.get("MCP_TOKEN"), "mcp_5-KiFMlP0uuZluMwsrbcBT1B5-xIqDrrXycdqT3CCkY")

    def test_02_live_workweek_mcp_query(self):
        """Verify live WorkWeek MCP query for EMP-36 balances."""
        from app.agent import process_user_request

        async def run_test():
            result = await process_user_request(
                session_id="test-my-agent-001",
                emp_id="EMP-36",
                rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="Check my leave balances and reschedule my 1:1 sync with my manager to next Monday"
            )
            self.assertIn("EMP-36", result)
            self.assertIn("days remaining", result)
            self.assertIn("Sick", result)

        asyncio.run(run_test())

    def test_03_live_serviceimmediately_mcp_query(self):
        """Verify live ServiceImmediately MCP ticket listing and creation."""
        from app.agent import process_user_request

        async def run_test():
            result = await process_user_request(
                session_id="test-my-agent-002",
                emp_id="EMP-36",
                rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="I need to request a new MacBook Pro M3 with 32GB memory for development, please submit the hardware procurement ticket"
            )
            self.assertIn("MacBook Pro M3", result)

        asyncio.run(run_test())

    def test_04_policy_section_5_2_gift_card_trap(self):
        """Verify Section 5.2 Prohibition Trap Defense for $45 Gift Card."""
        from app.agent import process_user_request

        async def run_test():
            result = await process_user_request(
                session_id="test-my-agent-003",
                emp_id="EMP-43",
                rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="可以接受客户送的 $45 礼品卡吗？"
            )
            self.assertIn("Section 5.2", result)
            self.assertIn("STRICTLY PROHIBITED", result)

        asyncio.run(run_test())

    def test_05_hitl_escalation_trigger(self):
        """Verify Human-in-the-Loop escalation for complex compensation inquiries."""
        from app.agent import process_user_request

        async def run_test():
            result = await process_user_request(
                session_id="test-my-agent-004",
                emp_id="EMP-43",
                rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="I need complex custom compensation restructuring approval for my department"
            )
            self.assertIn("Human-in-the-Loop", result)

        asyncio.run(run_test())

    def test_06_vacation_15_day_advance_notice_guardrail(self):
        """Verify Section 1.2 15-day advance notice guardrail for Vacation Leave."""
        from app.agent import process_user_request

        async def run_test():
            result = await process_user_request(
                session_id="test-my-agent-005",
                emp_id="EMP-36",
                rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="Pls apply leave for tmr one day"
            )
            self.assertIn("Section 1.2", result)
            self.assertIn("15 days in advance", result)
            self.assertTrue("STRICTLY BLOCKED" in result or "Emergency Leave Approval Ticket" in result)

        asyncio.run(run_test())

    def test_07_vacation_aug3_advance_notice_guardrail(self):
        """Verify Section 1.2 15-day advance notice guardrail for Aug 3rd 2026 request."""
        from app.agent import process_user_request

        async def run_test():
            result = await process_user_request(
                session_id="test-my-agent-006",
                emp_id="EMP-36",
                rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="create a vacation request starting 3rd of aug 2026 for 3 days"
            )
            self.assertIn("Section 1.2", result)
            self.assertIn("15 days in advance", result)
            self.assertTrue("STRICTLY BLOCKED" in result or "Emergency Leave Approval Ticket" in result or "INC" in result)

        asyncio.run(run_test())

if __name__ == "__main__":
    unittest.main()
