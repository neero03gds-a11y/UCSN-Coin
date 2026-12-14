# POST-R001 – Communication and external financial integrations

Date: 2026-12-14 | Status: PROPOSED – deferred research after a working UCSN version is completed.
[Magyar](../hu/2026-12-14_mukodokepes_verzio_utani_integraciok.md)

## Sequencing decision

The project owner explicitly directs that both research directions be considered only after completion of a working UCSN version. Neither is part of the current full system integration or I7 simplification, neither is a prerequisite for the working version, and neither initiates development now.

## 1. Decentralized communication

Building on separate logical routing, investigate an independent user communication channel on shared physical infrastructure. Alternatives include shared infrastructure with distinct logical routes and separate communication infrastructure. The objective is messaging independent of financial transactions and consensus, preferably off-chain, with end-to-end encryption and distinct communication keys. Preserve financial consensus and block dissemination performance, resource budgets and operational priority. Open questions: protocol, addressing, delivery, storage, capacity, priority and measurable network impact.

## 2. Revolut and other financial providers

Investigate an open, provider-independent UCSN API/SDK enabling external financial apps to create native UCSN wallets or connect existing wallets and perform owner-approved transactions. Revolut is a possible initial integration example, not confirmed support or a partnership. Alternatives: self-custodial embedded wallet, external wallet connection, fiat/crypto conversion interface. Preserve owner control, uniform eligibility rules and independent UCSN consensus. Open questions: provider cooperation and actual API support, key management, conversion and liquidity, legal compliance and interoperability. Providers receive no special consensus rights.

## Reconciliation with the first study

[Philosophical concept](../../docs/en/01_PHILOSOPHY.md)

| Sections | Treatment | Rationale |
|---|---|---|
| 1–3, 21, 25–27 | Preserve | Sovereignty, equal participation, owner control and approval. |
| 4–5, 24, 30 | Extend | Research decentralized communication and open interoperability. |
| 7, 20, 22, 36 | Reconcile | Separate trust, voluntary identity, communication confidentiality and financial transparency. |
| 10, 28–29 | Preserve | Prioritize financial core operation, simplicity, autonomy and resource efficiency. |

Both directions are research possibilities, not approved protocol changes. The current development and measurement plan remains unchanged.
