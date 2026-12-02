import json
from pathlib import Path
from fastapi.testclient import TestClient
import httpx
import pytest

from app.config import Settings
from app.main import create_app
from app.split import calculate_split
from app.tap import build_tap_hash_input, compute_tap_hashstring, verify_tap_webhook


def test_regular_200_sar_mada_split_exact_halalas():
    split = calculate_split(amount_sar=200.00, category="regular", payment_method="mada")
    assert split["halalas"]["total"] == 20000
    assert split["halalas"]["souqna_commission"] == 3000  # 30.00 SAR (15%)
    assert split["halalas"]["tap_fee_excl_vat"] == 350    # 3.50 SAR (1.75%)
    assert split["halalas"]["tap_fee_vat"] == 53          # 0.53 SAR (15% VAT on fee)
    assert split["halalas"]["tap_fee_total"] == 403       # 4.03 SAR
    assert split["halalas"]["chef_net"] == 16597          # 165.97 SAR
    assert split["chef_net_sar"] == 165.97
    # Proof: Master wallet remainder minus Tap fee equals Souqna's exact 30.00 SAR commission
    assert split["halalas"]["master_wallet_gross_remainder"] - split["halalas"]["tap_fee_total"] == 3000


def test_catering_200_sar_visa_split_exact_halalas():
    split = calculate_split(amount_sar=200.00, category="catering", payment_method="visa_mc")
    assert split["halalas"]["total"] == 20000
    assert split["halalas"]["souqna_commission"] == 4000  # 40.00 SAR (20%)
    assert split["halalas"]["tap_fee_excl_vat"] == 650    # 5.50 + 1.00 = 6.50 SAR
    assert split["halalas"]["tap_fee_vat"] == 98          # 0.98 SAR
    assert split["halalas"]["tap_fee_total"] == 748       # 7.48 SAR
    assert split["halalas"]["chef_net"] == 15252          # 152.52 SAR
    assert split["chef_net_sar"] == 152.52
    assert split["halalas"]["master_wallet_gross_remainder"] - split["halalas"]["tap_fee_total"] == 4000


@pytest.mark.parametrize("amount", [27.35, 99.99, 143.17, 680.00, 1250.55, 3999.90])
def test_zero_float_drift_halala_conservation(amount: float):
    for category in ("regular", "catering"):
        for rail in ("mada", "visa_mc", "apple_pay", "tabby"):
            s = calculate_split(amount_sar=amount, category=category, payment_method=rail)
            h = s["halalas"]
            assert h["chef_net"] + h["souqna_commission"] + h["tap_fee_total"] == h["total"]
            assert h["master_wallet_gross_remainder"] == h["souqna_commission"] + h["tap_fee_total"]


def test_rejects_tiny_order_where_fixed_fee_exceeds_chef_share():
    with pytest.raises(ValueError):
        calculate_split(amount_sar=1.00, category="catering", payment_method="visa_mc")


def test_tap_webhook_hmac_verification_and_tamper_rejection():
    secret = "sk_test_mock_secret_123"
    payload = {
        "id": "chg_TS012345",
        "amount": 200,
        "currency": "SAR",
        "status": "CAPTURED",
        "reference": {"gateway": "123456", "payment": "987654"},
        "transaction": {"created": "1764700000000"},
    }
    expected_raw = (
        "x_idchg_TS012345x_amount200.00x_currencySAR"
        "x_gateway_reference123456x_payment_reference987654"
        "x_statusCAPTUREDx_created1764700000000"
    )
    assert build_tap_hash_input(payload) == expected_raw
    sig = compute_tap_hashstring(payload, secret)
    assert verify_tap_webhook(payload, sig, secret) is True

    tampered = {**payload, "amount": 10.00}
    assert verify_tap_webhook(tampered, sig, secret) is False
    assert verify_tap_webhook(payload, "deadbeef", secret) is False


def test_e2e_checkout_with_1172_fallback_verify_and_signed_webhook(tmp_path: Path):
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and request.url.path.endswith("/charges"):
            body = json.loads(request.content.decode())
            calls.append(body)
            if "destinations" in body:
                return httpx.Response(
                    400,
                    json={"errors": [{"code": "1172", "description": "Destination id is invalid"}]},
                )
            return httpx.Response(
                200,
                json={
                    "id": "chg_TS_FALLBACK_01",
                    "status": "INITIATED",
                    "amount": body["amount"],
                    "currency": "SAR",
                    "metadata": body["metadata"],
                    "reference": {"gateway": "gw_1", "payment": "pay_1", "order": body["reference"]["order"]},
                    "transaction": {
                        "created": "1764700001111",
                        "url": "https://checkout.tap.company/?token=test_token",
                    },
                },
            )
        if request.method == "GET" and "/charges/" in request.url.path:
            return httpx.Response(
                200,
                json={
                    "id": "chg_TS_FALLBACK_01",
                    "status": "CAPTURED",
                    "amount": 200.0,
                    "currency": "SAR",
                    "source": {"payment_method": "MADA"},
                    "card": {"brand": "MADA"},
                    "reference": {"gateway": "gw_1", "payment": "pay_1"},
                    "transaction": {"created": "1764700001111"},
                },
            )
        return httpx.Response(404)

    settings = Settings(
        _env_file=None,  # keep the test independent of the local .env
        tap_secret_key="sk_test_unit_key",
        strict_destinations=False,
        database_path=str(tmp_path / "test.db"),
    )
    app = create_app(settings_override=settings, tap_transport=httpx.MockTransport(handler))
    client = TestClient(app)

    # 1. Create checkout -> first call includes destinations[165.97], second falls back cleanly
    res = client.post(
        "/api/v1/orders/checkout",
        json={"dish_id": "dish_kabsa", "quantity": 1, "payment_method": "mada"},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["split_mode"] == "sandbox_fallback_pending_marketplace_key"
    assert data["checkout_url"].startswith("https://checkout.tap.company/")
    assert len(calls) == 2
    assert calls[0]["destinations"]["destination"][0] == {
        "id": "dest_chef_noura_01",
        "amount": 165.97,
        "currency": "SAR",
    }

    order_id = data["order_id"]

    # 2. Verify via GET /v2/charges/{id}
    v_res = client.get(f"/api/v1/orders/{order_id}/verify?tap_id=chg_TS_FALLBACK_01")
    assert v_res.status_code == 200
    assert v_res.json()["order"]["paid"] is True
    assert v_res.json()["order"]["status"] == "CAPTURED"

    # 3. Verify genuine HMAC-SHA256 webhook
    wh_payload = {
        "id": "chg_TS_FALLBACK_01",
        "amount": 200,
        "currency": "SAR",
        "status": "CAPTURED",
        "metadata": {"order_id": order_id},
        "reference": {"gateway": "gw_1", "payment": "pay_1", "order": order_id},
        "transaction": {"created": "1764700001111"},
    }
    bad_wh = client.post("/api/v1/webhooks/tap", json=wh_payload, headers={"hashstring": "invalid"})
    assert bad_wh.status_code == 401

    good_sig = compute_tap_hashstring(wh_payload, "sk_test_unit_key")
    ok_wh = client.post("/api/v1/webhooks/tap", json=wh_payload, headers={"hashstring": good_sig})
    assert ok_wh.status_code == 200
    assert ok_wh.json()["verified"] is True

    # 4. Docs & UI routes render 200
    assert client.get("/").status_code == 200
    assert client.get("/scoping").status_code == 404  # the plan ships as a PDF, not a page
    assert client.get("/console").status_code == 200
    assert client.get("/scalar").status_code == 200
    assert client.get("/docs").status_code == 200
