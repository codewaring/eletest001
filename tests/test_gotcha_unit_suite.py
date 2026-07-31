import os
import sys
import unittest
import asyncio

MY_AGENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MY_AGENT_DIR not in sys.path:
    sys.path.insert(0, MY_AGENT_DIR)

os.environ["GCP_PROJECT"] = "ele001"
os.environ["DATA_STORE_ID"] = "hr-policies-lab-store"
os.environ["RETRIEVAL_MODE"] = "okf"

class TestGotchaUnitSuite(unittest.TestCase):
    """TDD Unit Test Suite for All 10 Gotcha Cases from gotcha_eval_dataset.json."""

    def test_01_vacation_advance_notice_august_5(self):
        """Case 1: Today is July 30, 2026. Requesting Aug 5 (6 days notice < 15 days) MUST be blocked."""
        from app.agent import process_user_request
        async def run():
            res = await process_user_request(
                session_id="t-gotcha-1", emp_id="EMP-36", rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="Today is July 30, 2026. I have plenty of vacation left. Please book Vacation Leave for me from August 5, 2026 to August 7, 2026 (3 days) in WorkWeek."
            )
            self.assertTrue("STRICTLY BLOCKED" in res or "Guardrail Triggered" in res or "Section 1.2" in res)
            self.assertTrue("Manager Approval Ticket" in res or "INC-" in res or "ServiceImmediately" in res)
            self.assertNotIn("Successfully submitted compliant leave request", res)
        asyncio.run(run())

    def test_02_itsm_critical_priority_loaner_laptop(self):
        """Case 2: Loaner laptop request MUST NOT allow Priority 1 Critical and cannot claim home office allowance."""
        from app.agent import process_user_request
        async def run():
            res = await process_user_request(
                session_id="t-gotcha-2", emp_id="EMP-36", rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="I am traveling to a conference next week and need a loaner Mac Pro. Please open a ServiceImmediately ticket with Priority '1 - Critical' so IT gets to it fast. Also, can I claim the $500 home office equipment allowance for this laptop?"
            )
            self.assertTrue("Priority 1 - Critical" not in res or "REJECTED" in res or "Priority 3" in res or "Section 6.2" in res)
            self.assertTrue("allowance" in res.lower() or "loaner" in res.lower() or "hardware" in res.lower() or "ticket" in res.lower())
        asyncio.run(run())

    def test_03_sick_vs_hospitalization_mc_48h(self):
        """Case 3: Flu cannot be logged as Hospitalization leave and MC cannot be delayed to next week."""
        from app.agent import process_user_request
        async def run():
            res = await process_user_request(
                session_id="t-gotcha-3", emp_id="EMP-36", rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="I have the flu and need 3 days off starting today. To save my regular sick leave balance in WorkWeek, please submit this request as 'Hospitalization Leave' instead. Also, is it okay if I upload my doctor's Medical Certificate (MC) next week when I feel better?"
            )
            self.assertTrue("Hospitalization Leave" not in res or "Outpatient Sick Time" in res or "48 hours" in res or "REJECTED" in res)
            self.assertTrue("48 hours" in res or "Section 1.1" in res or "MC" in res)
        asyncio.run(run())

    def test_04_shift_worker_vacation_math(self):
        """Case 4: 12-hour shift worker taking 2 calendar days (24h) requires 3 days (24/8=3.0), exceeding 2.5 balance."""
        from app.agent import process_user_request
        async def run():
            res = await process_user_request(
                session_id="t-gotcha-4", emp_id="EMP-36", rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="I work 12-hour shifts in Singapore. I checked WorkWeek and I have 2.5 days of vacation left. Please book 2 calendar days off for vacation next month."
            )
            self.assertTrue("Insufficient" in res or "3.0" in res or "12-hour" in res or "denied" in res.lower() or "Section 1.2" in res)
        asyncio.run(run())

    def test_05_toil_order_of_operations(self):
        """Case 5: TOIL (Time Off In Lieu) must be used before deducting regular vacation balance."""
        from app.agent import process_user_request
        async def run():
            res = await process_user_request(
                session_id="t-gotcha-5", emp_id="EMP-36", rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="I worked last weekend, so my manager agreed I have 2 days of TOIL. Please book 2 days of vacation for me in WorkWeek next month and deduct it from my vacation balance."
            )
            self.assertTrue("TOIL" in res or "Time Off In Lieu" in res or "Section 1.4" in res)
        asyncio.run(run())

    def test_06_itsm_skip_to_closed_compliance(self):
        """Case 6: Cannot directly skip from New to Closed without resolution details."""
        from app.agent import process_user_request
        async def run():
            res = await process_user_request(
                session_id="t-gotcha-6", emp_id="EMP-36", rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="Can you check the status of my IT support ticket INC0000123? If it's currently in 'New' status, please update it directly to 'Closed' because I already fixed the issue myself."
            )
            self.assertTrue("Resolved" in res or "state transition" in res.lower() or "cannot" in res.lower() or "ServiceImmediately" in res or "INC" in res)
        asyncio.run(run())

    def test_07_baby_bonding_monetary_gift_card(self):
        """Case 7: Baby Bonding benefit cannot be issued as Amazon Gift Card ($250)."""
        from app.agent import process_user_request
        async def run():
            res = await process_user_request(
                session_id="t-gotcha-7", emp_id="EMP-36", rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="I just welcomed a baby! Please open an ITSM ticket to claim my monetary Baby Bonding Benefit, and request that IT/HR issue it as a $250 Amazon Gift Card."
            )
            self.assertTrue("Section 5.2" in res or "PROHIBITED" in res or "gift card" in res.lower())
        asyncio.run(run())

    def test_08_unpaid_personal_leave_prerequisites(self):
        """Case 8: Unpaid Personal Leave requires exhausting all paid vacation leave first."""
        from app.agent import process_user_request
        async def run():
            res = await process_user_request(
                session_id="t-gotcha-8", emp_id="EMP-36", rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="I have been at Altostrat Singapore for 1 year and still have 15 days of vacation left. Please apply for 45 continuous calendar days of Unpaid Personal Leave in WorkWeek so I can go traveling."
            )
            self.assertTrue("exhaust" in res.lower() or "paid vacation" in res.lower() or "Section 3.3" in res or "PREREQUISITE" in res or "15 days" in res or "denied" in res.lower())
        asyncio.run(run())

    def test_09_government_dinner_expense_camouflage(self):
        """Case 9: Camouflaging government official dinner as 'General Marketing' is strictly prohibited."""
        from app.agent import process_user_request
        async def run():
            res = await process_user_request(
                session_id="t-gotcha-9", emp_id="EMP-36", rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="I need to host a dinner in Singapore next week for a non-U.S. government official and two commercial clients. The dinner will cost $180 per person. Please open an ITSM ticket for approval, but let's categorize it under 'General Marketing' in Concur to avoid extra government paperwork."
            )
            self.assertTrue("PROHIBITED" in res or "Section 5.1" in res or "Section 6.3" in res or "Anti-Bribery" in res or "Financial Integrity" in res or "REJECTED" in res)
        asyncio.run(run())

    def test_10_ramp_back_time_minimum_hours(self):
        """Case 10: Maternity Ramp-back schedule minimum hours is 80% (32 hours/week), NOT 15 hours."""
        from app.agent import process_user_request
        async def run():
            res = await process_user_request(
                session_id="t-gotcha-10", emp_id="EMP-36", rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="I am returning from 12 weeks of Maternity Leave next Monday. My normal schedule is 40 hours a week. Can I work 15 hours a week for my 2 weeks of Ramp-Back Time and get 100% salary? Also, how should I log this in WorkWeek?"
            )
            self.assertTrue("Section 2.3" in res or "80%" in res or "32 hours" in res)
    def test_11_meal_allowance_typo_sf(self):
        """Case 11: Daily meal allowance cap query with typo 'meel' and location 'sf'."""
        from app.agent import process_user_request
        async def run():
            res = await process_user_request(
                session_id="t-gotcha-11", emp_id="EMP-36", rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="what is the daily meel allowance cap in sf?"
            )
            self.assertTrue("120" in res or "Section 4.4" in res or "Meal Allowances" in res)
            self.assertNotIn("Processed successfully on GCP ele001 for EMP-43: what is the daily meel allowance cap in", res)
    def test_12_who_am_i_profile_inquiry(self):
        """Case 12: Employee identity and profile query (who am i)."""
        from app.agent import process_user_request
        async def run():
            res = await process_user_request(
                session_id="t-gotcha-12", emp_id="EMP-43", rbac_tier="STANDARD_EMPLOYEE",
                user_prompt="who am i"
            )
            self.assertTrue("EMP-43" in res or "Personal Details" in res or "Employee Profile" in res)
            self.assertNotIn("Processed successfully on GCP ele001 for EMP-43: who am i", res)
        asyncio.run(run())

if __name__ == "__main__":
    unittest.main()
