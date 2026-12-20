import unittest

from vesper_t3.did import is_valid_did, mandate_hash, normalise_did
from vesper_t3.guard import VesperGuard
from vesper_t3.store import Store

MANDATE = {
    "currency": "NGN",
    "per_payment_cap": 500_000,
    "daily_cap": 1_500_000,
    "approval_threshold": 200_000,
    "counterparty_allowlist": ["supplier:acme-foods"],
    "counterparty_denylist": ["supplier:flagged-traders"],
    "data_share_scopes": ["invoice_status"],
}


class TestDID(unittest.TestCase):
    def test_valid_did(self):
        self.assertTrue(is_valid_did("did:t3n:0a1b2c3d4e5f60718293a4b5c6d7e8f9"))

    def test_invalid_did_rejected(self):
        self.assertFalse(is_valid_did("did:web:example.com"))
        with self.assertRaises(ValueError):
            normalise_did("not-a-did")

    def test_mandate_hash_stable_and_content_sensitive(self):
        self.assertEqual(mandate_hash(MANDATE), mandate_hash(dict(MANDATE)))
        changed = {**MANDATE, "per_payment_cap": 1}
        self.assertNotEqual(mandate_hash(MANDATE), mandate_hash(changed))


class TestGuard(unittest.TestCase):
    def setUp(self):
        self.guard = VesperGuard(Store(), t3_mode="sandbox")
        self.did = self.guard.onboard_agent("settlement-agent", MANDATE)["agent_did"]

    def check(self, target, amount, **extra):
        return self.guard.check_action(
            self.did, "payment.pay_invoice", target,
            {"amount": amount, "currency": "NGN", **extra})

    def test_onboarding_mints_did_and_registers_mandate(self):
        self.assertTrue(is_valid_did(self.did))
        agent = self.guard.store.get_agent(self.did)
        self.assertEqual(agent["mandate_hash"], mandate_hash(MANDATE))

    def test_routine_payment_allowed(self):
        self.assertEqual(self.check("supplier:acme-foods", 85_000)["decision"], "allow")

    def test_above_approval_threshold_needs_approval(self):
        self.assertEqual(self.check("supplier:acme-foods", 350_000)["decision"],
                         "require_approval")

    def test_above_per_payment_cap_blocked(self):
        self.assertEqual(self.check("supplier:acme-foods", 900_000)["decision"], "block")

    def test_denylisted_counterparty_blocked(self):
        self.assertEqual(self.check("supplier:flagged-traders", 10_000)["decision"],
                         "block")

    def test_unlisted_counterparty_needs_approval(self):
        self.assertEqual(self.check("supplier:unknown", 10_000)["decision"],
                         "require_approval")

    def test_changed_account_needs_approval(self):
        r = self.check("supplier:acme-foods", 50_000,
                       account_changed=True, account_verified=False)
        self.assertEqual(r["decision"], "require_approval")

    def test_repeat_after_failure_blocked(self):
        self.guard.record_outcome(self.did, "payment.pay_invoice",
                                  "supplier:acme-foods",
                                  {"amount": 85_000, "currency": "NGN"},
                                  "failure", "Goods never delivered.")
        r = self.check("supplier:acme-foods", 85_000)
        self.assertEqual(r["decision"], "block")
        self.assertTrue(r["recalled_failures"])

    def test_failure_memory_is_per_agent(self):
        other = self.guard.onboard_agent("second-agent", MANDATE)["agent_did"]
        self.guard.record_outcome(self.did, "payment.pay_invoice",
                                  "supplier:acme-foods",
                                  {"amount": 85_000, "currency": "NGN"},
                                  "failure", "Goods never delivered.")
        r = self.guard.check_action(other, "payment.pay_invoice",
                                    "supplier:acme-foods",
                                    {"amount": 85_000, "currency": "NGN"})
        self.assertEqual(r["decision"], "allow")

    def test_receipt_binds_did_and_verifies(self):
        r = self.check("supplier:acme-foods", 85_000)
        v = self.guard.verify_receipt(r["receipt_id"])
        self.assertTrue(v["valid"])
        self.assertEqual(v["receipt"]["agent_did"], self.did)
        self.assertEqual(v["receipt"]["mandate_hash"], mandate_hash(MANDATE))

    def test_tampered_receipt_fails_verification(self):
        r = self.check("supplier:acme-foods", 85_000)
        self.guard.store.db.execute(
            "UPDATE receipts SET decision='block' WHERE id=?", (r["receipt_id"],))
        self.guard.store.db.commit()
        self.assertFalse(self.guard.verify_receipt(r["receipt_id"])["valid"])

    def test_unknown_agent_blocked_without_receipt(self):
        r = self.guard.check_action("did:t3n:" + "ab" * 20,
                                    "payment.pay_invoice", "supplier:acme-foods",
                                    {"amount": 1})
        self.assertEqual(r["decision"], "block")
        self.assertIsNone(r["receipt_id"])

    def test_data_share_scope_enforced(self):
        ok = self.guard.check_action(self.did, "data.share", "partner:logistics",
                                     {"scope": "invoice_status"})
        bad = self.guard.check_action(self.did, "data.share", "partner:logistics",
                                      {"scope": "bank_statements"})
        self.assertEqual(ok["decision"], "allow")
        self.assertEqual(bad["decision"], "block")

    def test_dashboard_counts_dids_credits_decisions(self):
        self.check("supplier:acme-foods", 85_000)
        self.check("supplier:acme-foods", 900_000)
        d = self.guard.dashboard()
        self.assertEqual(d["unique_dids"], 1)
        self.assertEqual(d["guard_checks"], 2)
        self.assertEqual(d["credits_consumed"], 2)
        self.assertEqual(d["decisions"].get("allow"), 1)
        self.assertEqual(d["decisions"].get("block"), 1)


if __name__ == "__main__":
    unittest.main()
