# Ready-to-Send Submission Email to Donny

**To:** Donny Kurien  
**CC:** `d.kurien@tap.company`  
**Subject:** Re: Tap Payments | Scoping Expert Assignment — Souqna Submission (Abdullah Alqahtani)

---

Hi Donny,

Thank you again for the great conversation and for sending over the Souqna scenario. Please find my completed submission below covering both the **Scoping Plan** and the **Working Tap Sandbox Split-Payment Integration**:

### 1. Live Production Demo (Hosted on Tap Sandbox `v2`)
- **Live Split Checkout Studio:** `https://<YOUR-DOMAIN>.duckdns.org/`
- **Executive Scoping Plan (Web / Print-to-PDF):** `https://<YOUR-DOMAIN>.duckdns.org/scoping`
- **Interactive API Reference (Scalar & Swagger):** `https://<YOUR-DOMAIN>.duckdns.org/scalar` · `https://<YOUR-DOMAIN>.duckdns.org/docs`

### 2. Source Repository & Documentation
- **GitHub Repository:** https://github.com/anqorithm/souqna-tap
  - [`SCOPING.md`](https://github.com/anqorithm/souqna-tap/blob/main/SCOPING.md) — Discovery call script, 6 compliance & architectural red flags re-architected on Tap (`save_card` + `payment_agreement` MIT instead of raw PAN storage, KSA `T+n` settlement + instant Chef App ledger, MHRSD Freelance Certificate `وثيقة العمل الحر` onboarding via Tap Lead & Connect, integer-halala fee deduction from chef share, and a parallelized 6-week launch plan for 300 chefs).
  - [`app/`](https://github.com/anqorithm/souqna-tap/tree/main/app) — FastAPI split-payment service (`POST /v2/charges` with `destinations`, `GET /v2/charges/{id}` return verification, and constant-time HMAC-SHA256 `hashstring` webhook verification on `POST /api/v1/webhooks/tap`).

*Note on Sandbox Marketplace Credentials:* Because standard non-Marketplace `sk_test_...` keys return `1172 (Destination id is invalid)` unless sub-merchant destinations are provisioned under Marketplace keys, the FastAPI checkout always constructs and sends the exact `destinations` split payload first, records the outbound wire request + Tap response in the UI inspector, and seamlessly creates a live hosted `checkout.tap.company` charge so you can run a full 3DS test card (`4464040000000007`, Exp `01/39`, CVV `100`), redirect verification, and signed webhook flow end-to-end.

Looking forward to walking you through the architecture and stepping into the founder session!

Best regards,  
**Abdullah Alqahtani**
