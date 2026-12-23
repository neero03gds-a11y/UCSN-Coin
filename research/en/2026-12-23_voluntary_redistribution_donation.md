# ECO-R005 – Voluntary participation in redistribution and one-year donations

**23 December 2026 · PROPOSED · UCSN Wallet and Coin** · [Magyar](../hu/2026-12-23_onkentes_jutalekfelajanlas.md) · [Research log](../README.md)

## Problem and decision status

How can participants regularly support an aid organisation of their choice from their own share of the community levy? One option is to transfer funds manually after each credit. A standing instruction in the Wallet would let participants provide recurring support without initiating a separate transfer every cycle.

These rules describe the proposal as clarified on 23 December 2026. The current prototype is unchanged. Participation and the amount due in a particular cycle are separate questions.

## Participation and community review

| Wallet status | How it arises | Effect on redistribution |
|---|---|---|
| Neutral | Every wallet starts in this state. | The wallet receives no redistribution without a declaration. |
| Participating | The owner publishes the participation declaration on the public ledger with the wallet’s digital signature. | Publication enrols the wallet in redistribution. Donations are optional. |
| Excluded | The community reviews suspected fraud and votes to exclude the wallet. | The wallet leaves redistribution. The owner retains control of the existing balance and can still send and receive payments. |

Suspicion can trigger a review. Exclusion requires a community decision. The public record would include the wallet identifier, declaration version, publication time and digital signature.

## One-year donation instructions in the Wallet

Participants may donate part or all of their share of community levy redistribution to one or more aid organisations verified by the community. The Wallet lets them choose the recipients and proportions.

**Each donation instruction lasts one year.** While it is valid, the system automatically splits the amount due each settlement cycle. The existing balance remains untouched. Transfers under that instruction end when it expires. Expiry alone does not affect the wallet’s participation.

| Example | Owner’s wallet | Aid organisations combined |
|---|---:|---:|
| Keep the full amount | 100% | 0% |
| Partial donation | 75% | 25% |
| Equal split | 50% | 50% |
| Donate the full amount | 0% | 100% |

These percentages are examples. Participants could choose a custom split. Credits to aid organisations would be verifiable on the ledger.

## Optional publication of the owner’s name

Under [Wallet requirement W05.4](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/66776936414e65f8efb6cadf1f89c8a7f520ba07/docs/en/01_IDEA_REGISTER.md#w05-4), owners may include their name alongside the wallet identifier on the declaration. The default omits the name. Publishing it requires separate approval before signing. Publication links the name to the wallet identifier and may leave a permanent record on the ledger. A self-declared name does not prove identity or affect eligibility or the amount distributed.

## Draft community participation declaration

> By publishing this declaration, I voluntarily join the UCSN community redistribution programme. I undertake to refrain from abusing it.
>
> I may direct part or all of my share of the community levy to verified aid organisations of my choice for one year.
>
> I consent to the public recording of this declaration with my wallet’s digital signature. My name may be published alongside my wallet identifier only with my separate approval. I accept that, in the event of suspected fraud, the community may review my participation and vote to exclude my wallet from redistribution.

## Open questions

- When does the year start and how should a settlement cycle spanning expiry be handled?
- The earlier draft allowed changes and revocation at any time for future settlements. How should those options work during the year, and how can the instruction be renewed?
- Which donation details are public? What happens if a recipient loses verified status?
- Who may vote, what evidence and majority are required, and how should the process allow a response, provide for review and prevent duplicate votes?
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
