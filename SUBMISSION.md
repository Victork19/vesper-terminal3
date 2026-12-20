# DoraHacks submission: Terminal 3 Build+Scale Agent Micro Grant

Paste-ready text for https://dorahacks.io/hackathon/t3-build-scale-grant
Deadline: 24 Dec 2026, 15:59 UTC. Scoring: Traction 80% (credits consumed
across unique DIDs + user dashboard), Visibility 20% (social engagement,
tag @terminal3io).

---

## Project name

Vesper on Terminal 3: privacy-preserving guardrails for agents that handle private data

## One-liner

An agent should prove it acted inside its mandate without exposing the
mandate. Vesper checks every consequential action against policy and failure
history before execution, and binds the signed decision receipt to the
agent's Terminal 3 DID.

## Problem

Agents are being given payment rails and private data now, while oversight
lags. An agent that pays the wrong invoice, repeats a failed payment, or
shares data outside its permitted scope creates losses that are hard to
reverse and hard to audit. The usual fix, a human reviewing everything,
kills the point of the agent. And the naive fix, logging everything
publicly, exposes exactly the private data (spending limits, account
details, counterparty lists) that Terminal 3 exists to protect.

## Solution

Vesper is an open-source decision-safety layer for autonomous agents
(github.com/Victork19/vesper, github.com/Victork19/vesper-mcp). This build
integrates it with the Terminal 3 Developer Platform:

1. Each agent carries a Terminal 3 DID (`did:t3n:...`), created and funded
   through its organisation, and a private mandate: per-payment and daily
   caps, counterparty allow/denylists, approval thresholds, permitted
   data-share scopes.
2. Before any state-changing action, the agent calls the guard. The guard
   recalls recorded failures for that DID and action fingerprint, evaluates
   the mandate, and returns allow, warn, require_approval, or block with
   reasons. Changed destination accounts, over-cap payments, denylisted
   counterparties and out-of-scope data shares are caught here.
3. Every check issues an HMAC-signed receipt bound to the agent DID and the
   mandate hash. A counterparty or auditor can verify the decision without
   seeing the mandate or the private inputs.
4. Outcomes are recorded after execution. A failure becomes persistent
   memory: the same action retried later is blocked, with the recalled
   failure cited. Agents stop repeating known mistakes.
5. Each guard check consumes credits from the agent's own balance, mirroring
   T3N's model. The public dashboard reports unique DIDs, credits consumed,
   and decisions by type.

Use case: a merchant-settlement agent paying supplier invoices (patterns
from DeptPay, my live payments portal at deptpay.futo.edu.ng). It pays
inside mandate without exposing account details or limits, escalates large
or suspicious payments to a human, and produces a receipt trail finance
teams can audit.

## How Terminal 3 is used

- Agent identity: organisation-owned agents with `did:t3n` DIDs via the T3N
  SDK/CLI flow (`org create`, `agent create`, `agent fund`, `invoke`).
- Credits: the agent's own credit balance pays for its guarded calls;
  traction is measured as credits consumed across unique DIDs.
- Privacy: mandates, failure history and private inputs stay on the
  owner's side of the T3 integration; only the mandate hash and the signed
  receipt are shareable. Member-delegation style scoping is mirrored in
  the policy: data-share scopes and agent-to-agent delegation are explicit
  mandate grants, never defaults.
- The repo ships a sandbox mirror of the T3N flow (clearly marked, for
  demos and tests) and a live adapter that drives the official `t3n` CLI
  with `T3N_API_KEY` against the test network.

## What exists today (honest status, 20 Dec 2026)

- Working code with 17 passing unit tests: DID validation, mandate policy
  engine, failure memory, DID-bound receipts with tamper detection,
  traction dashboard, HTTP API.
- A scripted demo (merchant settlement, 10 steps) and a dashboard page
  reporting unique DIDs, credits and decisions.
- The underlying Vesper core is an existing open-source build with its own
  test suite and a Base-anchored receipt demo.
- Not yet done: live T3N testnet run with real DIDs and a public demo URL.
  That is day 1 of the traction plan below, and this submission will be
  updated with the live links before the deadline. No users or metrics are
  claimed beyond what the dashboard shows.

## Traction plan, 21 to 24 Dec

- **21 Dec:** claim T3N DID, API key and test credits; run the live
  adapter on testnet; deploy the dashboard publicly; record the 2-minute
  demo video; post the launch thread on X tagging @terminal3io; join the
  Developer TG group (@terminal3developer) and introduce the build.
- **22 Dec:** onboard the first external agent builders (MCP/agent
  developer communities, my existing outreach list of agent-infra teams):
  each gets a DID, a mandate template, and the check endpoint. Post a
  build-in-public update with dashboard numbers.
- **23 Dec:** second onboarding wave (Nigerian developer community,
  payments builders); publish the failure-memory explainer post; share
  receipts-verification walkthrough. Daily X update tagging @terminal3io.
- **24 Dec (before 15:59 UTC):** final dashboard screenshot and numbers
  into the submission, closing X post, submit.

Target: every onboarded builder is a unique DID consuming real credits on
guard checks; the dashboard is the proof, updated daily. I would rather
report small true numbers than large invented ones.

## Links

- This build: [VICTOR TO CONFIRM: public repo URL after pushing this folder]
- Vesper core: https://github.com/Victork19/vesper
- Vesper MCP: https://github.com/Victork19/vesper-mcp
- Demo video: [VICTOR TO CONFIRM: 2-minute demo video URL]
- Dashboard: [VICTOR TO CONFIRM: public dashboard URL]
- X thread: [VICTOR TO CONFIRM: launch thread URL]

## Builder

Victor Uko, full-stack engineer, Owerri, Nigeria. Six years of production
software; built DeptPay (live at deptpay.futo.edu.ng) and Vesper. X: @_bigvik.
