"""Persistent failure memory + DID-bound signed receipts (SQLite, stdlib only).

Receipts bind: agent DID, mandate hash, action fingerprint, decision, reasons
and recalled failure ids. Private inputs (amounts are recorded for the owner's
dashboard; account numbers and mandate contents never enter the receipt) stay
on the owner's side. A verifier needs only the receipt id.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import sqlite3
import time
import uuid

SECRET = os.environ.get("VESPER_SECRET", "vesper-dev-secret-change-me").encode()

# Credits charged per guarded check in the traction model. On T3N the agent's
# own credit balance pays for its contract calls; the dashboard reports the
# same counter the T3N credit ledger would show.
CREDITS_PER_CHECK = 1


def fingerprint(action_type: str, target: str, params: dict) -> str:
    keys = sorted(k for k in params.keys() if k not in {"amount"})
    material = json.dumps(
        {"type": action_type, "target": target, "keys": keys,
         "amount_band": _amount_band(float(params.get("amount", 0) or 0))},
        sort_keys=True)
    return hashlib.sha256(material.encode()).hexdigest()[:24]


def _amount_band(amount: float) -> str:
    if amount <= 0:
        return "none"
    if amount < 10_000:
        return "small"
    if amount < 100_000:
        return "medium"
    if amount < 1_000_000:
        return "large"
    return "xlarge"


def sign(payload: dict) -> str:
    body = json.dumps(payload, sort_keys=True).encode()
    return hmac.new(SECRET, body, hashlib.sha256).hexdigest()


class Store:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(
            """
            CREATE TABLE IF NOT EXISTS agents (
                did TEXT PRIMARY KEY, name TEXT, mandate TEXT,
                mandate_hash TEXT, created_at REAL
            );
            CREATE TABLE IF NOT EXISTS failures (
                id TEXT PRIMARY KEY, agent_did TEXT, fingerprint TEXT,
                action_type TEXT, target TEXT, summary TEXT, severity TEXT,
                created_at REAL
            );
            CREATE TABLE IF NOT EXISTS receipts (
                id TEXT PRIMARY KEY, agent_did TEXT, mandate_hash TEXT,
                fingerprint TEXT, action_type TEXT, target TEXT,
                decision TEXT, reasons TEXT, recalled TEXT, amount REAL,
                signature TEXT, created_at REAL
            );
            CREATE TABLE IF NOT EXISTS usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT, agent_did TEXT,
                event TEXT, credits INTEGER, created_at REAL
            );
            """
        )

    # -- agents ---------------------------------------------------------------
    def register_agent(self, did: str, name: str, mandate: dict, mhash: str) -> dict:
        self.db.execute(
            "INSERT OR REPLACE INTO agents VALUES (?,?,?,?,?)",
            (did, name, json.dumps(mandate), mhash, time.time()))
        self.db.commit()
        return {"did": did, "name": name, "mandate_hash": mhash}

    def get_agent(self, did: str) -> dict | None:
        row = self.db.execute("SELECT * FROM agents WHERE did=?", (did,)).fetchone()
        if not row:
            return None
        agent = dict(row)
        agent["mandate"] = json.loads(agent["mandate"])
        return agent

    # -- failures -------------------------------------------------------------
    def record_failure(self, agent_did: str, action_type: str, target: str,
                       params: dict, summary: str, severity: str = "high") -> dict:
        fp = fingerprint(action_type, target, params)
        row = {"id": uuid.uuid4().hex[:12], "agent_did": agent_did,
               "fingerprint": fp, "action_type": action_type, "target": target,
               "summary": summary, "severity": severity, "created_at": time.time()}
        self.db.execute(
            "INSERT INTO failures VALUES (:id,:agent_did,:fingerprint,:action_type,"
            ":target,:summary,:severity,:created_at)", row)
        self.db.commit()
        return row

    def recall(self, agent_did: str, action_type: str, target: str,
               params: dict) -> list[dict]:
        fp = fingerprint(action_type, target, params)
        rows = self.db.execute(
            "SELECT * FROM failures WHERE agent_did=? AND "
            "(fingerprint=? OR (action_type=? AND target=?)) ORDER BY created_at DESC",
            (agent_did, fp, action_type, target)).fetchall()
        return [dict(r) for r in rows]

    # -- receipts -------------------------------------------------------------
    def issue_receipt(self, agent_did: str, mhash: str, action_type: str,
                      target: str, params: dict, decision: str,
                      reasons: list[str], recalled: list[dict]) -> dict:
        fp = fingerprint(action_type, target, params)
        payload = {"agent_did": agent_did, "mandate_hash": mhash,
                   "fingerprint": fp, "action_type": action_type,
                   "target": target, "decision": decision, "reasons": reasons,
                   "recalled_failure_ids": [r["id"] for r in recalled]}
        receipt = {"id": uuid.uuid4().hex[:12], **payload,
                   "signature": sign(payload), "created_at": time.time()}
        self.db.execute(
            "INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (receipt["id"], agent_did, mhash, fp, action_type, target,
             decision, json.dumps(reasons),
             json.dumps(payload["recalled_failure_ids"]),
             float(params.get("amount", 0) or 0), receipt["signature"],
             receipt["created_at"]))
        self.db.execute(
            "INSERT INTO usage (agent_did, event, credits, created_at) VALUES (?,?,?,?)",
            (agent_did, "guard_check", CREDITS_PER_CHECK, time.time()))
        self.db.commit()
        return receipt

    def verify_receipt(self, receipt_id: str) -> dict:
        row = self.db.execute("SELECT * FROM receipts WHERE id=?",
                              (receipt_id,)).fetchone()
        if not row:
            return {"found": False}
        payload = {"agent_did": row["agent_did"],
                   "mandate_hash": row["mandate_hash"],
                   "fingerprint": row["fingerprint"],
                   "action_type": row["action_type"], "target": row["target"],
                   "decision": row["decision"], "reasons": json.loads(row["reasons"]),
                   "recalled_failure_ids": json.loads(row["recalled"])}
        return {"found": True,
                "valid": hmac.compare_digest(sign(payload), row["signature"]),
                "receipt": dict(row)}

    # -- traction -------------------------------------------------------------
    def spent_today(self, agent_did: str) -> float:
        start = time.time() - (time.time() % 86400)
        row = self.db.execute(
            "SELECT COALESCE(SUM(amount),0) AS s FROM receipts WHERE agent_did=? "
            "AND decision IN ('allow','warn') AND created_at>=?",
            (agent_did, start)).fetchone()
        return float(row["s"])

    def dashboard(self) -> dict:
        agents = self.db.execute("SELECT COUNT(*) c FROM agents").fetchone()["c"]
        checks = self.db.execute("SELECT COUNT(*) c FROM receipts").fetchone()["c"]
        credits = self.db.execute(
            "SELECT COALESCE(SUM(credits),0) s FROM usage").fetchone()["s"]
        by_decision = {r["decision"]: r["c"] for r in self.db.execute(
            "SELECT decision, COUNT(*) c FROM receipts GROUP BY decision")}
        per_agent = [dict(r) for r in self.db.execute(
            "SELECT a.did, a.name, COUNT(r.id) AS checks, "
            "COALESCE(SUM(u.credits),0) AS credits FROM agents a "
            "LEFT JOIN receipts r ON r.agent_did=a.did "
            "LEFT JOIN usage u ON u.agent_did=a.did GROUP BY a.did")]
        return {"unique_dids": agents, "guard_checks": checks,
                "credits_consumed": credits, "decisions": by_decision,
                "agents": per_agent}
