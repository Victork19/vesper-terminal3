# X posts for the visibility score (20%)

Victor posts these from @_bigvik in his own voice; edit freely. Tag
@terminal3io in every post. Replace bracketed links after the live run.
No em dashes. Numbers must match the dashboard at posting time; do not
post counts that are not on the dashboard.

## 21 Dec: launch thread

1/ Agents are getting payment rails and private data. Oversight has not
caught up.

I built Vesper on Terminal 3: before an agent pays an invoice or shares
data, it checks the action against its private mandate and its failure
history. The decision receipt is signed and bound to the agent's
@terminal3io DID.

2/ The mandate stays private. Caps, allowlists, account details: the
counterparty never sees them. It sees a receipt it can verify: this agent,
this mandate hash, this decision, these reasons.

3/ Failure memory is the part I care about most. When a payment fails
(goods never delivered, wrong account), the agent records it. Try the
same action again and the guard blocks it, citing the failure. Agents
that repeat known mistakes are a design flaw, not bad luck.

4/ Live demo and dashboard: [dashboard URL]. Repo: [repo URL].
Building in public until the 24 Dec deadline for the Terminal 3
Build+Scale micro grant. If you build agents that touch money or private
data, I will onboard you this week: a DID, a mandate template, and the
check endpoint.

## 22 Dec: update

Day 2 of Vesper on @terminal3io. [N] agent DIDs onboarded, [N] guard
checks run, [N] credits consumed. Dashboard: [URL].

Today's lesson from the failure-memory tests: [one real observation from
the day's runs]. Receipts verify, repeats block. That is the whole
product in one sentence.

## 23 Dec: explainer

How do you audit an agent without exposing its private data?

1. The agent checks each action against its mandate before executing.
2. The decision becomes a signed receipt bound to its DID.
3. Anyone can verify the receipt. Nobody sees the mandate.

That is Vesper on @terminal3io. Demo: [video URL].

## 24 Dec: closing (before 15:59 UTC)

Final numbers for the Terminal 3 Build+Scale micro grant: [N] unique
DIDs, [N] credits consumed, [N] decisions (allow [N], approval [N],
block [N]). Dashboard: [URL]. Submission: [DoraHacks URL].

Thanks to everyone who onboarded an agent this week. The guard stays
open source either way. @terminal3io
