# Founder questions for the walkthrough

In the 15-minute session Tap will play Souqna's founder. These are the pushbacks I expect and how I'd answer them.

## "Why can't we keep the card numbers ourselves? It makes renewals easy."

I get it, you want Souqna Plus renewals to just work. The moment a card number touches Souqna's servers, even encrypted, Souqna falls under full PCI DSS: audits, key management, quarterly scans. That alone would blow the 6 weeks.

Tap already does this for you. On the first payment we send `save_card: true`, Tap keeps the card and gives back a customer id, a card id and a payment agreement id. Each month Souqna makes a token from the saved card and charges it with `customer_initiated: false`. Renewals stay one click, and Souqna never holds a card number.

## "I promised my chefs their money the same day."

Fair, home chefs live on daily cash flow. Two things stand in the way. A chef's payouts stay locked until Tap approves their KYC, and Tap pays out on a schedule (in Saudi Arabia about 3 working days for mada and 5 for cards), not the same day.

What we can do: the moment the payment is confirmed, the chef sees the earning in their app, so they know the money is coming and can cook with confidence. The transfer to their IBAN follows automatically. If faster payouts matter enough, we ask Tap's commercial team in week 1 what is possible.

Souqna should not collect everything into its own bank account and pay chefs by hand. That makes Souqna a payment intermediary without a licence.

## "Half of our chefs have no commercial registration."

Requiring a CR would cut a big part of your supply. Every chef still has to pass Tap's KYC before receiving money. A chef without a CR can register with a freelance document and an IBAN in their own name. I'd confirm the exact document list with Tap compliance in week 1, and we start onboarding in week 2 so approvals run alongside the build.

## "Tap's fee has to come out of the chef's share. My 15% is tight."

That's what the split does. Tap takes its fee from Souqna's side, so we deduct the fee from the chef's amount before sending it. On a 200 SAR mada order: commission 30.00, Tap fee 4.03, chef 165.97. Souqna's wallet holds 34.03, Tap takes its 4.03, and Souqna keeps exactly 30.00.

One design choice matters here: the customer picks the payment method on Souqna's page, so we know the fee before we create the charge. mada costs less than a credit card, so the chef's amount depends on it.

## "Can we really launch in 6 weeks?"

The code, yes. The risk is approving 300 chefs, which depends on their documents. So we launch with the chefs already approved, keep the rest hidden until they pass, and add them in waves. Nobody gets paid through a workaround.
