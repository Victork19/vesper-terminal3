"""Terminal 3 DID handling.

Terminal 3 identities are DIDs of the form ``did:t3n:<hex>`` (tenant, organisation
and agent DIDs are all read back from the authenticated T3N session or returned by
``createAgent``; they are never constructed by the developer). This module only
validates and normalises DID strings handed to Vesper by the T3 layer, and binds
them into receipt payloads.
"""
from __future__ import annotations

import hashlib
import re

_DID_RE = re.compile(r"^did:t3n:[0-9a-fA-F]{8,128}$")


def is_valid_did(did: str) -> bool:
    return isinstance(did, str) and bool(_DID_RE.match(did.strip()))


def normalise_did(did: str) -> str:
    if not is_valid_did(did):
        raise ValueError(
            f"Not a Terminal 3 DID: {did!r}. Expected did:t3n:<hex>, "
            "read back from the T3N session or createAgent().")
    return did.strip().lower()


def mandate_hash(mandate: dict) -> str:
    """Stable hash of an agent's mandate, embedded in receipts so a verifier can
    confirm which mandate version authorised a decision without seeing its
    private contents (caps, allowlists, account references)."""
    import json
    body = json.dumps(mandate, sort_keys=True).encode()
    return hashlib.sha256(body).hexdigest()[:32]
