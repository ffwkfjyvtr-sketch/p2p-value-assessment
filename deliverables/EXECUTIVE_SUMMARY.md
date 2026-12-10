# €4.1M a year of recurring value, plus a €6.7M one-time cash release

Process mining on one year of SAP purchasing data (251,352 PO items, €994.4M of spend, 1,955 vendors, 1.59M events) shows a largely manual process: 13% of internal activities are automated, 96% of invoices are recorded by hand and only 64% of items run without rework or a payment block. Seven levers are worth €4.1M a year in the base case (range €1.7M to €8.1M).

| Recurring value / yr | One-time cash | Payback | 3-yr NPV |
|---|---|---|---|
| €4.1M | €6.7M | 4 months | €6.6M |

## What the data shows

- **Manual invoice handling is the biggest lever.** 219,190 invoices were keyed by hand.
- **After-the-fact buying is concentrated.** €48.9M of spend was invoiced before a PO existed; 83% of it sits in Logistics, Marketing, Others and Real Estate.
- **Payments are mistimed both ways.** 28% of value is paid early (tying up cash) and 64% late against assumed net-60 terms; under 1% is paid inside a 10-day discount window.
- **Friction is concentrated in few vendors.** 29 of 1,663 vendors cause half of all rework and payment-block touches.

## Value by lever (€ a year)

| Lever | Conservative | Base | Optimistic |
|---|---:|---:|---:|
| Automate manual invoice recording | €0.5M | €1.3M | €2.8M |
| Stop after-the-fact (maverick) purchasing | €0.4M | €1.2M | €2.7M |
| Pay on due date, not early (working capital) | €0.4M | €0.5M | €0.6M |
| Capture early-payment discounts | €0.0M | €0.4M | €0.6M |
| Reduce PO rework (price/qty changes, cancellations) | €0.1M | €0.3M | €0.6M |
| Auto-release payment blocks within tolerance | €0.1M | €0.3M | €0.5M |
| Eliminate late payments | €0.0M | €0.1M | €0.2M |
| **Total** | €1.7M | **€4.1M** | €8.1M |

## What to do: five quick wins carry 60% of the value

- **Wave 1 (0-3 months):** fix the payment run: pay on the due date, prioritise discount invoices, auto-release payment blocks within tolerance.
- **Wave 2 (3-6 months):** flag invoices that arrive before a PO and route requesters to catalogues, starting with Logistics and Marketing.
- **Wave 3 (6-12 months):** e-invoicing for top-volume vendors; fix catalogue prices for the 29 highest-friction vendors.

## Next step

Validate three swing assumptions with the customer (cost per manual touch, actual payment terms, maverick price leakage), then pilot wave 1 in one company code for 90 days.

_Data: BPI Challenge 2019 (van Dongen, 4TU.ResearchData), real anonymised SAP data. Volumes are measured; labour cost, payment terms, discount availability and price leakage are labelled assumptions. Business-case costs are illustrative (€600k one-time, €350k/yr). Portfolio project; code and live Excel model in the repository._
