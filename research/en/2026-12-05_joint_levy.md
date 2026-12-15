# ECO-R004 – Jointly funded community levy

[Fee options](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m01-fee) · [Eligibility independent of wealth](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m05-eligibility) · [Levies, activity issuance and season boundary](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)

Date: 2026-12-05. Status: PROPOSED – deferred for theoretical research; integration not approved.

## Proposal
Sender and recipient may voluntarily share the community levy, each separately authorizing their own contribution. Neither obtains control of the other's assets. The M01 baseline remains unchanged.

## Theoretical mathematics
T is the intended gross transfer, r the selected levy rate, U the operating fee, p the sender's share (between 0 and 1). J=T*r; sender share p*J, recipient share (1-p)*J. Example: T=10000, r=0.005, p=0.5: 25+25=50 UCSN reaches the buffer. Sender debit 10025+U; recipient net balance change 9975 UCSN. The sender pays the operating fee in this example. Sharing does not reduce the buffer contribution. This is illustrative accounting, not a finalized rule.

## Implementation candidate
Wallet-based joint transaction proposal, chosen split, both signatures; native multi-signature or equivalent atomic settlement to be researched. Bilateral consent grants no external spending authority. Wallet UI alone may not suffice: protocol support depends on technology. Smart contracts are not a prerequisite.

## Open questions
Discount eligibility consequences and reference turnover for both parties, net/gross accounting, rounding, expiry, cancellation, operating fee allocation and atomic execution. Standard M01 and G04 remain unchanged pending a separate integration decision.

## First study reconciliation
Sections 3 equality, 5 cooperation, 6 moral freedom: preserve and potentially extend. Sections 12–14 levy and buffer: preserve, extend payment method only. Sections 25–27 owner control and exclusion of external control: preserve; reconcile bilateral-signature protocol. Integration requires a later separate decision.
