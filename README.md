# Vesper on Terminal 3

Privacy-preserving guardrails for agents that handle private data. Built for the
Terminal 3 Build+Scale Agent Micro Grant (DoraHacks, closes 24 Dec 2026 15:59 UTC).

Vesper checks every consequential agent action against the agent's private
mandate and its failure history **before** execution, then issues an HMAC-signed
decision receipt bound to the agent's Terminal 3 DID (`did:t3n:...`). The
counterparty can verify what the agent decided; it never sees the mandate,
the caps, or the account details behind the decision.

The guardrail core comes from Vesper, an existing open-source project:
[github.com/Victork19/vesper](https://github.com/Victork19/vesper) and
[github.com/Victork19/vesper-mcp](https://github.com/Victork19/vesper-mcp).
This build adds the Terminal 3 layer: DID-bound identity, mandate hashing,
credit-metered guard checks, and a traction dashboard reporting unique DIDs
and credits consumed.

## How it works

1. **Onboard:** an organisation creates an agent on T3N (`createAgent`), funds
   it with credits, and registers its mandate with Vesper. The mandate is
   hashed; the hash, not the mandate, travels with receipts.
2. **Check:** before a state-changing action (pay an invoice, transfer, share
   data, delegate), the agent calls `check_action`. Vesper recalls recorded
   failures for that DID and action fingerprint, evaluates the mandate policy
   (per-payment and daily caps, counterparty allow/denylists, approval
   thresholds, changed-account fraud pattern, data-share scopes), and returns
   `allow`, `warn`, `require_approval`, or `block` with reasons.
3. **Receipt:** every check issues a signed receipt bound to the agent DID and
   mandate hash. Anyone with the receipt id can verify it.
4. **Learn:** outcomes are recorded after execution. A failure becomes
   persistent memory: the same action retried later is blocked, with the
   recalled failure cited in the receipt.
5. **Traction:** each guard check consumes one credit from the agent's
   balance, mirroring T3N's model where the agent's own credits pay for its
   calls. The dashboard reports unique DIDs, credits consumed, and decisions.

## Run it (zero spend)

Requires Python 3.10+. No third-party packages.

```bash
# tests (17 tests)
python -m unittest discover -s tests -v

# scripted demo: bill-pay agent, 10 steps from onboard to dashboard
python demo.py

# HTTP API + dashboard page
python -m vesper_t3.server 8770
# open http://127.0.0.1:8770
```

API:

| Endpoint | Body | Returns |
|---|---|---|
| `POST /api/onboard` | `{name, mandate}` | agent DID, mandate hash |
| `POST /api/check` | `{agent_did, action_type, target, params}` | decision, reasons, receipt id |
| `POST /api/outcome` | `{agent_did, action_type, target, params, outcome, summary}` | recorded failure id |
| `GET /api/receipt/<id>` | - | receipt + signature validity |
| `GET /api/dashboard` | - | unique DIDs, credits, decisions |

## Terminal 3 modes

- **Sandbox (default):** a local mirror of the T3N org, agent and credit
  flow so the demo and tests run anywhere with no account and no spend.
  Sandbox DIDs are clearly marked and are not real T3N identities.
- **Live:** set `VESPER_T3_MODE=live` and `T3N_API_KEY` (from the Terminal 3
  claim page: self-serve DID, API key and test credits) and the adapter
  shells out to the official `t3n` CLI from `@terminal3/t3n-sdk`
  (`org create`, `agent create`, `agent fund`, `invoke`) against the
  `T3N_ENV` network (`sandbox` testnet by default). The grant covers credits
  consumed during the program.

```bash
VESPER_T3_MODE=live T3N_ENV=sandbox T3N_API_KEY=<your key> python demo.py
```

Set `VESPER_SECRET` to a private value in any real deployment; receipts are
only as trustworthy as that secret.

## Layout

- `vesper_t3/did.py` - T3 DID validation and mandate hashing
- `vesper_t3/policy.py` - mandate policy engine (decision ladder)
- `vesper_t3/store.py` - failure memory, DID-bound receipts, traction counters
- `vesper_t3/t3_client.py` - Terminal 3 adapter (sandbox mirror + live CLI)
- `vesper_t3/guard.py` - the check-before-execute loop
- `vesper_t3/server.py` - HTTP API and dashboard page
- `demo.py` - merchant-settlement demo scenario
- `tests/` - 17 unit tests

## Author

Victor Uko, full-stack engineer, Owerri, Nigeria. Builder of DeptPay
([deptpay.futo.edu.ng](https://deptpay.futo.edu.ng), live dues portal at the
Federal University of Technology, Owerri) and Vesper. X: @_bigvik.
