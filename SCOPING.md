# Souqna on Tap: scoping plan

Prepared by Abdullah Alqahtani for Souqna and Tap's integration team, December 2026.
Web version (English and Arabic): https://souqnatab.duckdns.org/scoping

Souqna wants to take payments for 300 home chefs, keep a commission, and pay each chef their share, live in 6 weeks. This plan says what we will build, what we will not, and who does what each week.

## 1. What the founder asked for, and our answer

| Request | Answer | What we do |
|---|---|---|
| mada, Apple Pay, cards and Tabby | Yes | All four through one Tap integration. Apple Pay needs Souqna's domain verified. Tabby needs approval from Tabby through Tap and has a 10 SAR minimum. |
| 15% commission, 20% on catering | Yes | Souqna's server sets the rate per order from the dish category. One chef and one category per order. |
| Split each payment between Souqna and the chef | Yes | Tap Marketplace. Each chef is a destination. Every charge carries the chef's amount, and Tap routes it to the chef's wallet. |
| Tap fees come out of the chef's share | Yes | Tap takes its fee from Souqna's side of the split. So Souqna sends the chef's amount after deducting the fee, and keeps exactly 15% or 20%. |
| Chefs get their money the same day | Change | Tap pays out on a schedule, not the same day (in Saudi Arabia about 3 working days for mada and 5 for cards). The chef sees the earning in their app the moment the customer pays, and the bank transfer follows. |
| Some chefs have no CR | Change | Every chef must pass Tap's KYC before receiving money. A chef without a CR can register with a freelance document and an IBAN in their own name, to be confirmed with Tap compliance in week 1. |
| Save card numbers for Souqna Plus | No | Storing card numbers puts Souqna under full PCI DSS. Tap saves the card instead. Souqna keeps only Tap's customer, card and agreement ids and charges the monthly renewal with them. |
| Launch in 6 weeks | Change | The build fits in 6 weeks. Approving 300 chefs may not, so we launch with the chefs already approved and add the rest in waves. |

## 2. Questions for the first call

The answers change the build or the timeline, so we ask them before anything else.

1. How many chefs have a CR, how many have a freelance document, and how many have neither?
2. Does every chef have a Saudi IBAN in their own name?
3. Is the commission on the food price only, or also on delivery? Does it include VAT?
4. Who pays when an order is refunded: the chef, Souqna, or it depends on the reason?
5. Souqna Plus: price, billing day, free trial, and what happens when a renewal fails?
6. Expected orders per month and average order value, for daily dishes and for catering.
7. Does Souqna already have a Tap account, and is Marketplace enabled on it?

## 3. Scope

**In scope for launch**

- Checkout with mada, Apple Pay, Visa, Mastercard and Tabby
- Split per order: chef amount to the chef, commission to Souqna
- 15% and 20% commission by dish category
- Chef onboarding and KYC through Tap
- Payment confirmation by API and signed webhook
- Full and partial refunds
- Souqna Plus monthly renewal on a card saved by Tap
- Chef earnings view and a daily reconciliation report

**Out of scope for launch**

- Same-day payouts to chefs
- Orders with more than one chef
- Storing card numbers at Souqna
- Chefs paid outside Tap (cash or manual transfer)
- Currencies other than SAR
- Delivery fees and driver payouts
- Tamara, STC Pay and other methods

## 4. How the money moves

A customer orders a 200 SAR kabsa and pays with mada.

```mermaid
flowchart LR
    C[Customer pays 200.00] --> T[Tap: one charge<br/>chef is the destination]
    T --> K[Chef's wallet 165.97]
    T --> S[Souqna's wallet 34.03]
    S --> F[Tap fee 4.03]
    S --> N[Souqna keeps 30.00]
```

Tap transfers each wallet to its owner's bank account on the payout schedule. Souqna keeps exactly 15%, and the chef carries the fee.

| 200 SAR order | mada, daily dish | Card, daily dish | Card, catering |
|---|--:|--:|--:|
| Commission | 30.00 (15%) | 30.00 (15%) | 40.00 (20%) |
| Tap fee incl. 15% VAT | 4.03 | 7.48 | 7.48 |
| **Chef receives** | **165.97** | **162.52** | **152.52** |

Fees here are examples (mada 1.75%, cards 2.75% + 1 SAR). The real rates come from Souqna's Tap agreement. All amounts are calculated in halalas, so the three parts always add up to the total.

## 5. The 6 weeks

| Week | Souqna | Tap | Done when |
|---|---|---|---|
| 1 | Answer the call questions. Group chefs by document type. Collect IBANs. | Enable Marketplace, issue keys, confirm KYC rules for chefs without a CR, confirm payout schedule and Tabby. | Keys in hand and the KYC checklist agreed |
| 2 | Build checkout, split and webhook on the sandbox. Start onboarding the first 100 chefs. | Review KYC as it arrives. Verify the Apple Pay domain. | A sandbox order splits correctly end to end |
| 3 | Refunds, Souqna Plus renewals, chef earnings view. Onboard the next 100 chefs. | Keep reviewing KYC. Enable saved cards for renewals. | Refund and renewal pass on the sandbox |
| 4 | Daily reconciliation report. Onboard the last 100 chefs. | Clear rejected documents with chefs. | The report matches Tap's transfers |
| 5 | Test with live keys: small real payments with each method, one refund, one payout to a real IBAN. | Watch the first live transactions and payouts. | Money reaches a chef's bank account |
| 6 | Launch with approved chefs. Chefs not yet approved stay hidden until they pass. | Support on launch days. | Live orders, no failed splits |

The risk to the date is chef approval, not the code. That is why onboarding starts in week 2, alongside the build.

## 6. Assumptions

- Tap enables Marketplace on Souqna's account in week 1.
- Fee rates in this plan are examples until the Tap agreement is signed.
- One chef per order, so each order has exactly one destination.
- The customer chooses the payment method before paying, so the fee is known when the split is set. If the card turns out different, Souqna reconciles the difference.
- Refund policy, and who carries the fee on a refund, is Souqna's decision in week 1.

## 7. Tap calls behind each part

| Part | Tap API |
|---|---|
| Chef onboarding | `POST /v3/lead` (retailer), then `POST /v3/connect/account`, which returns the chef's destination id |
| Order payment with split | `POST /v2/charges` with `destinations.destination[0] = {id, amount, currency}` |
| Confirm payment | `GET /v2/charges/{id}` and the `hashstring` signed webhook |
| Refund | `POST /v2/refunds` |
| Souqna Plus first payment | `POST /v2/charges` with `save_card: true`, `customer_initiated: true` |
| Souqna Plus renewal | `POST /v2/tokens` with `saved_card`, then `POST /v2/charges` with `customer_initiated: false` and `payment_agreement.id` |

---

# سوقنا على Tap: خطة العمل

إعداد عبدالله القحطاني لفريق سوقنا وفريق التكامل في Tap، ديسمبر 2026.

تريد سوقنا استقبال المدفوعات لـ 300 شيف منزلي، وأخذ عمولتها، وتحويل نصيب كل شيف له، والإطلاق خلال 6 أسابيع. هذه الخطة توضح ما سننفذه وما لن ننفذه، ومن يفعل ماذا كل أسبوع.

## 1. طلبات المؤسس وجوابنا عليها

| الطلب | الجواب | ما سنفعله |
|---|---|---|
| مدى و Apple Pay والبطاقات وتابي | نعم | الأربعة عبر تكامل واحد مع Tap. يحتاج Apple Pay توثيق نطاق سوقنا، وتابي يحتاج موافقة تابي عبر Tap وحده الأدنى 10 ريال. |
| عمولة 15% و 20% على الضيافة | نعم | يحدد خادم سوقنا النسبة لكل طلب حسب نوع الطبق. كل طلب من شيف واحد وفئة واحدة. |
| تقسيم كل دفعة بين سوقنا والشيف | نعم | عبر Tap Marketplace. كل شيف وجهة، وكل عملية دفع تحمل مبلغ الشيف فيحوله Tap إلى محفظته. |
| رسوم Tap تخصم من نصيب الشيف | نعم | يأخذ Tap رسومه من جهة سوقنا، لذلك ترسل سوقنا مبلغ الشيف بعد خصم الرسوم وتبقى لها 15% أو 20% بالضبط. |
| وصول المال للشيف في نفس اليوم | تعديل | يحول Tap المبالغ حسب جدول وليس في نفس اليوم (في السعودية تقريبا 3 أيام عمل لمدى و 5 للبطاقات). يرى الشيف أرباحه في تطبيقه لحظة الدفع ثم يصل التحويل البنكي. |
| بعض الطهاة بدون سجل تجاري | تعديل | كل شيف يجب أن يجتاز تحقق Tap قبل استلام أي مبلغ. الشيف بدون سجل يسجل بوثيقة العمل الحر وآيبان باسمه، ونؤكد ذلك مع Tap في الأسبوع الأول. |
| حفظ أرقام البطاقات لسوقنا بلس | لا | حفظ أرقام البطاقات يلزم سوقنا بمعيار PCI DSS كاملا. يحفظ Tap البطاقة، وتحتفظ سوقنا بمعرفات العميل والبطاقة والاتفاقية فقط. |
| الإطلاق خلال 6 أسابيع | تعديل | البناء ينتهي خلال 6 أسابيع، لكن اعتماد 300 شيف قد لا ينتهي. نطلق بالمعتمدين ونضيف الباقين على دفعات. |

## 2. أسئلة المكالمة الأولى

1. كم شيفا لديه سجل تجاري، وكم لديه وثيقة عمل حر، وكم ليس لديه أي منهما؟
2. هل لدى كل شيف آيبان سعودي باسمه؟
3. هل العمولة على سعر الطعام فقط أم على التوصيل أيضا؟ وهل تشمل الضريبة؟
4. من يتحمل الاسترجاع: الشيف أم سوقنا أم حسب السبب؟
5. سوقنا بلس: السعر، يوم الخصم، الفترة المجانية، وماذا يحدث إذا فشل التجديد؟
6. عدد الطلبات الشهري المتوقع ومتوسط قيمة الطلب.
7. هل لدى سوقنا حساب Tap، وهل خدمة Marketplace مفعلة عليه؟

## 3. النطاق

**داخل نطاق الإطلاق:** الدفع بمدى و Apple Pay وفيزا وماستركارد وتابي، تقسيم كل طلب بين الشيف وسوقنا، عمولة 15% و 20%، تسجيل الطهاة والتحقق منهم عبر Tap، تأكيد الدفع وإشعار موقع، الاسترجاع الكامل والجزئي، تجديد سوقنا بلس ببطاقة محفوظة لدى Tap، شاشة أرباح الشيف وتقرير مطابقة يومي.

**خارج نطاق الإطلاق:** التحويل في نفس اليوم، الطلب من أكثر من شيف، حفظ أرقام البطاقات لدى سوقنا، الدفع للطهاة خارج Tap، عملات غير الريال، رسوم التوصيل والمناديب، تمارا و STC Pay.

## 4. الأسابيع الستة

| الأسبوع | سوقنا | Tap | ينتهي عندما |
|---|---|---|---|
| 1 | الإجابة عن الأسئلة، تصنيف الطهاة، جمع الآيبان | تفعيل Marketplace والمفاتيح وتأكيد شروط التحقق وجدول التحويل وتابي | المفاتيح جاهزة وقائمة التحقق متفق عليها |
| 2 | بناء الدفع والتقسيم والإشعارات، تسجيل أول 100 شيف | مراجعة التحقق، توثيق Apple Pay | طلب تجريبي ينقسم بشكل صحيح |
| 3 | الاسترجاع وتجديد سوقنا بلس وأرباح الشيف، تسجيل 100 شيف | متابعة التحقق، تفعيل حفظ البطاقات | الاسترجاع والتجديد يعملان |
| 4 | تقرير المطابقة، تسجيل آخر 100 شيف | حل الوثائق المرفوضة | التقرير يطابق تحويلات Tap |
| 5 | اختبار بالمفاتيح الحية ودفعات صغيرة حقيقية | متابعة أول العمليات الحية | وصول المبلغ لحساب الشيف |
| 6 | الإطلاق بالطهاة المعتمدين | الدعم في أيام الإطلاق | طلبات حية بدون تقسيم فاشل |

الخطر على الموعد هو اعتماد الطهاة وليس البرمجة، لذلك يبدأ التسجيل في الأسبوع الثاني بالتوازي مع البناء.
