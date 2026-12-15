# POST-R001 – Communication and external financial integrations

Date: 2026-12-14 | Status: PROPOSED – deferred research after a working UCSN version is completed.
[Magyar](../hu/2026-12-14_mukodokepes_verzio_utani_integraciok.md)

## Sequencing decision

The project owner explicitly directs that both research directions be considered only after completion of a working UCSN version. Neither is part of the current full system integration or I7 simplification, neither is a prerequisite for the working version, and neither initiates development now.

## 1. Decentralized communication

Building on separate logical routing, investigate an independent user communication channel on shared physical infrastructure. Alternatives include shared infrastructure with distinct logical routes and separate communication infrastructure. The objective is messaging independent of financial transactions and consensus, preferably off-chain, with end-to-end encryption and distinct communication keys. Preserve financial consensus and block dissemination performance, resource budgets and operational priority. Open questions: protocol, addressing, delivery, storage, capacity, priority and measurable network impact.

## 2. Revolut and other financial providers

Investigate an open, provider-independent UCSN API/SDK enabling external financial apps to create native UCSN wallets or connect existing wallets and perform owner-approved transactions. Revolut is a possible initial integration example, not confirmed support or a partnership. Alternatives: self-custodial embedded wallet, external wallet connection, fiat/crypto conversion interface. Preserve owner control, uniform eligibility rules and independent UCSN consensus. Open questions: provider cooperation and actual API support, key management, conversion and liquidity, legal compliance and interoperability. Providers receive no special consensus rights.

### 2.1. Connecting a standalone UCSN wallet to an external bank account

In addition to native wallet support inside the Revolut app, a separate integration direction is API-based connection of a standalone UCSN wallet to the user's existing Revolut account. This does not necessarily require displaying the UCSN wallet within the Revolut app. The UCSN wallet application could initiate user-approved fiat payments and, where a suitable conversion service exists, purchases and sales of UCSN.

Investigate two distinct functions:

| Interface | Purpose | Prerequisite |
|---|---|---|
| Open Banking API | Account and transaction information, user-approved payment initiation | Region-appropriate regulated TPP access or authorized partner, suitable certificate and consent |
| Crypto Ramp API | Fiat–crypto purchases and sales, exchange quotes and order status | Partner approval, supported asset and network, adequate liquidity and regional availability |

Open Banking does not itself convert fiat into UCSN. Direct UCSN purchases and sales require provider support for UCSN or a separate appropriately authorized intermediary conversion service. The existence of Revolut Crypto Ramp does not imply current UCSN support or an established partnership.

### 2.2. Proposed connection model and wallet interface

```mermaid
flowchart LR
    R["Revolut / other bank account"] <-->|"Approved fiat payment"| A["Open Banking / payment interface"]
    A <--> C["Conversion service and liquidity"]
    C <-->|"Supported network transfer"| W["Self-custodial UCSN wallet"]
    W <-->|"Owner signature"| N["Decentralized UCSN network"]
```

After completion of a working core version, investigate a provider-independent, documented UCSN wallet API and SDK. Potential functions include wallet address handling, balance and transaction history retrieval, transaction preparation, local owner signing, submission and confirmation, and conversion order status retrieval. Private keys are not transferred to the external financial provider; integration does not grant the provider independent disposal or consensus rights. Community eligibility remains governed by UCSN's own uniform rules.

Research direct and intermediary conversion, coordination of payment and network settlement, differing order states, reconciliation, regional and legal compliance, and provider-independent adapters. Exact API specifications and partner requirements must be verified during later research. Implementation remains deferred until a working UCSN version is completed.

**Official starting references (2026-12-14):** [Open Banking API](https://developer.revolut.com/docs/api/open-banking), [access requirements](https://developer.revolut.com/docs/guides/build-banking-apps/introduction-to-the-open-banking-api/who-can-access-the-api), [Crypto Ramp API](https://developer.revolut.com/docs/api/crypto-ramp), [partner integration](https://developer.revolut.com/docs/guides/crypto-ramp/get-started/integrate-with-revolut-ramp).

<a id="provider-api-extensibility"></a>

### 2.3. Provider-independent API extensibility (2026-12-15)

ACCEPTED design requirement – project owner's clarification in line with [UCSN-Wallet W09.1](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w091--external-provider-apis-and-interoperability). Design the wallet and associated interfaces to allow optional, provider-independent API connections to other service providers. A shared versioned UCSN API/SDK and separate adapters are proposed: the wallet may access external services and external applications may access separately authorized UCSN functions. Examples include financial, merchant and accounting services. User access is purpose-limited and revocable; private keys and disposal rights stay with the owner, and providers receive no consensus rights. Essential operation and consensus must not depend on these optional connections.

This is an architectural extensibility requirement, not a concrete API standard, verified partnership or new implementation task. Specific provider integration research and development remain deferred until after a working core version under POST-R001's sequencing.

## Reconciliation with the first study

[Philosophical concept](../../docs/en/01_PHILOSOPHY.md)

| Sections | Treatment | Rationale |
|---|---|---|
| 1–3, 21, 25–27 | Preserve | Sovereignty, equal participation, owner control and approval. |
| 4–5, 24, 30 | Extend | Research decentralized communication and open interoperability. |
| 7, 20, 22, 36 | Reconcile | Separate trust, voluntary identity, communication confidentiality and financial transparency. |
| 10, 28–29 | Preserve | Prioritize financial core operation, simplicity, autonomy and resource efficiency. |

Both directions are research possibilities, not approved protocol changes. The current development and measurement plan remains unchanged.
