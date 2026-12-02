# Deliverable 1: Souqna (سوقنا) × Tap Payments — Solution Scoping Plan

**Prepared by:** Abdullah Alqahtani  
**Market & Currency:** Saudi Arabia (KSA) · `SAR` (`1 SAR = 100 halalas`)  
**Merchant Profile:** ~300 Saudi home chefs & caterers · Target launch in **6 weeks**

---

## 1. First Conversation: Founder Discovery Checklist

Before locking timelines or writing production code, we run a focused 30-minute discovery call with Souqna's founder across five operational buckets:

1. **Chef Legal Identity (300 Chefs):** How many hold a **Commercial Registration (`سجل تجاري` / CR)** vs. a **Saudi Freelance Certificate (`وثيقة العمل الحر`)** vs. neither today? Do all 300 have a Saudi bank IBAN matching their legal/freelance name?
2. **Cart & Commission Rules:** Is checkout strictly **one chef + one category per order** (like Jahez / HungerStation), or multi-chef baskets? Who collects the delivery fee, and is the 15% / 20% commission inclusive of 15% ZATCA VAT?
3. **Volumes, AOV & Payment Mix:** Expected GMV and average order value for daily dishes (`15%`) vs. advance catering (`20%`), and expected mix of `mada` / `Apple Pay` vs. `Visa/Mastercard` vs. `Tabby`.
4. **Refunds & Disputes:** Cutoff window before cooking starts, who absorbs non-refundable gateway fees on refunds (chef fault vs. platform fault), and contractual right to offset post-settlement catering chargebacks.
5. **Souqna Plus Membership:** Monthly price, free-trial logic, and fallback behavior when a recurring debit fails on a `mada` card.

---

## 2. The 6 Hidden Traps & How We Re-Architect Them on Tap

| Founder's Request | Risk / Regulatory Reality | Tap + KSA Architecture |
|---|---|---|
| **"Save customer card numbers on our side for Souqna Plus"** | **Hard No — PCI-DSS Level 1 / SAQ-D Trap.** Storing raw 16-digit PANs (even encrypted) requires QSA audits, HSMs, and SAMA sign-off — impossible in 6 weeks. | **Tap Vault Tokenization:** Pass `save_card: true` + `threeDSecure: true` on the initial **CIT** charge. Store only `cus_...`, `car_...`, and `payment_agreement.id`. Charge monthly renewals via 5-minute saved-card token (`tok_...`) + `customer_initiated: false` (**MIT**). |
| **"Chefs should get their money the same day"** | **KYC Gate + KSA `T+n` Clearing.** Tap holds payouts until sub-merchant KYC is approved; card schemes settle on business days (`mada` ~T+1/T+3, `Visa/MC` ~T+2/T+5), not midnight `T+0`. Self-disbursing from Souqna's corporate bank triggers **unlicensed SAMA Payment Facilitator** risk. | **Instant Ledger + Automated `T+n` Payouts:** Credit an instant *"Confirmed Earnings"* balance in the Souqna Chef App on verified `CAPTURED` webhook, paired with automated Tap bank payouts once KYC is green. |
| **"Some chefs are individuals with no CR"** | **SAMA AML/KYC Requirement.** Unverified individuals cannot receive split settlements, yet requiring a full CR kills home-chef supply. | **Saudi Freelance Certificate (`وثيقة العمل الحر`):** Free via Absher (`freelance.sa`) in minutes + matching Saudi IBAN. Onboard all 300 chefs via **Tap Lead & Connect API** (`POST /v2/lead` → `POST /v2/connect`). |
| **"15% / 20% commission & Tap fees out of chef's share"** | **Master Account Fee Deduction.** Tap deducts MDR (+ 15% VAT) from the **Master (Souqna) wallet** while crediting `destinations[0].amount` net to the chef. | **Integer-Halala Split Math:** Set `chef_net = total - commission - tap_fee_incl_vat`. Souqna's master wallet retains `commission + tap_fee_incl_vat`, so after Tap deducts its fee, Souqna nets exact **15.00% / 20.00%**. Let customers pick payment method upfront (`src_mada` vs `src_card`) so exact MDR is known before creating the charge. |
| **"Pay with mada, Apple Pay, cards & Tabby"** | **Apple Pay CSR & BNPL Split Rules.** Apple Pay needs domain verification; Tabby (`src_tabby.installement`) has ~6.5% MDR and requires confirming `destinations` split support in KSA. | Enable `mada`, `Visa/MC`, and `Apple Pay` in `SAR` for all orders; confirm Tabby + `destinations` support with Tap and restrict Tabby to catering orders `>= 300 SAR` where chefs opt in. |
| **"300 chefs ... launch in 6 weeks"** | **KYC Bottleneck.** Integration code takes ~2 weeks; chasing 300 chefs for KYC documents & IBAN matching takes 4–5 weeks if started late. | **Parallel KYC Waves Starting Week 1:** Segment chefs into 3 waves on Day 1 while engineering builds the FastAPI integration in parallel. |

---

## 3. Worked Halala Split Proof (`200.00 SAR` Order)

All monetary math runs in **integer halalas (`1 SAR = 100 halalas`)** with `ROUND_HALF_UP`:

$$\text{chef\_net} = \text{total} - \text{round}(\text{total} \times \text{commission\_rate}) - \text{tap\_fee\_incl\_vat}$$

| Line Item | Regular (`15%`) · `mada` (`1.75%`) | Catering (`20%`) · `Visa/MC` (`2.75% + 1 SAR`) |
|---|---:|---:|
| Customer Pays (`amount`) | `200.00 SAR` (`20,000 h`) | `200.00 SAR` (`20,000 h`) |
| Souqna Target Net Commission | `30.00 SAR` (`3,000 h`) | `40.00 SAR` (`4,000 h`) |
| Tap Fee + 15% VAT (from Chef) | `3.50 + 0.53 = 4.03 SAR` (`403 h`) | `6.50 + 0.98 = 7.48 SAR` (`748 h`) |
| **Chef Net (`destinations[0].amount`)** | **`165.97 SAR` (`16,597 h`)** | **`152.52 SAR` (`15,252 h`)** |
| **Master Wallet Proof** | `34.03 − 4.03` = **`30.00 SAR`** | `47.48 − 7.48` = **`40.00 SAR`** |

---

## 4. End-to-End Payment & Onboarding Flow

```mermaid
sequenceDiagram
    autonumber
    participant C as Customer (App/Web)
    participant S as Souqna FastAPI
    participant T as Tap Payments v2
    participant B as Saudi Bank IBANs

    Note over S,T: Pre-Launch: POST /v2/lead -> POST /v2/connect -> Chef KYC Approved -> destination_id active
    C->>S: Checkout (Dish + Payment Method)
    S->>S: Compute integer-halala split (chef_net)
    S->>T: POST /v2/charges (amount, SAR, destinations[chef_net])
    T-->>S: 200 INITIATED (chg_id + checkout.tap.company URL)
    S-->>C: Redirect to Tap Hosted 3DS Checkout
    C->>T: Complete mada / Apple Pay / Card 3DS
    T->>S: POST /api/v1/webhooks/tap (HMAC-SHA256 hashstring)
    C->>S: Return /?order_id=...&tap_id=chg_...
    S->>T: GET /v2/charges/{id} -> Confirm CAPTURED
    T-->>B: T+n Settlement: chef_net -> Chef IBAN | Net Commission -> Souqna IBAN
```

---

## 5. 6-Week Launch Plan (Souqna + Tap Integration Team)

| Week | Focus | Souqna Responsibilities | Tap Responsibilities |
|---|---|---|---|
| **Week 1** | **Commercials & Keys** | Sign agreement; segment 300 chefs into Wave 1 (CR), Wave 2 (Freelance Doc), Wave 3 (need Freelance Doc); lock refund & VAT terms. | Provision Marketplace + Merchant API keys; confirm Freelance Doc KYC checklist, KSA `T+n` SLA, and Tabby split behavior. |
| **Week 2** | **Core Split + Wave 1 KYC** | Build FastAPI split service, `POST /v2/charges`, HMAC webhook consumer, and Tap Connect links for **first 100 chefs**; host Apple Pay domain file. | Review Wave 1 KYC submissions; approve Apple Pay Merchant ID & CSR; initiate Tabby activation. |
| **Week 3** | **Souqna Plus + Wave 2 KYC** | Build `save_card: true` CIT + `payment_agreement` MIT renewals + SMS retry link; ZATCA commission e-invoicing; onboard **next 120 chefs**. | Enable Save Card / MIT on KSA MIDs; review Wave 2 chef KYC batch. |
| **Week 4** | **Refunds, Ledger & Wave 3** | Build Chef App *"Confirmed Earnings"* ledger, `POST /v2/refunds` workflow, and finance CSV export; onboard **final 80 chefs**. | Clear Wave 3 KYC & resolve any IBAN/document mismatches from Waves 1–2. |
| **Week 5** | **UAT & Penny Live Tests** | Run full QA (mada, Visa/MC, Apple Pay, declines, webhook retries) + live 5 SAR penny orders with 5 pilot chefs. | Validate live split routing, webhook delivery, and real `T+n` Saudi IBAN settlement batch. |
| **Week 6** | **Soft Launch → Go-Live** | 48h soft launch (top 50 KYC-approved chefs) → ramp to 100% KSA traffic (auto-hide any chef still pending KYC). | Hypercare monitoring on approval rates, 3DS conversion, and first live settlement cycle. |

---

## 6. Key Assumptions Noted

1. **Single-Chef Cart MVP:** Launch enforces one chef and one commission tier (`15%` or `20%`) per checkout to keep split routing, delivery fees, and partial refunds clean.
2. **Commission VAT Presentation:** Quoted `15%` / `20%` commission is modeled as VAT-inclusive (with ZATCA 15% VAT broken out on Souqna's commission invoice to the chef).
3. **Illustrative KSA Gateway Fees:** Split calculator defaults to `mada = 1.75% + 0 SAR` and `Visa/MC = 2.75% + 1.00 SAR` (+ 15% VAT on gateway fee) until Souqna's commercial schedule is signed.
4. **Sandbox Marketplace Key Handling:** Standard non-Marketplace sandbox keys return `1172 (Destination id is invalid)` on unprovisioned `destination_id`s; our FastAPI integration sends and logs the exact `destinations` payload first and seamlessly completes a live hosted `checkout.tap.company` fallback charge when `STRICT_DESTINATIONS=false`.
