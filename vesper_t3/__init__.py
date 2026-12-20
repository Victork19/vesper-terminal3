"""Vesper on Terminal 3: DID-bound guardrails for agents that handle private data.

Every consequential agent action is checked against the agent's mandate and
its failure history before execution. The decision receipt is HMAC-signed and
bound to the agent's Terminal 3 DID (did:t3n:...), so a third party can verify
what the agent decided without seeing the private inputs behind the decision.
"""
__version__ = "0.1.0"
