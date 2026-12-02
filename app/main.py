from datetime import datetime, timezone
from pathlib import Path
import secrets
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
import httpx

from app.catalog import COMMISSION_RATES, DISH_CATALOG, PAYMENT_METHODS, TAP_SANDBOX_TEST_CARDS
from app.config import Settings, get_settings
from app.schemas import (
    CheckoutRequest,
    CheckoutResponse,
    CustomSplitMathRequest,
    SplitBreakdown,
    SplitPreviewRequest,
    WebhookAckResponse,
)
from app.split import calculate_split
from app.store import OrderStore
from app.tap import (
    TapClient,
    build_tap_hash_input,
    compute_tap_hashstring,
    infer_payment_method_from_charge,
    verify_tap_webhook,
)

STATIC_DIR = Path(__file__).parent / "static"

API_DESCRIPTION = """
**Souqna (سوقنا) × Tap Payments v2** — End-to-end Saudi home-chef marketplace split-payment API.

### Key Architectural Highlights
* **Integer-Halala Split Engine (`1 SAR = 100 halalas`):** Computes `15%` (regular) or `20%` (catering) commission while deducting Tap's KSA gateway MDR (+ 15% VAT) from the **chef's share** (`destinations.destination[0].amount = chef_net`). Because Tap deducts gateway fees from Souqna's master wallet remainder (`commission + tap_fee`), Souqna nets its exact `15.00%` / `20.00%` commission to the single halala.
* **Live Tap Charges v2 (`POST /v2/charges`):** Sends `destinations` split routing first; when running with standard non-Marketplace sandbox keys (`1172: Destination id is invalid`), preserves the exact outbound split request + Tap response for auditability and seamlessly creates a live `checkout.tap.company` hosted charge.
* **Dual Verification:** Redirect verification via `GET /v2/charges/{id}` + constant-time HMAC-SHA256 `hashstring` webhook verification on `POST /api/v1/webhooks/tap`.

### Quick Links
* [Interactive Checkout Studio (`/`)](/) · [Executive Scoping Doc (`/scoping`)](/scoping) · [Scalar API Portal (`/scalar`)](/scalar)
"""

TAGS_METADATA = [
    {"name": "Catalog & Split Math", "description": "Saudi home-chef menu, KSA payment rail MDRs, and integer-halala split calculator."},
    {"name": "Marketplace Checkout", "description": "Create live Tap Sandbox split charges, inspect orders, and verify `GET /v2/charges/{id}`."},
    {"name": "Webhooks", "description": "Official Tap HMAC-SHA256 `hashstring` webhook consumer and 1-click signed simulator."},
    {"name": "System", "description": "Service health and sandbox environment diagnostics."},
]


def create_app(
    settings_override: Settings | None = None,
    tap_transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    settings = settings_override or get_settings()
    store = OrderStore(settings.database_path)
    tap_client = TapClient(
        api_base=settings.tap_api_base,
        secret_key=settings.tap_secret_key,
        transport=tap_transport,
    )

    app = FastAPI(
        title="Souqna × Tap Payments API",
        version="1.0.0",
        summary="KSA Home-Chef Marketplace Split-Payment Engine on Tap Payments v2",
        description=API_DESCRIPTION,
        openapi_tags=TAGS_METADATA,
    )
    app.state.settings = settings
    app.state.store = store
    app.state.tap_client = tap_client

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    def resolve_base_url(request: Request) -> str:
        if settings.public_base_url:
            return settings.public_base_url.rstrip("/")
        proto = request.headers.get("x-forwarded-proto") or request.url.scheme
        host = request.headers.get("x-forwarded-host") or request.headers.get("host") or "localhost:8090"
        return f"{proto}://{host}"

    # ------------------------------------------------------------------
    # Web Pages & Modern API Docs
    # ------------------------------------------------------------------
    @app.get("/", include_in_schema=False)
    async def storefront_ui():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/scoping", include_in_schema=False)
    async def scoping_doc_ui():
        return FileResponse(STATIC_DIR / "scoping.html")

    @app.get("/scalar", include_in_schema=False)
    async def scalar_api_reference():
        html = """<!doctype html>
<html>
  <head>
    <title>Souqna × Tap API Reference (Scalar)</title>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
  </head>
  <body>
    <script id="api-reference" data-url="/openapi.json"></script>
    <script src="https://cdn.jsdelivr.net/npm/@scalar/api-reference"></script>
  </body>
</html>"""
        return HTMLResponse(content=html)

    # ------------------------------------------------------------------
    # System & Catalog
    # ------------------------------------------------------------------
    @app.get("/health", tags=["System"], summary="Health & Sandbox Configuration Status")
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "service": "souqna-tap-api",
            "currency": "SAR",
            "tap_api_base": settings.tap_api_base,
            "tap_secret_key_configured": bool(settings.tap_secret_key),
            "has_custom_destination_id": bool(settings.tap_destination_id),
            "strict_destinations": settings.strict_destinations,
        }

    @app.get(
        "/api/v1/catalog",
        tags=["Catalog & Split Math"],
        summary="List Saudi Home-Chef Dishes, Payment Rails & Tap Test Cards",
    )
    async def get_catalog() -> dict[str, Any]:
        return {
            "currency": "SAR",
            "tap_secret_key_configured": bool(settings.tap_secret_key),
            "strict_destinations": settings.strict_destinations,
            "configured_destination_id": settings.tap_destination_id or None,
            "commission_rates": COMMISSION_RATES,
            "payment_methods": list(PAYMENT_METHODS.values()),
            "dishes": DISH_CATALOG,
            "test_cards": TAP_SANDBOX_TEST_CARDS,
        }

    @app.post(
        "/api/v1/split/preview",
        tags=["Catalog & Split Math"],
        summary="Preview Split Breakdown for a Catalog Dish",
    )
    async def preview_dish_split(body: SplitPreviewRequest) -> dict[str, Any]:
        dish = next((d for d in DISH_CATALOG if d["id"] == body.dish_id), None)
        if not dish:
            raise HTTPException(status_code=404, detail=f"Dish '{body.dish_id}' not found")
        amount_sar = round(dish["price_sar"] * body.quantity, 2)
        split = calculate_split(
            amount_sar=amount_sar,
            category=dish["category"],
            payment_method=body.payment_method,
        )
        return {"dish": dish, "quantity": body.quantity, "split": split}

    @app.post(
        "/api/v1/split/calculate",
        response_model=SplitBreakdown,
        tags=["Catalog & Split Math"],
        summary="Calculate Integer-Halala Split for Any Custom SAR Amount",
    )
    async def calculate_custom_split(body: CustomSplitMathRequest) -> dict[str, Any]:
        try:
            return calculate_split(
                amount_sar=body.amount_sar,
                category=body.category,
                payment_method=body.payment_method,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # Checkout & Order Verification
    # ------------------------------------------------------------------
    @app.post(
        "/api/v1/orders/checkout",
        response_model=CheckoutResponse,
        status_code=201,
        tags=["Marketplace Checkout"],
        summary="Create a Tap Sandbox Split-Payment Charge (`POST /v2/charges`)",
    )
    async def create_checkout(body: CheckoutRequest, request: Request) -> dict[str, Any]:
        if not settings.tap_secret_key:
            raise HTTPException(
                status_code=503,
                detail="TAP_SECRET_KEY is not configured. Set TAP_SECRET_KEY in .env (from developers.tap.company).",
            )
        dish = next((d for d in DISH_CATALOG if d["id"] == body.dish_id), None)
        if not dish:
            raise HTTPException(status_code=404, detail=f"Dish '{body.dish_id}' not found")

        amount_sar = round(dish["price_sar"] * body.quantity, 2)
        split = calculate_split(
            amount_sar=amount_sar,
            category=dish["category"],
            payment_method=body.payment_method,
        )

        order_id = f"ord_{int(datetime.now(timezone.utc).timestamp())}_{secrets.token_hex(3)}"
        base_url = resolve_base_url(request)
        destination_id = settings.tap_destination_id or dish["chef"]["destination_id"]

        phone_digits = "".join(ch for ch in body.customer.phone if ch.isdigit()) or "500000001"
        country_digits = body.customer.country_code.lstrip("+") or "966"

        charge_payload_with_destinations: dict[str, Any] = {
            "amount": split["total_sar"],
            "currency": "SAR",
            "customer_initiated": True,
            "threeDSecure": True,
            "save_card": body.save_card_for_souqna_plus,
            "description": f"Souqna — {body.quantity}x {dish['name']} ({dish['chef']['name']})",
            "metadata": {
                "order_id": order_id,
                "dish_id": dish["id"],
                "category": dish["category"],
                "chef_id": dish["chef"]["id"],
                "chef_destination_id": destination_id,
                "commission_rate": str(split["commission_rate"]),
                "souqna_commission_sar": f"{split['souqna_commission_sar']:.2f}",
                "tap_fee_estimate_sar": f"{split['tap_fee_total_sar']:.2f}",
                "chef_net_sar": f"{split['chef_net_sar']:.2f}",
                "selected_rail": split["payment_method"],
            },
            "reference": {
                "transaction": f"txn_{order_id}",
                "order": order_id,
            },
            "receipt": {"email": False, "sms": False},
            "customer": {
                "first_name": body.customer.first_name.strip() or "Sara",
                "last_name": body.customer.last_name.strip() or "AlQahtani",
                "email": body.customer.email.strip() or "sara.qahtani@souqna.sa",
                "phone": {
                    "country_code": country_digits,
                    "number": phone_digits,
                },
            },
            "source": {"id": "src_all"},
            "destinations": {
                "destination": [
                    {
                        "id": destination_id,
                        "amount": split["chef_net_sar"],
                        "currency": "SAR",
                    }
                ]
            },
            "post": {"url": f"{base_url}/api/v1/webhooks/tap"},
            "redirect": {"url": f"{base_url}/?order_id={order_id}"},
        }

        status_code, tap_body = await tap_client.create_charge(charge_payload_with_destinations)
        destination_attempt = {
            "request_payload": charge_payload_with_destinations,
            "http_status": status_code,
            "response_body": tap_body,
        }

        active_charge = tap_body
        split_mode = "live_destinations"

        error_code = str((tap_body.get("errors") or [{}])[0].get("code") or "")
        is_unprovisioned_dest = status_code >= 400 and error_code in {"1172", "2109"}

        if is_unprovisioned_dest and not settings.strict_destinations:
            split_mode = "sandbox_fallback_pending_marketplace_key"
            fallback_payload = {
                k: v for k, v in charge_payload_with_destinations.items() if k != "destinations"
            }
            fb_status, fb_body = await tap_client.create_charge(fallback_payload)
            if fb_status >= 400 or not (fb_body.get("transaction") or {}).get("url"):
                raise HTTPException(
                    status_code=502,
                    detail={
                        "message": "Tap sandbox fallback charge creation failed",
                        "destination_attempt": destination_attempt,
                        "fallback_response": fb_body,
                    },
                )
            active_charge = fb_body
        elif status_code >= 400 or not (tap_body.get("transaction") or {}).get("url"):
            err_desc = (tap_body.get("errors") or [{}])[0].get("description") or "Tap charge creation failed"
            raise HTTPException(
                status_code=502,
                detail={"message": err_desc, "destination_attempt": destination_attempt},
            )

        checkout_url = active_charge["transaction"]["url"]
        order = {
            "id": order_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": active_charge.get("status") or "INITIATED",
            "paid": active_charge.get("status") == "CAPTURED",
            "dish": dish,
            "quantity": body.quantity,
            "destination_id": destination_id,
            "split_mode": split_mode,
            "split": split,
            "reconciled_split": None,
            "charge_id": active_charge["id"],
            "checkout_url": checkout_url,
            "save_card_requested": body.save_card_for_souqna_plus,
            "customer": charge_payload_with_destinations["customer"],
            "destination_attempt": destination_attempt,
            "latest_tap_charge": active_charge,
            "webhook": {
                "received": False,
                "verified": False,
                "received_at": None,
                "status": None,
                "hash_input": None,
                "received_hash": None,
            },
        }
        store.save(order)

        return {
            "order_id": order_id,
            "charge_id": order["charge_id"],
            "split_mode": split_mode,
            "checkout_url": checkout_url,
            "split": split,
            "order": order,
        }

    @app.get(
        "/api/v1/orders",
        tags=["Marketplace Checkout"],
        summary="List Recent Marketplace Sandbox Orders",
    )
    async def list_orders(limit: int = Query(default=20, ge=1, le=100)) -> dict[str, Any]:
        return {"orders": store.list_recent(limit=limit)}

    @app.get(
        "/api/v1/orders/{order_id}",
        tags=["Marketplace Checkout"],
        summary="Get Order, Split Breakdown & Raw Tap Payloads",
    )
    async def get_order(order_id: str) -> dict[str, Any]:
        order = store.get(order_id)
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        return {"order": order}

    @app.get(
        "/api/v1/orders/{order_id}/verify",
        tags=["Marketplace Checkout"],
        summary="Re-Fetch Live Charge Status from Tap (`GET /v2/charges/{id}`)",
    )
    async def verify_order_from_tap(
        order_id: str,
        tap_id: str | None = Query(default=None, description="Optional Tap chg_... ID from redirect query string"),
    ) -> dict[str, Any]:
        order = store.get(order_id)
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        charge_id = (tap_id or order.get("charge_id") or "").strip()
        if not charge_id:
            raise HTTPException(status_code=400, detail="Missing Tap charge_id")

        status_code, tap_charge = await tap_client.retrieve_charge(charge_id)
        if status_code >= 400 or tap_charge.get("errors"):
            err_desc = (tap_charge.get("errors") or [{}])[0].get("description") or "Failed to fetch charge from Tap"
            raise HTTPException(status_code=502, detail={"message": err_desc, "tap_response": tap_charge})

        order["charge_id"] = tap_charge["id"]
        order["status"] = tap_charge.get("status") or order["status"]
        order["paid"] = order["status"] == "CAPTURED"
        order["latest_tap_charge"] = tap_charge

        actual_rail = infer_payment_method_from_charge(tap_charge)
        if actual_rail:
            order["reconciled_split"] = calculate_split(
                amount_sar=order["split"]["total_sar"],
                category=order["dish"]["category"],
                payment_method=actual_rail,
            )

        store.save(order)
        return {"order": order}

    # ------------------------------------------------------------------
    # Webhooks (HMAC-SHA256 `hashstring` Verification)
    # ------------------------------------------------------------------
    async def _handle_tap_webhook(
        payload: dict[str, Any],
        incoming_hash: str | None,
    ) -> dict[str, Any]:
        if not verify_tap_webhook(payload, incoming_hash, settings.tap_secret_key):
            raise HTTPException(
                status_code=401,
                detail="Invalid Tap webhook hashstring HMAC-SHA256 signature",
            )

        order_id = (
            (payload.get("metadata") or {}).get("order_id")
            or (payload.get("reference") or {}).get("order")
        )
        order = store.get(order_id) if order_id else None
        if not order and payload.get("id"):
            order = store.get_by_charge_id(str(payload["id"]))

        if order:
            order["status"] = payload.get("status") or order["status"]
            order["paid"] = order["status"] == "CAPTURED"
            order["latest_tap_charge"] = payload
            order["webhook"] = {
                "received": True,
                "verified": True,
                "received_at": datetime.now(timezone.utc).isoformat(),
                "status": payload.get("status"),
                "hash_input": build_tap_hash_input(payload),
                "received_hash": incoming_hash,
            }
            store.save(order)

        return {
            "received": True,
            "verified": True,
            "order_id": order["id"] if order else None,
            "status": payload.get("status"),
        }

    @app.post(
        "/api/v1/webhooks/tap",
        response_model=WebhookAckResponse,
        tags=["Webhooks"],
        summary="Receive & Verify Tap Charges Webhook (`hashstring` HMAC-SHA256)",
    )
    async def tap_webhook(
        payload: dict[str, Any],
        hashstring: str | None = Header(default=None),
        x_tap_hashstring: str | None = Header(default=None),
    ) -> dict[str, Any]:
        return await _handle_tap_webhook(payload, hashstring or x_tap_hashstring)

    @app.post("/webhooks/tap", include_in_schema=False)
    async def tap_webhook_legacy_alias(
        payload: dict[str, Any],
        hashstring: str | None = Header(default=None),
        x_tap_hashstring: str | None = Header(default=None),
    ) -> dict[str, Any]:
        return await _handle_tap_webhook(payload, hashstring or x_tap_hashstring)

    @app.post(
        "/api/v1/orders/{order_id}/simulate-webhook",
        tags=["Webhooks"],
        summary="Sign & Dispatch a Verified Tap Webhook Event for Testing",
    )
    async def simulate_signed_webhook(
        order_id: str,
        status_override: str | None = Query(default=None, description="Defaults to CAPTURED if order is INITIATED"),
    ) -> dict[str, Any]:
        order = store.get(order_id)
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        latest = order.get("latest_tap_charge") or {}
        target_status = status_override or (
            "CAPTURED" if order["status"] == "INITIATED" else order["status"]
        )

        simulated_charge = {
            **latest,
            "id": order["charge_id"],
            "amount": order["split"]["total_sar"],
            "currency": "SAR",
            "status": target_status,
            "reference": {
                "gateway": (latest.get("reference") or {}).get("gateway") or "719204811",
                "payment": (latest.get("reference") or {}).get("payment") or "904817263510",
                "order": order["id"],
            },
            "transaction": {
                **(latest.get("transaction") or {}),
                "created": str((latest.get("transaction") or {}).get("created") or "1764700000000"),
            },
            "metadata": {
                **(latest.get("metadata") or {}),
                "order_id": order["id"],
            },
        }

        signed_hash = compute_tap_hashstring(simulated_charge, settings.tap_secret_key)
        ack = await _handle_tap_webhook(simulated_charge, signed_hash)
        updated_order = store.get(order_id)
        return {"webhook_ack": ack, "signed_hashstring": signed_hash, "order": updated_order}

    return app


app = create_app()
