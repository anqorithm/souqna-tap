# 15-Minute Walkthrough & Founder Role-Play Battlecard

During the 15-minute review, Tap interviewers will step into the Souqna founder's shoes. Keep answers **empathetic, commercial, and crisp**.

---

### 1. *"Why can't we just encrypt and save customer card numbers in our own Postgres DB for Souqna Plus?"*
- **Validate the goal:** You want zero-friction 1-click reorders and reliable monthly renewals without lock-in.
- **Explain the trap:** The second a 16-digit PAN touches your server (even AES-encrypted), Souqna enters **PCI-DSS Level 1 / SAQ-D** scope — requiring QSA audits, HSM key management, quarterly scans, and SAMA sign-off. That blows past your 6-week launch and costs hundreds of thousands of SAR.
- **Give the Tap solution:** With `save_card: true` on the first 3DS payment (CIT), Tap vaults the card and returns non-sensitive IDs (`cus_...`, `car_...`, `payment_agreement.id`). For monthly *Souqna Plus* renewals, FastAPI generates a 5-minute `tok_...` and runs a server-to-server MIT charge (`customer_initiated: false`). And if you ever switch gateways years later, PCI-Level-1 vaults support formal token/PAN migration without Souqna ever touching raw cards.

---

### 2. *"I promised my chefs same-day payouts so they can buy tomorrow's ingredients!"*
- **Validate the goal:** Home chefs run on tight daily cashflow — predictability is what wins their loyalty.
- **Explain the two KSA guardrails:**
  1. **KYC lock:** Tap routes split funds immediately, *but bank payouts stay locked until the chef passes KYC*.
  2. **Clearing cycle (`T+n`):** Saudi card clearing (`mada` / `Visa` / `Mastercard`) settles on business-day cycles (`T+1`–`T+3`), not Friday at midnight. And Souqna must **not** collect funds centrally and wire chefs manually — under SAMA rules, acting as an unlicensed payment aggregator risks frozen corporate accounts.
- **Give the win-win UX:** The instant our `POST /api/v1/webhooks/tap` endpoint verifies `CAPTURED`, the Chef App shows **instant "Confirmed Earnings"** so the chef cooks with 100% certainty, while Tap sweeps payouts automatically to their Saudi IBAN every business cycle.

---

### 3. *"Half of our 300 chefs are home cooks with no Commercial Registration (CR)!"*
- **Validate the reality:** Requiring a Ministry of Commerce CR (`سجل تجاري`) would wipe out half your supply (`الأسر المنتجة`).
- **Give the KSA fix:** Saudi home chefs can issue the free government **MHRSD Freelance Certificate (`وثيقة العمل الحر` — `freelance.sa`)** via Absher in minutes and open a matching freelance Saudi IBAN. We send Arabic **Tap Connect** links (`POST /v2/lead` → `POST /v2/connect`) via WhatsApp starting **Week 1** so KYC runs in parallel with code.

---

### 4. *"Tap fees MUST come out of the chef's share — my 15% margin is tight."*
- **Show the math we built:** Tap deducts gateway MDR (+ 15% VAT) from Souqna's Master wallet while crediting `destinations[0].amount` net to the chef. On a `200.00 SAR` `mada` order (`15%` = `30.00 SAR` commission, `4.03 SAR` Tap fee incl. VAT), FastAPI sends `destinations[0].amount = 165.97 SAR`. Souqna's Master wallet keeps `34.03 SAR` → Tap deducts `4.03 SAR` → **Souqna nets exact `30.00 SAR` to the single halala**.
- **Flag the UX decision:** Let customers pick `mada` vs `Card` on Souqna's checkout screen before calling `POST /v2/charges` so we know the exact fee (`1.75%` vs `2.75% + 1 SAR`) upfront rather than guessing behind `src_all`.
