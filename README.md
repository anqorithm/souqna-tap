# Souqna (سوقنا) × Tap Payments API

[![CI](https://github.com/anqorithm/souqna-tap/actions/workflows/ci.yml/badge.svg)](https://github.com/anqorithm/souqna-tap/actions)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-10b981)
![FastAPI](https://img.shields.io/badge/FastAPI-Tap%20Charges%20v2-059669)
![Market](https://img.shields.io/badge/KSA-SAR%20%C2%B7%20Halalas-0ea5e9)

End-to-end **Scoping Plan** and **Working Tap Sandbox Split-Payment Integration** built with **FastAPI** for **Souqna (سوقنا)** — a Saudi marketplace connecting customers with 300 home chefs & caterers.

---

## Deliverables at a Glance

| Deliverable | Where to View | What It Covers |
|---|---|---|
| **1. Scoping Plan** | [`SCOPING.md`](./SCOPING.md) · Web/PDF view at `/scoping` | Discovery call script, 6 compliance/architectural red flags solved on Tap, worked halala math, Mermaid/SVG sequence diagram, and 6-week KSA launch plan. |
| **2. Working Split Integration** | [`app/main.py`](./app/main.py) · Live Checkout Studio at `/` | FastAPI backend + interactive checkout studio calling `POST https://api.tap.company/v2/charges` (`destinations` split), `GET /v2/charges/{id}` return verification, and `POST /api/v1/webhooks/tap` HMAC-SHA256 `hashstring` verification. |
| **Interactive API Docs** | `/scalar` *(Scalar Portal)* · `/docs` *(Swagger)* · `/redoc` | Try split math, create live sandbox charges, and verify webhooks directly in the browser. |
| **Founder Role-Play Prep** | [`docs/FOUNDER_ROLEPLAY.md`](./docs/FOUNDER_ROLEPLAY.md) | Concise battlecard for handling founder pushback during the 15-minute walkthrough. |

---

## Quick Start (30 Seconds)

### Option A: Using `uv` (Recommended)
```bash
uv sync
uv run pytest -v
uv run uvicorn app.main:app --host 0.0.0.0 --port 8090
```

### Option B: Standard `pip` / `venv`
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -v
uvicorn app.main:app --host 0.0.0.0 --port 8090
```

### Option C: Docker Compose
```bash
docker compose up --build -d
```

Then open:
- **Checkout Studio:** `http://localhost:8090/`
- **Executive Scoping Doc (Print/PDF ready):** `http://localhost:8090/scoping`
- **Scalar API Reference:** `http://localhost:8090/scalar`
- **Swagger OpenAPI UI:** `http://localhost:8090/docs`

*(Copy `.env.example` to `.env` and set your `TAP_SECRET_KEY` from `developers.tap.company`, plus optional Marketplace `TAP_DESTINATION_ID`.)*

---

## How the Split Math & Sandbox Fallback Work

### 1. Integer-Halala Split Accounting (`app/split.py`)
Tap deducts gateway processing fees (+ 15% KSA VAT on the fee) from the **Master (Souqna) wallet** while crediting `destinations.destination[0].amount` **net** to the chef.  
To deduct Tap's fee from the chef's share while guaranteeing Souqna nets its exact **15% (regular)** or **20% (catering)** commission:

$$\text{chef\_net\_halalas} = \text{total} - \text{round}(\text{total} \times \text{commission\_rate}) - \text{tap\_fee\_incl\_vat}$$

- **Example (`200.00 SAR` Regular Kabsa · 15% Commission · `mada` at `1.75%` + 15% Fee VAT):**
  - Customer pays: **`200.00 SAR`** (`20,000` halalas)
  - Tap fee (+ 15% VAT): **`4.03 SAR`** (`403` halalas — absorbed by chef)
  - Sent in `destinations[0].amount`: **`165.97 SAR`** (`16,597` halalas → Chef IBAN)
  - Retained in Souqna Master Wallet: `34.03 SAR` → Tap deducts `4.03 SAR` → **Souqna nets exact `30.00 SAR` (`15.00%`)**

### 2. Tap Sandbox Marketplace Keys (`1172` Handling in `app/main.py`)
- Provisioning sub-merchant `destination_id`s via `POST /v2/business` requires **Tap Marketplace API keys** (standard merchant `sk_test_...` keys return `2109` on `/v2/business` and `1172: Destination id is invalid` on `/v2/charges` when an unlinked destination ID is passed).
- Every `POST /api/v1/orders/checkout` call **always constructs and sends the real `destinations` payload to Tap first**:
  - **With a valid Marketplace `TAP_DESTINATION_ID`:** Runs in `live_destinations` mode directly.
  - **With a standard `sk_test_...` key (`STRICT_DESTINATIONS=false`):** Records the exact outbound `destinations` JSON + Tap's `1172` response in `order.destination_attempt` (inspectable in the UI & API) and automatically creates a live fallback charge on `https://checkout.tap.company` so 3DS payment, `GET /v2/charges/{id}` confirmation, and HMAC `hashstring` webhooks work end-to-end.

---

## Core API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/catalog` | Dishes, chef KYC profiles (CR vs `وثيقة العمل الحر`), KSA MDRs, and Tap test cards |
| `POST` | `/api/v1/split/preview` | Preview SAR & halala split for a catalog dish |
| `POST` | `/api/v1/split/calculate` | Compute integer-halala split for any custom SAR amount, tier & rail |
| `POST` | `/api/v1/orders/checkout` | Create a Tap v2 split charge (`POST /v2/charges`) & return `checkout_url` |
| `GET` | `/api/v1/orders/{order_id}/verify` | Re-fetch live charge status from Tap (`GET /v2/charges/{id}`) |
| `POST` | `/api/v1/webhooks/tap` | Verify Tap `hashstring` HMAC-SHA256 signature & mark order `CAPTURED` |
| `POST` | `/api/v1/orders/{order_id}/simulate-webhook` | Sign & dispatch a genuine HMAC-SHA256 webhook event for instant testing |
