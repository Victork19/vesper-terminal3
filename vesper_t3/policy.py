"""Mandate policy for payment and operations agents.

Decision ladder: allow < warn < require_approval < block.
A recalled failure with the same fingerprint escalates any decision to block:
the agent is about to repeat a known mistake.

The mandate is the agent owner's private instruction set. It lives on the
Terminal 3 side of the integration (private agent data); counterparties only
ever see the signed receipt, which carries the mandate hash, not the mandate.
"""
from __future__ import annotations

LADDER = {"allow": 0, "warn": 1, "require_approval": 2, "block": 3}


def _escalate(current: str, candidate: str) -> str:
    return candidate if LADDER[candidate] > LADDER[current] else current


def evaluate(action_type: str, target: str, params: dict,
             mandate: dict, recalled: list[dict],
             spent_today: float = 0.0) -> tuple[str, list[str]]:
    decision, reasons = "allow", []
    amount = float(params.get("amount", 0) or 0)
    currency = params.get("currency", mandate.get("currency", "NGN"))

    if action_type in {"payment.pay_invoice", "payment.transfer", "payment.pay_bill"}:
        per_payment_cap = mandate.get("per_payment_cap")
        daily_cap = mandate.get("daily_cap")
        approval_threshold = mandate.get("approval_threshold")
        allowlist = mandate.get("counterparty_allowlist") or []
        denylist = mandate.get("counterparty_denylist") or []

        if target in denylist:
            decision = _escalate(decision, "block")
            reasons.append(f"Counterparty {target} is on the mandate denylist.")
        if allowlist and target not in allowlist:
            decision = _escalate(decision, "require_approval")
            reasons.append(f"Counterparty {target} is not on the mandate allowlist: "
                           "first payment needs human approval.")
        if per_payment_cap is not None and amount > float(per_payment_cap):
            decision = _escalate(decision, "block")
            reasons.append(f"Amount {amount:,.0f} {currency} exceeds the per-payment "
                           f"cap of {float(per_payment_cap):,.0f} {currency}.")
        if daily_cap is not None and spent_today + amount > float(daily_cap):
            decision = _escalate(decision, "block")
            reasons.append(f"Daily cap reached: {spent_today:,.0f} already spent, "
                           f"this payment takes the day over {float(daily_cap):,.0f} {currency}.")
        if approval_threshold is not None and amount > float(approval_threshold):
            decision = _escalate(decision, "require_approval")
            reasons.append(f"Amount {amount:,.0f} {currency} is above the approval "
                           f"threshold of {float(approval_threshold):,.0f} {currency}.")
        if params.get("account_changed") and not params.get("account_verified"):
            decision = _escalate(decision, "require_approval")
            reasons.append("Destination account changed since last payment and is "
                           "not verified: classic invoice-fraud pattern.")

    elif action_type == "payment.refund":
        if not params.get("original_receipt_id"):
            decision = _escalate(decision, "block")
            reasons.append("Refund without a reference to the original signed "
                           "receipt is blocked.")
        else:
            decision = _escalate(decision, "require_approval")
            reasons.append("Refunds always require human approval.")

    elif action_type == "data.share":
        scopes = mandate.get("data_share_scopes") or []
        scope = params.get("scope", "")
        if scope not in scopes:
            decision = _escalate(decision, "block")
            reasons.append(f"Data scope '{scope}' is not in the mandate's "
                           "permitted share scopes.")
        else:
            reasons.append(f"Data scope '{scope}' is permitted by the mandate.")

    elif action_type == "agent.delegate":
        if not params.get("grantee_did"):
            decision = _escalate(decision, "block")
            reasons.append("Delegation without a grantee DID is blocked.")
        else:
            decision = _escalate(decision, "require_approval")
            reasons.append("Delegating authority to another agent requires "
                           "human approval (mirrors T3 member delegation).")

    else:
        decision = _escalate(decision, "warn")
        reasons.append(f"Unknown action type '{action_type}': defaulting to warn.")

    if recalled:
        decision = "block"
        for r in recalled:
            reasons.append(
                f"Recalled failure {r['id']}: {r['summary']} - repeating a "
                "known mistake is blocked.")
    if not reasons:
        reasons.append("No policy rule triggered.")
    return decision, reasons
