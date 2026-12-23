# ECO-R005 – Voluntary participation in redistribution and one-year donations

**23 December 2026 · PROPOSED · UCSN Wallet and Coin** · [Magyar](../hu/2026-12-23_onkentes_jutalekfelajanlas.md) · [Research log](../README.md)

## Problem and decision status

How can participants regularly support aid organisations and miners maintaining the network from their own share of the community levy? One option is to transfer funds manually after each credit. A standing instruction in the Wallet would let participants provide recurring support without initiating a separate transfer every cycle.

These rules describe the proposal as clarified on 24 December 2026. The current prototype is unchanged. Participation and the amount due in a particular cycle are separate questions.

## Participation and community review

| Wallet status | How it arises | Effect on redistribution |
|---|---|---|
| Neutral | Every wallet starts in this state. | The wallet receives no redistribution without a declaration. |
| Participating | The owner publishes the participation declaration on the public ledger with the wallet’s digital signature. | Publication enrols the wallet in redistribution. Donations are optional. |
| Excluded | The community reviews suspected fraud and votes to exclude the wallet. | The wallet leaves redistribution. The owner retains control of the existing balance and can still send and receive payments. |

Suspicion can trigger a review. Exclusion requires a community decision. The public record would include the wallet identifier, declaration version, publication time and digital signature.

## One-year donation instructions in the Wallet

**24 December 2026 · Sprint requirements** · [S05 – recording and lookup](../../docs/prototype/SPRINTS.en.md#eco-r005-records) · [S08 – veto and settlement](../../docs/prototype/SPRINTS.en.md#eco-r005-settlement) · [Wallet W05.4–6](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/en/01_IDEA_REGISTER.md#w05-4)

Participants may donate **25%, 50%, 75% or 100%** of their community levy redistribution for one year. Donations are voluntary. Without an instruction the participant retains the entire amount. These four choices replace the previous free-form percentage in this sprint.

| Choice | Owner’s wallet | All beneficiaries combined |
|---|---:|---:|
| No donation | 100% | 0% |
| One quarter | 75% | 25% |
| Half | 50% | 50% |
| Three quarters | 25% | 75% |
| Full donation | 0% | 100% |

Eligible recipients include one or more **community-verified aid organisations** and **miners maintaining the network**. All recipients together share the chosen amount. Track support for miners separately from base rewards, operating fees and the protocol’s miner share.

The system applies the instruction automatically to the actual entitlement for each applicable cycle. Existing balances remain untouched. No further transfers start under an expired instruction. Participation continues independently.

Owners may opt into a public name on the donation separately. Consent on the declaration does not carry over. Omit the name by default and include it in signed public data only with explicit approval.

## Behavioural alerts and community veto

The algorithm may flag repeated ledger patterns. The community reviews the explanation, verifiable events and the target’s response. An alert has no voting weight and cannot automatically exclude anyone.

The Wallet displays counts and percentages for both sides using valid ballots. Negative votes support exclusion and positive votes support continued participation. At a valid close, **more negative than positive votes** results in a community veto and exclusion from redistribution. A tie, positive majority or no valid votes leaves participation unchanged.

## Optional publication of the owner’s name

Under [Wallet requirement W05.4](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/en/01_IDEA_REGISTER.md#w05-4), owners may include their name alongside the wallet identifier on the declaration. The default omits the name. Publishing it requires separate approval before signing. Publication links the name to the wallet identifier and may leave a permanent record on the ledger. A self-declared name does not prove identity or affect eligibility or the amount distributed.

<a id="eco-r005-declaration"></a>
## Draft community participation declaration

> By publishing this declaration, I voluntarily join the UCSN community redistribution programme. I undertake to refrain from abusing it.
>
> I may donate 25, 50, 75 or 100 percent of my community redistribution for one year to verified aid organisations of my choice, miners maintaining the network, or both. I may make the donation separately with or without my name.
>
> I consent to the public recording of this declaration with my wallet’s digital signature. My name may be published alongside my wallet identifier only with my separate approval. I accept that, in the event of suspected fraud, the community may review my participation and my wallet will be excluded from redistribution if more valid votes favour exclusion than continued participation at the close of voting.

## Open questions

- When does the year start and how should a settlement cycle spanning expiry be handled?
- The earlier draft allowed changes and revocation at any time for future settlements. How should those options work during the year, and how can the instruction be renewed?
- Which donation details beyond an optional name are public? What happens if a recipient loses verified status?
- Who may vote, when can a case close, is a quorum required, and how are response and review rights protected? The strict negative majority rule is settled.
- How are eligible miners verified, how is the donated share allocated among them, and how should fractional atoms be handled?
- When does exclusion take effect, how does it affect pending settlements and donations, and under what conditions can participation resume?

## Comparison with the first study

The following sections refer to the [UCSN philosophy study](../../docs/en/01_PHILOSOPHY.md).

| Section | Relationship | Rationale |
|---|---|---|
| I. 6. Moral freedom | Preserve | Participants may keep their full share. Donation size confers no rank. |
| III. 17. Fee-free community redistribution | Reconcile | The treatment of the donation within redistribution requires clarification. |
| IV. 19–20. Freely chosen aid and verification | Extend | The community can verify organisations while owners choose recipients. |
| IV. 22. Transparent aid | Extend | Verifiable credits to an organisation leave donor privacy to be addressed separately. |
| V. 25–27. Self-determination and automation | Preserve | Owners decide whether to donate. Exclusion gives the community no control over wallet funds. |
