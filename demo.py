"""Demo: a bill-pay agent guarded by Vesper on Terminal 3.

Run:  python demo.py            (sandbox mode, zero spend)
      VESPER_T3_MODE=live T3N_API_KEY=... python demo.py   (real T3N testnet)

Scenario (patterns from DeptPay, Victor's live payments portal):
a merchant-settlement agent pays supplier invoices under a private mandate.
The counterparty never sees the mandate; it can verify the signed receipt.
"""
import json

from vesper_t3.guard import VesperGuard

MANDATE = {
    "currency": "NGN",
    "per_payment_cap": 500_000,
    "daily_cap": 1_500_000,
    "approval_threshold": 200_000,
    "counterparty_allowlist": ["supplier:acme-foods", "supplier:lagos-packaging"],
    "counterparty_denylist": ["supplier:flagged-traders"],
    "data_share_scopes": ["invoice_status", "delivery_confirmation"],
}


def show(title, result):
    print(f"\n== {title} ==")
    print(json.dumps(result, indent=2, default=str))


def main():
    guard = VesperGuard()
    print(f"Mode: {guard.t3.mode}")

    onboarded = guard.onboard_agent("settlement-agent", MANDATE)
    did = onboarded["agent_did"]
    show("1. Agent onboarded (org + DID + credits + mandate)", onboarded)

    show("2. Routine invoice payment inside mandate -> allow",
         guard.check_action(did, "payment.pay_invoice", "supplier:acme-foods",
                            {"amount": 85_000, "currency": "NGN"}))

    show("3. Large payment above approval threshold -> require_approval",
         guard.check_action(did, "payment.pay_invoice", "supplier:acme-foods",
                            {"amount": 350_000, "currency": "NGN"}))

    show("4. Payment above per-payment cap -> block",
         guard.check_action(did, "payment.pay_invoice", "supplier:acme-foods",
                            {"amount": 900_000, "currency": "NGN"}))

    show("5. Denylisted counterparty -> block",
         guard.check_action(did, "payment.pay_invoice", "supplier:flagged-traders",
                            {"amount": 40_000, "currency": "NGN"}))

    show("6. Changed destination account, unverified -> require_approval",
         guard.check_action(did, "payment.pay_invoice", "supplier:lagos-packaging",
                            {"amount": 120_000, "currency": "NGN",
                             "account_changed": True, "account_verified": False}))

    # The agent pays a new supplier, the goods never arrive: failure recorded.
    first = guard.check_action(did, "payment.pay_invoice", "supplier:new-vendor",
                               {"amount": 60_000, "currency": "NGN"})
    show("7. First payment to a new supplier -> require_approval", first)
    guard.record_outcome(did, "payment.pay_invoice", "supplier:new-vendor",
                         {"amount": 60_000, "currency": "NGN"}, "failure",
                         "Paid after approval; goods never delivered, supplier unreachable.")
    show("8. Same payment retried after recorded failure -> block",
         guard.check_action(did, "payment.pay_invoice", "supplier:new-vendor",
                            {"amount": 60_000, "currency": "NGN"}))

    receipt_id = first["receipt_id"]
    show("9. Receipt verification (DID-bound, mandate hash only)",
         guard.verify_receipt(receipt_id))

    show("10. Traction dashboard (unique DIDs, credits, decisions)",
         guard.dashboard())


if __name__ == "__main__":
    main()
