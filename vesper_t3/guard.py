"""VesperGuard: the check-before-execute loop bound to Terminal 3 DIDs.

Flow for every consequential agent action:
  1. recall failures for this agent DID + action fingerprint
  2. evaluate the mandate policy (caps, allowlists, approval thresholds)
  3. issue an HMAC-signed receipt bound to the agent DID and mandate hash
  4. only ``allow``/``warn`` decisions may proceed to execution; the outcome
     is recorded afterwards so failures become memory that blocks repeats.
"""
from __future__ import annotations

from .did import mandate_hash, normalise_did
from .policy import evaluate
from .store import Store
from .t3_client import get_client


class VesperGuard:
    def __init__(self, store: Store | None = None, t3_mode: str | None = None):
        self.store = store or Store()
        self.t3 = get_client(t3_mode)

    # -- onboarding -----------------------------------------------------------
    def onboard_agent(self, name: str, mandate: dict,
                      org_name: str = "Vesper Guard Org",
                      fund_credits: int = 25) -> dict:
        """Create org + agent on T3N (or sandbox mirror) and register the mandate."""
        org = self.t3.create_organisation(org_name)
        org_did = org.get("organisationDid") or org.get("organisation_did")
        agent = self.t3.create_agent(org_did, name)
        agent_did = normalise_did(agent.get("agentDid") or agent.get("agent_did"))
        self.t3.fund_agent(agent_did, fund_credits)
        mhash = mandate_hash(mandate)
        self.store.register_agent(agent_did, name, mandate, mhash)
        return {"agent_did": agent_did, "org_did": org_did,
                "mandate_hash": mhash, "mode": self.t3.mode}

    def register_existing_agent(self, agent_did: str, name: str,
                                mandate: dict) -> dict:
        agent_did = normalise_did(agent_did)
        mhash = mandate_hash(mandate)
        self.store.register_agent(agent_did, name, mandate, mhash)
        return {"agent_did": agent_did, "mandate_hash": mhash}

    # -- the guard loop ---------------------------------------------------------
    def check_action(self, agent_did: str, action_type: str, target: str,
                     params: dict | None = None) -> dict:
        agent_did = normalise_did(agent_did)
        agent = self.store.get_agent(agent_did)
        if not agent:
            return {"decision": "block",
                    "reasons": ["Unknown agent DID: register the agent and its "
                                "mandate before guarded execution."],
                    "receipt_id": None}
        params = params or {}
        recalled = self.store.recall(agent_did, action_type, target, params)
        spent = self.store.spent_today(agent_did)
        decision, reasons = evaluate(action_type, target, params,
                                     agent["mandate"], recalled, spent)
        receipt = self.store.issue_receipt(
            agent_did, agent["mandate_hash"], action_type, target, params,
            decision, reasons, recalled)
        return {"decision": decision, "reasons": reasons,
                "recalled_failures": recalled, "receipt_id": receipt["id"],
                "agent_did": agent_did, "mandate_hash": agent["mandate_hash"],
                "signature": receipt["signature"]}

    def record_outcome(self, agent_did: str, action_type: str, target: str,
                       params: dict, outcome: str, summary: str,
                       severity: str = "high") -> dict:
        agent_did = normalise_did(agent_did)
        if outcome == "failure":
            row = self.store.record_failure(agent_did, action_type, target,
                                            params, summary, severity)
            return {"recorded": True, "failure_id": row["id"],
                    "fingerprint": row["fingerprint"]}
        return {"recorded": True, "failure_id": None,
                "note": "Success noted; no failure memory written."}

    def verify_receipt(self, receipt_id: str) -> dict:
        return self.store.verify_receipt(receipt_id)

    def dashboard(self) -> dict:
        data = self.store.dashboard()
        data["mode"] = self.t3.mode
        return data
