import hashlib
import hmac
from typing import Any
import httpx
from app.catalog import PaymentMethodId

THREE_DECIMAL_CURRENCIES = {"BHD", "KWD", "OMR", "JOD"}


def build_tap_hash_input(charge_payload: dict[str, Any]) -> str:
    """
    Builds Tap Payments' canonical Charges webhook signature input string:
      x_id{id}x_amount{amount}x_currency{currency}x_gateway_reference{gateway}
      x_payment_reference{payment}x_status{status}x_created{created}
    Ref: https://developers.tap.company/docs/webhook
    """
    currency = str(charge_payload.get("currency") or "SAR").upper()
    decimals = 3 if currency in THREE_DECIMAL_CURRENCIES else 2
    formatted_amount = f"{float(charge_payload.get('amount') or 0):.{decimals}f}"

    ref = charge_payload.get("reference") or {}
    txn = charge_payload.get("transaction") or {}

    gateway_ref = ref.get("gateway") or ""
    payment_ref = ref.get("payment") or ""
    created = txn.get("created") or ""

    return (
        f"x_id{charge_payload.get('id') or ''}"
        f"x_amount{formatted_amount}"
        f"x_currency{currency}"
        f"x_gateway_reference{gateway_ref}"
        f"x_payment_reference{payment_ref}"
        f"x_status{charge_payload.get('status') or ''}"
        f"x_created{created}"
    )


def compute_tap_hashstring(charge_payload: dict[str, Any], secret_key: str) -> str:
    raw_input = build_tap_hash_input(charge_payload)
    return hmac.new(
        secret_key.encode("utf-8"),
        raw_input.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_tap_webhook(
    charge_payload: dict[str, Any],
    incoming_hash_header: str | None,
    secret_key: str,
) -> bool:
    if not incoming_hash_header or not secret_key:
        return False
    expected = compute_tap_hashstring(charge_payload, secret_key)
    incoming = incoming_hash_header.strip().lower()
    return hmac.compare_digest(expected, incoming)


def infer_payment_method_from_charge(tap_charge: dict[str, Any]) -> PaymentMethodId | None:
    source = tap_charge.get("source") or {}
    card = tap_charge.get("card") or {}
    raw = f"{source.get('payment_method') or ''} {card.get('brand') or ''}".upper()
    if "MADA" in raw:
        return "mada"
    if "TABBY" in raw:
        return "tabby"
    if "APPLE" in raw:
        return "apple_pay"
    if any(k in raw for k in ("VISA", "MASTERCARD", "AMEX")):
        return "visa_mc"
    return None


class TapClient:
    def __init__(self, api_base: str, secret_key: str, transport: httpx.AsyncBaseTransport | None = None):
        self.api_base = api_base.rstrip("/")
        self.secret_key = secret_key
        self._transport = transport

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def create_charge(self, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        async with httpx.AsyncClient(timeout=20.0, transport=self._transport) as client:
            resp = await client.post(
                f"{self.api_base}/charges",
                headers=self._headers(),
                json=payload,
            )
            return resp.status_code, resp.json()

    async def retrieve_charge(self, charge_id: str) -> tuple[int, dict[str, Any]]:
        async with httpx.AsyncClient(timeout=20.0, transport=self._transport) as client:
            resp = await client.get(
                f"{self.api_base}/charges/{charge_id}",
                headers=self._headers(),
            )
            return resp.status_code, resp.json()
