from typing import Any, Literal
from pydantic import BaseModel, Field
from app.catalog import OrderCategory, PaymentMethodId


class CustomerInput(BaseModel):
    first_name: str = Field(default="Sara", examples=["Sara"])
    last_name: str = Field(default="AlQahtani", examples=["AlQahtani"])
    email: str = Field(default="sara.qahtani@souqna.sa", examples=["sara.qahtani@souqna.sa"])
    country_code: str = Field(default="966", examples=["966"])
    phone: str = Field(default="500000001", examples=["500000001"])


class SplitPreviewRequest(BaseModel):
    dish_id: str = Field(default="dish_kabsa", description="Dish identifier from GET /api/v1/catalog")
    quantity: int = Field(default=1, ge=1, le=20, description="Number of trays/orders")
    payment_method: PaymentMethodId = Field(
        default="mada",
        description="Expected KSA payment rail used to calculate Tap's MDR + 15% VAT absorbed by the chef",
    )


class CustomSplitMathRequest(BaseModel):
    amount_sar: float = Field(default=200.00, gt=5.0, examples=[200.00], description="Gross order total in SAR")
    category: OrderCategory = Field(default="regular", description="'regular' (15% commission) or 'catering' (20% commission)")
    payment_method: PaymentMethodId = Field(default="mada", description="KSA payment method rail")


class CheckoutRequest(BaseModel):
    dish_id: str = Field(default="dish_kabsa", examples=["dish_kabsa"])
    quantity: int = Field(default=1, ge=1, le=20, examples=[1])
    payment_method: PaymentMethodId = Field(default="mada", examples=["mada"])
    save_card_for_souqna_plus: bool = Field(
        default=False,
        description="If true, sets save_card=true on the Tap CIT charge to vault a tokenized card (cus_, car_, payment_agreement.id) without storing PANs on Souqna.",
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
    checkout_url: str = Field(description="Redirect customer here (https://checkout.tap.company/...) to complete payment")
    split: SplitBreakdown
    order: dict[str, Any]


class WebhookAckResponse(BaseModel):
    received: bool
    verified: bool
    order_id: str | None = None
    status: str | None = None
