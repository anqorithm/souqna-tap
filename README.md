<p align="center"><img src="app/static/brand/mark.svg" width="72" alt="Souqna"></p>

<h1 align="center">Souqna × Tap</h1>

<p align="center">
A Saudi marketplace for home-cooked food. The customer pays once on Tap, and the payment is split between the chef and Souqna.<br>
<b><a href="https://souqnatab.duckdns.org">souqnatab.duckdns.org</a></b>
</p>

This is my answer to Tap's scoping assignment. It has two parts:

1. **[Scoping plan](https://souqnatab.duckdns.org/scoping)** (also in [SCOPING.md](SCOPING.md)): how I'd take Souqna's request from the first call to a plan both Souqna and Tap's integration team can act on. English and Arabic.
2. **A working integration** on Tap's sandbox for one flow: a customer pays for a food order, and Tap splits the payment between Souqna and the chef.

## Try it

| Page | What it shows |
|---|---|
| [Store](https://souqnatab.duckdns.org) | Pick a dish and a payment method, see the split, pay on Tap |
| [Orders](https://souqnatab.duckdns.org/console) | Every order, its split, and the exact JSON sent to and returned by Tap |
| [Scoping plan](https://souqnatab.duckdns.org/scoping) | The plan for the founder and Tap's team |
| [API reference](https://souqnatab.duckdns.org/scalar) · [Swagger UI](https://souqnatab.duckdns.org/docs) | The Souqna API |

Pay with Tap's mada test card: `4464 0400 0000 0007`, expiry `01/39`, CVV `100`. The site switches between English and Arabic from the header.

## How the split works

A customer orders a 200.00 SAR kabsa and pays with mada.

```mermaid
flowchart LR
    C[Customer pays 200.00] --> T[Tap: one charge<br/>chef is destinations 0]
    T --> K[Chef's wallet<br/>165.97]
    T --> S[Souqna's wallet<br/>34.03]
    S --> F[Tap fee 4.03]
    S --> N[Souqna keeps 30.00<br/>exactly 15%]
```

| | mada, daily dish | Card, daily dish | Card, catering |
|---|--:|--:|--:|
| Order | 200.00 | 200.00 | 200.00 |
| Souqna commission | 30.00 (15%) | 30.00 (15%) | 40.00 (20%) |
| Tap fee incl. 15% VAT | 4.03 | 7.48 | 7.48 |
| **Chef receives** | **165.97** | **162.52** | **152.52** |

Tap takes its fee from the platform's side of a split. The founder wants the fee to come out of the chef's share, so Souqna takes the fee off the chef's amount before sending it to Tap. What is left in Souqna's wallet is the commission plus the fee, and after Tap's fee exactly the commission remains. Everything is calculated in halalas, so the three parts always add up to the total. The fee rates are examples until Souqna signs its Tap agreement.

## The flow in the code

1. `POST /api/v1/split/preview` works out the split for the dish, quantity and payment method ([app/split.py](app/split.py)).
2. `POST /api/v1/orders/checkout` creates one charge on `POST /v2/charges` with `destinations.destination[0] = {id, amount: chef_net, currency: SAR}` and returns Tap's hosted payment URL ([app/main.py](app/main.py)).
3. The customer pays on `checkout.tap.company`. Card details and 3-D Secure stay with Tap.
4. Tap redirects back with `tap_id`, and Souqna reads the charge back with `GET /v2/charges/{id}` instead of trusting the redirect.
5. Tap posts the charge to `POST /api/v1/webhooks/tap`. Souqna checks the `hashstring` header, an HMAC-SHA256 of the charge fields with the secret key, and rejects anything that does not match ([app/tap.py](app/tap.py)).

### About the destination id

Each chef is a Tap destination, created when the chef passes Tap's onboarding (`POST /v3/lead` then `POST /v3/connect/account`). That needs Marketplace enabled on the account and real KYC data, even in test mode. A plain test key can't create destinations and Tap answers `1172 Destination id is invalid`.

For this demo I use destination `68106576`, which exists on Tap's public test marketplace (the one behind the sample keys in Tap's docs). With it, Tap accepts the split and returns it on the charge:

```json
"destinations": { "amount": 165.97, "currency": "SAR", "count": 1,
  "destination": [{ "id": "68106576", "amount": 165.97, "currency": "SAR" }] }
```

If Tap ever rejects the destination, the checkout still works: it charges without the split, records Tap's error, and the Orders page says so plainly. Set `STRICT_DESTINATIONS=true` to fail instead.

## Run it locally

```bash
cp .env.example .env        # add your Tap test secret key
uv sync
uv run uvicorn app.main:app --reload --port 8090
uv run pytest
```

Python 3.13, FastAPI, httpx and SQLite. The front end is plain HTML, CSS and JavaScript with no build step.

## Deploy

The live site runs on a small Linux server behind Caddy, which also handles the HTTPS certificate:

- [deploy/souqna-tap.service](deploy/souqna-tap.service) keeps the app running as a systemd user service.
- [deploy/Caddyfile.snippet](deploy/Caddyfile.snippet) proxies `souqnatab.duckdns.org` to the app, and [deploy/enable-https.sh](deploy/enable-https.sh) adds it to Caddy.
- A [Dockerfile](Dockerfile) and [docker-compose.yml](docker-compose.yml) are there too.

## What's in the repo

```
app/
  main.py        API routes, Tap checkout, verify and webhook
  split.py       commission and fee split in halalas
  tap.py         Tap client and webhook signature check
  catalog.py     dishes, chefs, payment methods and fee rates
  store.py       SQLite order store
  static/        store, orders and plan pages, brand assets
tests/           split math, webhook signature, full checkout flow
SCOPING.md       the scoping plan
docs/            founder Q&A for the walkthrough, submission email
```

## Photo credits

Dish photos are from Wikimedia Commons, cropped:

- Kabsa: [Mandi Lamb Shank](https://commons.wikimedia.org/wiki/File:Mandi_Lamb_Shank,_Lepak_@_Sultan,_62_Bussorah_St,_Singapore_(02).jpg) by Moheen Reeyad, CC BY-SA 4.0
- Saleeg: [The Hijazi Saleeg](https://commons.wikimedia.org/wiki/File:The_Hijazi_Saleeg.jpg) by Sayom, CC BY-SA 4.0
- Catering: [Chicken Kuzhi Mandi](https://commons.wikimedia.org/wiki/File:Chicken_Kuzhi_Mandi.jpg) by Sannidhishetty, CC BY-SA 4.0
- Coffee: [Arabic coffee with dates](https://commons.wikimedia.org/wiki/File:Arabic_coffee_with_dates.jpg) by Slywire, CC BY-SA 4.0
- Hero plate: [Machboos](https://commons.wikimedia.org/wiki/File:Machboos_(cropped).JPG) by Miansari66, CC0

Payment method logos and the Tap logo come from Tap's own CDN. Souqna is a made-up brand from the assignment.
