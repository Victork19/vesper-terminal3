"""Terminal 3 (T3N) client adapter.

Two modes:

- ``sandbox`` (default): a local stand-in that mirrors the T3N shapes Vesper
  depends on (organisation -> agent DID -> funded credits -> invoke). It lets
  the demo and tests run with zero spend and no account. DIDs minted here are
  marked ``sandbox`` and are NOT real T3N identities; the submission says so.

- ``live``: shells out to the official ``t3n`` CLI shipped with
  ``@terminal3/t3n-sdk`` (``npx -p @terminal3/t3n-sdk t3n ...``) using
  ``T3N_API_KEY`` from the environment, obtained from the Terminal 3 claim
  page (self-serve DID + API key + test credits). Set ``T3N_ENV=sandbox`` for
  the test network or ``production`` for mainnet. The grant covers credits
  consumed during the program, so live mode stays zero-spend for Victor.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess


class SandboxT3Client:
    """Local mirror of the T3N org/agent/credit flow for demos and tests."""

    mode = "sandbox"

    def __init__(self):
        self._orgs: dict[str, dict] = {}
        self._agents: dict[str, dict] = {}
        self._seq = 0

    def _mint_did(self, seed: str) -> str:
        self._seq += 1
        digest = hashlib.sha256(f"sandbox:{seed}:{self._seq}".encode()).hexdigest()
        return f"did:t3n:{digest[:40]}"

    def create_organisation(self, name: str) -> dict:
        did = self._mint_did(f"org:{name}")
        self._orgs[did] = {"name": name, "credits": 0}
        return {"organisationDid": did, "sandbox": True}

    def create_agent(self, org_did: str, name: str) -> dict:
        if org_did not in self._orgs:
            raise ValueError(f"Unknown organisation DID {org_did}")
        did = self._mint_did(f"agent:{name}")
        self._agents[did] = {"name": name, "org": org_did, "credits": 0}
        return {"agentDid": did, "sandbox": True}

    def fund_agent(self, agent_did: str, credits: int) -> dict:
        self._agents[agent_did]["credits"] += credits
        return {"agentDid": agent_did, "credits": self._agents[agent_did]["credits"]}

    def invoke(self, agent_did: str, function: str, args: dict) -> dict:
        agent = self._agents[agent_did]
        if agent["credits"] <= 0:
            raise RuntimeError("Agent has no credits: fund it before invoking.")
        agent["credits"] -= 1
        return {"ok": True, "function": function, "args": args,
                "credits_remaining": agent["credits"], "sandbox": True}


class LiveT3Client:
    """Real T3N access through the official t3n CLI."""

    mode = "live"

    def __init__(self):
        self.api_key = os.environ.get("T3N_API_KEY", "")
        self.env = os.environ.get("T3N_ENV", "sandbox")
        if not self.api_key:
            raise RuntimeError(
                "T3N_API_KEY is not set. Get a DID, API key and test credits "
                "from the Terminal 3 claim page (self-serve, no approval), "
                "then export T3N_API_KEY and re-run with VESPER_T3_MODE=live.")

    def _run(self, *args: str) -> dict:
        cmd = ["npx", "-p", "@terminal3/t3n-sdk", "t3n", *args,
               "--env", self.env, "--json"]
        env = {**os.environ, "T3N_API_KEY": self.api_key}
        out = subprocess.run(cmd, capture_output=True, text=True, env=env,
                             timeout=120)
        if out.returncode != 0:
            raise RuntimeError(f"t3n CLI failed: {(out.stdout + out.stderr)[:400]}")
        return json.loads(out.stdout)

    def create_organisation(self, name: str) -> dict:
        return self._run("org", "create", "--name", name)

    def create_agent(self, org_did: str, name: str) -> dict:
        return self._run("agent", "create", "--org", org_did, "--name", name)

    def fund_agent(self, agent_did: str, credits: int) -> dict:
        return self._run("agent", "fund", "--agent", agent_did,
                         "--credits", str(credits))

    def invoke(self, agent_did: str, function: str, args: dict) -> dict:
        return self._run("invoke", "--agent", agent_did, "--function", function,
                         "--args", json.dumps(args))


def get_client(mode: str | None = None):
    mode = (mode or os.environ.get("VESPER_T3_MODE", "sandbox")).lower()
    return LiveT3Client() if mode == "live" else SandboxT3Client()
