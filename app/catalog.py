from typing import Literal

OrderCategory = Literal["regular", "catering"]
PaymentMethodId = Literal["mada", "visa_mc", "apple_pay", "tabby"]

COMMISSION_RATES: dict[OrderCategory, float] = {
    "regular": 0.15,
    "catering": 0.20,
}

KSA_VAT_RATE = 0.15

# Example Saudi fee rates, before the 15% VAT on the fee. Replace with Souqna's signed Tap rates.
PAYMENT_METHODS: dict[PaymentMethodId, dict] = {
    "mada": {
        "id": "mada",
        "label": "mada",
        "label_ar": "مدى",
        "tap_source_id": "src_sa.mada",
        "percent_rate": 0.0175,
        "fixed_halalas": 0,
        "notes": "1.75% + 0 SAR (+15% fee VAT)",
    },
    "visa_mc": {
        "id": "visa_mc",
        "label": "Visa / Mastercard",
        "label_ar": "فيزا / ماستركارد",
        "tap_source_id": "src_card",
        "percent_rate": 0.0275,
        "fixed_halalas": 100,
        "notes": "2.75% + 1.00 SAR (+15% fee VAT)",
    },
    "apple_pay": {
        "id": "apple_pay",
        "label": "Apple Pay",
        "label_ar": "Apple Pay",
        "tap_source_id": "src_apple_pay",
        "percent_rate": 0.0275,
        "fixed_halalas": 100,
        "notes": "2.75% + 1.00 SAR ceiling estimate",
    },
    "tabby": {
        "id": "tabby",
        "label": "Tabby (Split in 4)",
        "label_ar": "تابي (قسمها على 4)",
        "tap_source_id": "src_tabby.installement",
        "percent_rate": 0.0650,
        "fixed_halalas": 150,
        "notes": "6.50% + 1.50 SAR (+15% fee VAT)",
    },
}

DISH_CATALOG: list[dict] = [
    {
        "id": "dish_kabsa",
        "name": "Najdi Lamb Kabsa",
        "name_ar": "كبسة لحم نجدية",
        "subtitle": "Slow-cooked lamb over spiced basmati rice. Serves 4 to 5.",
        "subtitle_ar": "لحم نعيمي مطهو على مهل فوق أرز بسمتي متبل. يكفي 4 إلى 5 أشخاص.",
        "image": "/static/dishes/kabsa.jpg",
        "category": "regular",
        "price_sar": 200.00,
        "serves": "4-5 guests",
        "prep_time": "90 min",
        "chef": {
            "id": "chef_noura",
            "name": "Noura Al-Qahtani",
            "name_ar": "نورة القحطاني",
            "kitchen": "Riyadh · Al Malqa",
            "kitchen_ar": "الرياض · حي الملقا",
            "kyc_type": "Freelance Permit (FL-904812)",
            "kyc_type_ar": "وثيقة عمل حر (FL-904812)",
            "destination_id": "dest_chef_noura_01",
        },
    },
    {
        "id": "dish_saleeg",
        "name": "Hijazi Lamb Saleeg",
        "name_ar": "سليق حجازي باللحم",
        "subtitle": "Creamy milk-simmered rice topped with tender lamb, raisins and nuts.",
        "subtitle_ar": "أرز مطهو بالحليب والسمن يعلوه لحم طري مع الزبيب والمكسرات.",
        "image": "/static/dishes/saleeg.jpg",
        "category": "regular",
        "price_sar": 120.00,
        "serves": "3-4 guests",
        "prep_time": "75 min",
        "chef": {
            "id": "chef_tariq",
            "name": "Tariq Al-Harbi",
            "name_ar": "طارق الحربي",
            "kitchen": "Jeddah · Al Rawdah",
            "kitchen_ar": "جدة · حي الروضة",
            "kyc_type": "Freelance Permit (FL-772104)",
            "kyc_type_ar": "وثيقة عمل حر (FL-772104)",
            "destination_id": "dest_chef_tariq_02",
        },
    },
    {
        "id": "dish_majlis_catering",
        "name": "Majlis Dinner Catering (20 Guests)",
        "name_ar": "ضيافة عشاء مجلس (20 شخص)",
        "subtitle": "Trays of spiced rice with roasted chicken, salads and sides for 20 guests.",
        "subtitle_ar": "صواني أرز متبل مع دجاج مشوي وسلطات ومقبلات تكفي 20 شخصا.",
        "image": "/static/dishes/catering.jpg",
        "category": "catering",
        "price_sar": 1250.00,
        "serves": "20 guests",
        "prep_time": "24h notice",
        "chef": {
            "id": "chef_maha",
            "name": "Maha Catering Kitchen",
            "name_ar": "مطبخ مها للضيافة",
            "kitchen": "Riyadh · Al Olaya",
            "kitchen_ar": "الرياض · حي العليا",
            "kyc_type": "Commercial Reg (CR-1010884321)",
            "kyc_type_ar": "سجل تجاري (CR-1010884321)",
            "destination_id": "dest_chef_maha_03",
        },
    },
    {
        "id": "dish_kleija_catering",
        "name": "Saudi Coffee & Dessert Table",
        "name_ar": "طاولة قهوة سعودية وحلويات",
        "subtitle": "Saudi coffee with cardamom, served with dates and Qassimi kleija for 15 guests.",
        "subtitle_ar": "قهوة سعودية بالهيل تقدم مع التمر والكليجا القصيمية، تكفي 15 شخصا.",
        "image": "/static/dishes/coffee.jpg",
        "category": "catering",
        "price_sar": 680.00,
        "serves": "15 guests",
        "prep_time": "12h notice",
        "chef": {
            "id": "chef_lulwa",
            "name": "Lulwa Al-Tamimi",
            "name_ar": "لولوة التميمي",
            "kitchen": "Dammam · Al Faisaliyah",
            "kitchen_ar": "الدمام · الفيصلية",
            "kyc_type": "Freelance Permit (FL-619320)",
            "kyc_type_ar": "وثيقة عمل حر (FL-619320)",
            "destination_id": "dest_chef_lulwa_04",
        },
    },
]

TAP_SANDBOX_TEST_CARDS: list[dict] = [
    {
        "scheme": "mada (3DS)",
        "number": "4464040000000007",
        "expiry": "01/39",
        "cvv": "100",
        "expected_status": "CAPTURED",
    },
    {
        "scheme": "Visa (3DS)",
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
