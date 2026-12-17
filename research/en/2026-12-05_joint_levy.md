# ECO-R004 – Jointly funded community levy

[Fee options](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m01-fee) · [Eligibility independent of wealth](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m05-eligibility) · [Levies, activity issuance and season boundary](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)

Date: 2026-12-05. Status: PARTIAL – recipient-share deduction and fixed 50/50 split approved (2026-12-17); full network integration not approved.

## Proposal
Sender and recipient may voluntarily share the community levy, each separately authorizing their own contribution. Neither obtains control of the other's assets. The M01 baseline remains unchanged.

## Theoretical mathematics
T is the intended gross transfer, r the selected levy rate, U the operating fee, p the sender's share (between 0 and 1). J=T*r; sender share p*J, recipient share (1-p)*J. Example: T=10000, r=0.005, p=0.5: 25+25=50 UCSN reaches the buffer. Sender debit 10025+U; recipient net balance change 9975 UCSN. The sender pays the operating fee in this example. Sharing does not reduce the buffer contribution. This is illustrative accounting, not a finalized rule.

## 2026-12-17 – Project owner decision: recipient-share deduction (ACCEPTED)
The recipient's voluntarily accepted share of the joint community levy may be deducted from the incoming transfer; no separate pre-existing recipient balance is required for that share. The incoming amount and recipient share are distinct accounting components: net credit is the incoming amount less the accepted recipient contribution. Both parties must separately approve beforehand. This decision covers this funding method only; it does not fix the ratio, levy rate, U payer, rounding, M02–M05 consequences or full network integration. The M01 baseline remains unchanged. [Economic consensus](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#eco-r004-recipient-deduction).

## 2026-12-17 – Project owner decision: fixed 50/50 split (ACCEPTED)
The joint community levy has a fixed 50% sender / 50% recipient split (p=0.5). The parties cannot select another ratio in the joint-payment mode; both approve their respective shares beforehand. The recipient's share may be deducted from the incoming transfer. The earlier variable-p formula is a historical research generalization; subsequent Q69 execution trials use a fixed split. Odd-atom remainder handling, levy rate, U and M02–M05 remain open. Standard M01 is unchanged. [Accepted decision](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#eco-r004-fixed-half).

## Implementation candidate
Wallet-based joint transaction proposal, fixed 50/50 split, both signatures; native multi-signature or equivalent atomic settlement to be researched. Bilateral consent grants no external spending authority. Wallet UI alone may not suffice: protocol support depends on technology. Smart contracts are not a prerequisite.

## Open questions
Discount eligibility consequences and reference turnover for both parties, the precise offer gross/net amount and reference-turnover basis (recipient deduction is already approved), rounding, expiry, cancellation, operating fee allocation and atomic execution. Standard M01 and G04 remain unchanged pending a separate integration decision.

## First study reconciliation
Sections 3 equality, 5 cooperation, 6 moral freedom: preserve and potentially extend. Sections 12–14 levy and buffer: preserve, extend payment method only. Sections 25–27 owner control and exclusion of external control: preserve; reconcile bilateral-signature protocol. Integration requires a later separate decision.
