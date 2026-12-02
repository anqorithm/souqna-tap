from typing import Literal

OrderCategory = Literal["regular", "catering"]
PaymentMethodId = Literal["mada", "visa_mc", "apple_pay", "tabby"]

COMMISSION_RATES: dict[OrderCategory, float] = {
    "regular": 0.15,   # 15% commission on daily home-cooked dishes
    "catering": 0.20,  # 20% commission on catering & majlis trays
}

KSA_VAT_RATE = 0.15  # 15% KSA VAT (ZATCA)

# Illustrative KSA gateway fee schedules (before 15% VAT on financial service fee).
# Exact commercial MDRs are finalized in Souqna's Tap KSA Merchant Agreement.
PAYMENT_METHODS: dict[PaymentMethodId, dict] = {
    "mada": {
        "id": "mada",
        "label": "mada (Saudi National Debit)",
        "tap_source_id": "src_kw.knet",  # Note: sandbox hosted checkout uses src_all; live KSA mada uses src_sa.mada / src_all
        "percent_rate": 0.0175,
        "fixed_halalas": 0,
        "notes": "Lowest MDR in KSA (~1.75% + 0 SAR); ~70%+ of Saudi debit volume.",
    },
    "visa_mc": {
        "id": "visa_mc",
        "label": "Visa / Mastercard",
        "tap_source_id": "src_card",
        "percent_rate": 0.0275,
        "fixed_halalas": 100,
        "notes": "Standard scheme credit/debit rate (~2.75% + 1.00 SAR).",
    },
    "apple_pay": {
        "id": "apple_pay",
        "label": "Apple Pay (mada / Card Token)",
        "tap_source_id": "src_apple_pay",
        "percent_rate": 0.0275,
        "fixed_halalas": 100,
        "notes": "Underlying rail is mada or Visa/MC; ceiling estimate shown prior to card BIN resolution.",
    },
    "tabby": {
        "id": "tabby",
        "label": "Tabby BNPL (4 Installments)",
        "tap_source_id": "src_tabby.installement",
        "percent_rate": 0.0650,
        "fixed_halalas": 150,
        "notes": "Higher BNPL MDR (~6.5% + 1.50 SAR); recommended for catering orders >= 300 SAR.",
    },
}

DISH_CATALOG: list[dict] = [
    {
        "id": "dish_kabsa",
        "name": "Najdi Lamb Kabsa (Family Tray)",
        "name_ar": "كبسة لحم نجدية — صحن عائلي",
        "category": "regular",
        "price_sar": 200.00,
        "serves": "4–5 guests",
        "prep_time": "90 mins",
        "chef": {
            "id": "chef_noura",
            "name": "Chef Noura Al-Qahtani",
            "kitchen": "Noura Home Kitchen · Riyadh",
            "kyc_type": "Saudi Freelance Certificate (وثيقة العمل الحر · FL-904812)",
            "destination_id": "dest_chef_noura_01",
        },
    },
    {
        "id": "dish_saleeg",
        "name": "Hijazi Saleeg & Duggus Platter",
        "name_ar": "سليق حجازي مع دقس منزلي",
        "category": "regular",
        "price_sar": 120.00,
        "serves": "3–4 guests",
        "prep_time": "75 mins",
        "chef": {
            "id": "chef_tariq",
            "name": "Chef Tariq Al-Harbi",
            "kitchen": "Bait Al-Hijaz · Jeddah",
            "kyc_type": "Saudi Freelance Certificate (وثيقة العمل الحر · FL-772104)",
            "destination_id": "dest_chef_tariq_02",
        },
    },
    {
        "id": "dish_majlis_catering",
        "name": "Riyadh Majlis Catering Feast",
        "name_ar": "وليمة ضيافة مجلس متكاملة",
        "category": "catering",
        "price_sar": 1250.00,
        "serves": "20 guests · Full Catering",
        "prep_time": "24h advance",
        "chef": {
            "id": "chef_maha",
            "name": "Chef Maha Al-Dossari",
            "kitchen": "Maha Catering Studio · Riyadh",
            "kyc_type": "Commercial Registration (سجل تجاري · CR-1010884321)",
            "destination_id": "dest_chef_maha_03",
        },
    },
    {
        "id": "dish_kleija_catering",
        "name": "Saudi Coffee & Kleija Grazing Table",
        "name_ar": "طاولة ضيافة قهوة سعودية وكليجا قصيمية",
        "category": "catering",
        "price_sar": 680.00,
        "serves": "15 guests · Dessert Catering",
        "prep_time": "12h advance",
        "chef": {
            "id": "chef_lulwa",
            "name": "Chef Lulwa Al-Tamimi",
            "kitchen": "Qassim Sweet House · Dammam",
            "kyc_type": "Saudi Freelance Certificate (وثيقة العمل الحر · FL-619320)",
            "destination_id": "dest_chef_lulwa_04",
        },
    },
]

TAP_SANDBOX_TEST_CARDS: list[dict] = [
    {
        "scheme": "mada (3DS · Saudi Debit)",
        "number": "4464040000000007",
        "expiry": "01/39",
        "cvv": "100",
        "expected_status": "CAPTURED",
    },
    {
        "scheme": "Visa (3DS · Credit)",
        "number": "4508750015741019",
        "expiry": "01/39",
        "cvv": "100",
        "expected_status": "CAPTURED",
    },
    {
        "scheme": "Visa (Declined)",
        "number": "4508750015741019",
        "expiry": "05/22",
        "cvv": "100",
        "expected_status": "DECLINED",
    },
]
