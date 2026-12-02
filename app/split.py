from decimal import Decimal, ROUND_HALF_UP
from app.catalog import COMMISSION_RATES, KSA_VAT_RATE, PAYMENT_METHODS, OrderCategory, PaymentMethodId


def round_half_up(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def to_halalas(sar_amount: float | Decimal) -> int:
    dec = Decimal(str(sar_amount))
    halalas = round_half_up(dec * Decimal("100"))
    if halalas <= 0:
        raise ValueError("Order amount must be greater than 0.00 SAR")
    return halalas


def to_sar(halalas: int) -> float:
    return float((Decimal(halalas) / Decimal("100")).quantize(Decimal("0.01")))


def calculate_split(
    amount_sar: float,
    category: OrderCategory,
    payment_method: PaymentMethodId = "mada",
) -> dict:
    """
    Computes the exact marketplace payment split in integer halalas (1 SAR = 100 halalas).

    Tap Marketplace Mechanics:
    - Tap deducts its gateway processing fee (+ 15% KSA VAT on the fee) from the Master (Souqna) wallet.
    - `destinations.destination[0].amount` is credited NET to the chef's destination account.
    - Therefore, to deduct Tap's fee from the chef's share while keeping Souqna's exact 15% / 20% commission:
        chef_net = total - souqna_commission - tap_fee_incl_vat
        master_wallet_gross_remainder = total - chef_net = souqna_commission + tap_fee_incl_vat
      Once Tap deducts `tap_fee_incl_vat` from Souqna's master wallet, Souqna nets exact `souqna_commission`
      down to the single halala.
    """
    if category not in COMMISSION_RATES:
        raise ValueError(f"Unsupported category '{category}'. Choose 'regular' or 'catering'.")
    if payment_method not in PAYMENT_METHODS:
        raise ValueError(f"Unsupported payment_method '{payment_method}'.")

    commission_rate = Decimal(str(COMMISSION_RATES[category]))
    vat_rate = Decimal(str(KSA_VAT_RATE))
    rail = PAYMENT_METHODS[payment_method]
    percent_rate = Decimal(str(rail["percent_rate"]))
    fixed_halalas = int(rail["fixed_halalas"])

    total_h = to_halalas(amount_sar)
    commission_h = round_half_up(Decimal(total_h) * commission_rate)

    # Informational ZATCA VAT inside Souqna's VAT-inclusive commission
    commission_excl_vat_h = round_half_up(Decimal(commission_h) / (Decimal("1") + vat_rate))
    commission_vat_h = commission_h - commission_excl_vat_h

    # Tap gateway MDR + 15% VAT on financial processing fee
    tap_fee_excl_vat_h = round_half_up(Decimal(total_h) * percent_rate) + fixed_halalas
    tap_fee_vat_h = round_half_up(Decimal(tap_fee_excl_vat_h) * vat_rate)
    tap_fee_total_h = tap_fee_excl_vat_h + tap_fee_vat_h

    chef_net_h = total_h - commission_h - tap_fee_total_h
    if chef_net_h <= 0:
        raise ValueError("Order total is too small to cover platform commission and Tap gateway fees.")

    master_gross_h = total_h - chef_net_h

    return {
        "currency": "SAR",
        "category": category,
        "commission_rate": float(commission_rate),
        "payment_method": payment_method,
        "payment_method_label": rail["label"],
        "halalas": {
            "total": total_h,
            "souqna_commission": commission_h,
            "souqna_commission_excl_vat": commission_excl_vat_h,
            "souqna_commission_vat": commission_vat_h,
            "tap_fee_excl_vat": tap_fee_excl_vat_h,
            "tap_fee_vat": tap_fee_vat_h,
            "tap_fee_total": tap_fee_total_h,
            "chef_net": chef_net_h,
            "master_wallet_gross_remainder": master_gross_h,
        },
        "total_sar": to_sar(total_h),
        "souqna_commission_sar": to_sar(commission_h),
        "souqna_commission_excl_vat_sar": to_sar(commission_excl_vat_h),
        "souqna_commission_vat_sar": to_sar(commission_vat_h),
        "tap_fee_excl_vat_sar": to_sar(tap_fee_excl_vat_h),
        "tap_fee_vat_sar": to_sar(tap_fee_vat_h),
        "tap_fee_total_sar": to_sar(tap_fee_total_h),
        "chef_net_sar": to_sar(chef_net_h),
        "master_wallet_gross_remainder_sar": to_sar(master_gross_h),
    }
