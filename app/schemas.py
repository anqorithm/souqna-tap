from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field
from app.catalog import OrderCategory, PaymentMethodId


class CustomerInput(BaseModel):
    first_name: str = Field(default="Sara", description="Customer first name")
    last_name: str = Field(default="AlQahtani", description="Customer last name")
    email: str = Field(default="sara.qahtani@souqna.sa", description="Customer email")
    country_code: str = Field(default="966", description="Dialing code without '+'")
    phone: str = Field(default="500000001", description="Local mobile number")


class SplitPreviewRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"dish_id": "dish_kabsa", "quantity": 1, "payment_method": "mada"},
                {"dish_id": "dish_majlis_catering", "quantity": 1, "payment_method": "visa_mc"},
            ]
        }
    )

    dish_id: str = Field(default="dish_kabsa", description="Dish ID from GET /api/v1/catalog")
    quantity: int = Field(default=1, ge=1, le=20, description="Order quantity")
    payment_method: PaymentMethodId = Field(default="mada", description="Payment rail used for fee calculation")


class CustomSplitMathRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"amount_sar": 200.00, "category": "regular", "payment_method": "mada"},
                {"amount_sar": 1250.00, "category": "catering", "payment_method": "visa_mc"},
            ]
        }
    )

    amount_sar: float = Field(default=200.00, gt=5.0, description="Order total in SAR")
    category: OrderCategory = Field(default="regular", description="regular (15%) or catering (20%)")
    payment_method: PaymentMethodId = Field(default="mada", description="Payment rail")


class CheckoutRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "dish_id": "dish_kabsa",
                    "quantity": 1,
                    "payment_method": "mada",
                    "save_card_for_souqna_plus": False,
                    "customer": {
                        "first_name": "Sara",
                        "last_name": "AlQahtani",
                        "email": "sara.qahtani@souqna.sa",
                        "country_code": "966",
                        "phone": "500000001",
                    },
                }
            ]
        }
    )

    dish_id: str = Field(default="dish_kabsa", description="Selected dish ID")
    quantity: int = Field(default=1, ge=1, le=20, description="Quantity")
    payment_method: PaymentMethodId = Field(default="mada", description="Selected payment rail")
    save_card_for_souqna_plus: bool = Field(
        default=False,
        description="Pass save_card=true on Tap CIT charge to vault card token for Souqna Plus MIT renewals",
    )
    customer: CustomerInput = Field(default_factory=CustomerInput)


class HalalaBreakdown(BaseModel):
    total: int
    souqna_commission: int
    souqna_commission_excl_vat: int
    souqna_commission_vat: int
    tap_fee_excl_vat: int
    tap_fee_vat: int
    tap_fee_total: int
    chef_net: int
    master_wallet_gross_remainder: int


class SplitBreakdown(BaseModel):
    currency: str = "SAR"
    category: OrderCategory
    commission_rate: float
    payment_method: PaymentMethodId
    payment_method_label: str
    halalas: HalalaBreakdown
    total_sar: float
    souqna_commission_sar: float
    souqna_commission_excl_vat_sar: float
    souqna_commission_vat_sar: float
    tap_fee_excl_vat_sar: float
    tap_fee_vat_sar: float
    tap_fee_total_sar: float
    chef_net_sar: float
    master_wallet_gross_remainder_sar: float


class CheckoutResponse(BaseModel):
    order_id: str
    charge_id: str
    split_mode: Literal["live_destinations", "sandbox_fallback_pending_marketplace_key"]
    checkout_url: str = Field(description="Tap hosted 3DS payment URL (https://checkout.tap.company/...)")
    split: SplitBreakdown
    order: dict[str, Any]


class WebhookAckResponse(BaseModel):
    received: bool
    verified: bool
    order_id: str | None = None
    status: str | None = None
