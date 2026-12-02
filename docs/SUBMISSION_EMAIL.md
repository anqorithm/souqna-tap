# Submission email

**To:** Donny Kurien
**Cc:** d.kurien@tap.company
**Subject:** Re: Souqna assignment, Abdullah Alqahtani

Hi Donny,

Thanks for the assignment, I enjoyed this one. Here is my submission.

Live site: https://souqnatab.duckdns.org

- Scoping plan: attached as a PDF, in English and Arabic (also in the repo under docs/)
- The integration: pick a dish at https://souqnatab.duckdns.org and pay with the mada test card (4464 0400 0000 0007, 01/39, CVV 100)
- Every order with its split and the exact Tap payloads: https://souqnatab.duckdns.org/console
- Code: https://github.com/anqorithm/souqna-tap

The checkout creates one Tap charge with the chef as a destination, and Tap returns the split on the charge (165.97 SAR to the chef on a 200 SAR mada order, Souqna keeps exactly 15% after Tap's fee). Since my test key can't create destinations, I used a destination from Tap's public test marketplace; the README explains this. Payment is confirmed by reading the charge back from Tap and by checking the signed webhook.

Looking forward to walking you through it.

Best,
Abdullah Alqahtani
