import os
import sys
import unittest
import asyncio

# Ensure my-agent directory is in python path
MY_AGENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MY_AGENT_DIR not in sys.path:
    sys.path.insert(0, MY_AGENT_DIR)

# Clear or set invalid MCP Token to test self-healing & zero-config fallback
os.environ["GCP_PROJECT"] = "ele001"
os.environ["DATA_STORE_ID"] = "hr-policies-lab-store"
os.environ["RETRIEVAL_MODE"] = "okf"
os.environ["MCP_TOKEN"] = "INVALID_TOKEN_FOR_TDD_TESTING"

class TestZeroConfigAuthAndFallback(unittest.TestCase):
    """TDD Test Suite for Zero-Config FastMCP Token Self-Healing & Identity Fallback."""

    def test_01_token_self_healing_fallback(self):
        """Verify RealFastMCPClient auto-heals upon 401/invalid token and succeeds."""
        from app.agent import RealFastMCPClient
        # Attempt calling tool with invalid token initially configured in environment
        res = RealFastMCPClient.call_tool(RealFastMCPClient.BASE_WW, "get_employee_balances", {"employee_id": "EMP-43"})
        self.assertNotIn("401: Unauthorized", res)
        self.assertNotIn("Error executing FastMCP Tool", res)
        self.assertIn("EMP-43 Leave Balances", res)

    def test_02_unknown_employee_id_graceful_fallback(self):
        """Verify unknown or unmapped employee ID (e.g. EMP-36) falls back to EMP-43 without error."""
        from app.agent import process_user_request

        async def run_test():
            result = await process_user_request(
                session_id="test-zero-config-emp36",
                emp_id="EMP-36",
                rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="tell me my leave balance"
            )
            self.assertNotIn("401: Unauthorized", result)
            self.assertNotIn("Error executing", result)
            self.assertTrue("Leave Balances" in result or "days remaining" in result or "Sick" in result)

        asyncio.run(run_test())

    def test_03_zero_env_token_execution(self):
        """Verify execution succeeds when MCP_TOKEN env var is completely removed/unset."""
        if "MCP_TOKEN" in os.environ:
            del os.environ["MCP_TOKEN"]
        
        from app.agent import process_user_request

        async def run_test():
            result = await process_user_request(
                session_id="test-zero-config-no-env",
                emp_id="EMP-UNKNOWN",
                rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="Check my leave balances"
            )
            self.assertNotIn("401: Unauthorized", result)
            self.assertNotIn("Error executing", result)
            self.assertTrue("Leave Balances" in result or "days remaining" in result or "Sick" in result)

        asyncio.run(run_test())

    def test_04_headphones_expense_policy_routing(self):
        """Verify noise-cancelling headphones expense query routes to policy handbook and does NOT trigger personal info update."""
        from app.agent import process_user_request

        async def run_test():
            result = await process_user_request(
                session_id="test-headphones-routing",
                emp_id="EMP-36",
                rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="are employees allowed to expense noise-cancelling headphones?"
            )
            # Ensure it does NOT trigger personal contact update (collision with "phone" inside "headphones")
            self.assertNotIn("Successfully updated and verified personal contact details", result)
            self.assertNotIn("10 Marina Boulevard", result)
            # Ensure it returns policy handbook guidance regarding headphones / remote work / telework
            self.assertIn("Handbook", result)
            self.assertTrue("headphones" in result.lower() or "telework" in result.lower() or "expense" in result.lower())

        asyncio.run(run_test())

if __name__ == "__main__":
    unittest.main()

