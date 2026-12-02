from datetime import datetime, timezone
import json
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
Payments API for **Souqna**, a Saudi marketplace for home-cooked food, built on **Tap Payments v2**.

A customer pays once. Tap routes the chef's share to the chef's destination and leaves Souqna's commission in the platform wallet, where Tap takes its fee.

**The flow**

1. `GET /api/v1/catalog` lists dishes and payment methods.
2. `POST /api/v1/split/preview` shows the split before paying: chef, Souqna commission (15% or 20% on catering) and Tap's fee, all in halalas.
3. `POST /api/v1/orders/checkout` creates one Tap charge with the chef as `destinations[0]` and returns Tap's hosted payment URL.
4. After payment, `GET /api/v1/orders/{order_id}/verify` reads the charge back from Tap.
5. Tap posts the result to `POST /api/v1/webhooks/tap`, signed with a `hashstring` HMAC-SHA256 header that Souqna verifies.

[Store](/) · [Orders](/console) · [Scoping plan](/scoping) · [Swagger UI](/docs)
"""

TAGS_METADATA = [
    {"name": "Split & Catalog", "description": "Menu items, KSA payment fee schedules, and halala split endpoints."},
    {"name": "Orders & Checkout", "description": "Create Tap v2 split charges and verify live charge status."},
    {"name": "Webhooks", "description": "Tap HMAC-SHA256 `hashstring` webhook receiver and test dispatcher."},
    {"name": "System", "description": "Service health and runtime configuration."},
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
        title="Souqna Split Payments API",
        version="1.0.0",
        summary="Saudi home-chef marketplace checkout and split settlement API on Tap v2",
        description=API_DESCRIPTION,
        openapi_tags=TAGS_METADATA,
        swagger_ui_parameters={
            "docExpansion": "list",
            "defaultModelsExpandDepth": 1,
            "displayRequestDuration": True,
            "tryItOutEnabled": True,
            "filter": True,
            "syntaxHighlight.theme": "agate",
        },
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

    @app.get("/", include_in_schema=False)
    async def storefront_ui():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/console", include_in_schema=False)
    async def console_ui():
        return FileResponse(STATIC_DIR / "console.html")

    @app.get("/scoping", include_in_schema=False)
    async def scoping_doc_ui():
        return FileResponse(STATIC_DIR / "scoping.html")

    @app.get("/scalar", include_in_schema=False)
    async def scalar_api_reference(request: Request):
        base_url = resolve_base_url(request)
        scalar_cfg = json.dumps(
            {
                "theme": "none",
                "forceDarkModeState": "light",
                "hideDarkModeToggle": True,
                "layout": "modern",
                "defaultHttpClient": {"targetKey": "shell", "clientKey": "curl"},
                "hideModels": False,
                "servers": [{"url": base_url, "description": "Souqna"}],
            }
        )
        html = f"""<!doctype html>
<html lang="en">
  <head>
    <title>Souqna API reference</title>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <link rel="icon" type="image/svg+xml" href="/static/brand/mark.svg" />
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Aref+Ruqaa:wght@700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap" />
    <style>
      body {{ margin: 0; }}
      .bar {{ display: flex; align-items: center; gap: 16px; padding: 0 24px; height: 64px; background: #fff; font: 500 15px "IBM Plex Sans", sans-serif; }}
      .bar a {{ color: #4A433C; text-decoration: none; }}
      .bar a:hover {{ color: #1A1613; }}
      .bar .brand {{ display: flex; align-items: center; gap: 10px; margin-inline-end: auto; color: #1A1613; font-weight: 600; }}
      .bar .brand b {{ font: 700 24px/1 "Aref Ruqaa", serif; }}
      .sadu {{ height: 12px; background: #A3261F url("/static/brand/sadu.svg") repeat-x center / auto 100%; }}
      .light-mode, .dark-mode {{
        --scalar-font: "IBM Plex Sans", sans-serif;
        --scalar-font-code: "IBM Plex Mono", monospace;
        --scalar-color-accent: #A3261F;
        --scalar-radius: 8px;
        --scalar-radius-lg: 12px;
      }}
      .light-mode {{
        --scalar-background-1: #FFFFFF;
        --scalar-background-2: #FAF7F2;
        --scalar-background-3: #F3EEE5;
        --scalar-border-color: #E6DFD3;
        --scalar-color-1: #1A1613;
        --scalar-color-2: #4A433C;
        --scalar-color-3: #6B6259;
        --scalar-button-1: #A3261F;
        --scalar-button-1-color: #FFFFFF;
        --scalar-button-1-hover: #7F1B16;
        --scalar-color-green: #1B6245;
        --scalar-color-orange: #C77F0A;
        --scalar-color-red: #A3261F;
      }}
      .light-mode .t-doc__sidebar {{ --scalar-sidebar-background-1: #FAF7F2; --scalar-sidebar-item-active-background: #F8EAE7; --scalar-sidebar-color-active: #7F1B16; }}
    </style>
  </head>
  <body>
    <div class="bar">
      <a class="brand" href="/"><img src="/static/brand/mark.svg" width="34" height="34" alt="" /><b>سوقنا</b> API</a>
      <a href="/">Store</a><a href="/console">Orders</a><a href="/scoping">Scoping plan</a><a href="/docs">Swagger UI</a>
    </div>
    <div class="sadu"></div>
    <script id="api-reference" data-url="/openapi.json" data-configuration='{scalar_cfg}'></script>
    <script src="https://cdn.jsdelivr.net/npm/@scalar/api-reference@1.25.130"></script>
  </body>
</html>"""
        return HTMLResponse(content=html)

    @app.get("/health", tags=["System"], summary="Service health check")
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

    @app.get("/api/v1/catalog", tags=["Split & Catalog"], summary="Get menu items, fee schedules, and test cards")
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

    @app.post("/api/v1/split/preview", tags=["Split & Catalog"], summary="Preview split amounts for a menu dish")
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
        tags=["Split & Catalog"],
        summary="Calculate halala split for an arbitrary SAR amount",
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

    @app.post(
        "/api/v1/orders/checkout",
        response_model=CheckoutResponse,
        status_code=201,
        tags=["Orders & Checkout"],
        summary="Create a Tap v2 split charge and return checkout URL",
    )
    async def create_checkout(body: CheckoutRequest, request: Request) -> dict[str, Any]:
        if not settings.tap_secret_key:
            raise HTTPException(status_code=503, detail="TAP_SECRET_KEY is not configured in .env")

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
            "description": f"Souqna - {body.quantity}x {dish['name']} ({dish['chef']['name']})",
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
                "phone": {"country_code": country_digits, "number": phone_digits},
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

        # A key without Marketplace rejects the destination (1172, or 2109 for unauthorised).
        # Keep the rejected request for the record and charge without the split, unless STRICT_DESTINATIONS is on.
        if is_unprovisioned_dest and not settings.strict_destinations:
            split_mode = "sandbox_fallback_pending_marketplace_key"
            fallback_payload = {k: v for k, v in charge_payload_with_destinations.items() if k != "destinations"}
            fb_status, fb_body = await tap_client.create_charge(fallback_payload)
            if fb_status >= 400 or not (fb_body.get("transaction") or {}).get("url"):
                raise HTTPException(
                    status_code=502,
                    detail={
                        "message": "Tap fallback charge creation failed",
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

    @app.get("/api/v1/orders", tags=["Orders & Checkout"], summary="List recent orders")
    async def list_orders(limit: int = Query(default=20, ge=1, le=100)) -> dict[str, Any]:
        return {"orders": store.list_recent(limit=limit)}

    @app.get("/api/v1/orders/{order_id}", tags=["Orders & Checkout"], summary="Retrieve order and split payloads")
    async def get_order(order_id: str) -> dict[str, Any]:
        order = store.get(order_id)
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        return {"order": order}

    @app.get(
        "/api/v1/orders/{order_id}/verify",
        tags=["Orders & Checkout"],
        summary="Fetch latest charge state from Tap (GET /v2/charges/{id})",
    )
    async def verify_order_from_tap(
        order_id: str,
        tap_id: str | None = Query(default=None, description="Tap charge ID passed on redirect"),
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

    async def _handle_tap_webhook(payload: dict[str, Any], incoming_hash: str | None) -> dict[str, Any]:
        if not verify_tap_webhook(payload, incoming_hash, settings.tap_secret_key):
            raise HTTPException(status_code=401, detail="Invalid Tap webhook hashstring signature")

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
        summary="Receive and verify Tap webhook (HMAC-SHA256 hashstring)",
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
        summary="Sign and dispatch a test webhook event for an order",
    )
    async def simulate_signed_webhook(
        order_id: str,
        status_override: str | None = Query(default=None, description="Defaults to CAPTURED if order is INITIATED"),
    ) -> dict[str, Any]:
        order = store.get(order_id)
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        latest = order.get("latest_tap_charge") or {}
        target_status = status_override or ("CAPTURED" if order["status"] == "INITIATED" else order["status"])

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
        return {"webhook_ack": ack, "signed_hashstring": signed_hash, "order": store.get(order_id)}

    return app


app = create_app()
