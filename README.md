# Purchase-to-Pay Value Assessment: €4.1M a Year from Process Mining

A process-mining **value assessment** of a real SAP purchase-to-pay process, run end to end the way a value engineering team would before a deal: discover the as-is process from the event log, baseline the KPIs, find and size the value levers, stress-test the assumptions, prioritise, and build the business case.

**Data:** [BPI Challenge 2019](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1) is real, anonymised SAP purchasing data from a multinational coatings and paints company: 251,734 purchase-order items and 1.6M events.

![Annual value by lever](charts/01_value_by_lever.png)

## Headline results

| | Base case | Range |
|---|---|---|
| Recurring annual value | **€4.1M** | €1.7M to €8.1M |
| One-time working-capital release | **€6.7M** | €5.0M to €7.6M |
| Payback | **4 months** | 2 to 13 months |
| 3-year NPV (illustrative costs) | **€6.6M** | €1.8M to €14.7M |

Scope: the 251,352 PO items created in 2018, with €994M of spend, 1,955 vendors and 11,962 process variants.

### What the data shows
- **The process is mostly manual.** 13% of internal activities run as batch jobs, 96% of invoices are recorded by hand, and only 64% of items run without rework or a payment block.
- **After-the-fact (maverick) buying totals €48.9M.** That spend was invoiced before a PO existed, and 83% of it sits in four indirect categories: Logistics, Marketing, Others and Real Estate.
- **Payments are mistimed in both directions.** 28% of value is paid more than 5 days early and 64% is paid after an assumed net-60 term. Under 1% is paid within a 10-day discount window.
- **Friction is concentrated in a few vendors.** 29 of 1,663 vendors cause half of all rework and payment-block touches.

## Value levers

| Lever | How it is sized | Base (€/yr) |
|---|---|---:|
| Automate invoice recording | 219,190 manual invoices × €12 per touch × 50% automatable | 1,315,000 |
| Stop after-the-fact buying | €48.9M maverick spend × 5% price leakage × 50% preventable | 1,222,000 |
| Pay on due date (working capital) | €6.7M cash released × 8% cost of capital | 532,000 |
| Capture early-payment discounts | 10% of spend eligible × 2% discount net of financing cost × capture gap | 363,000 |
| Reduce PO rework | 64,113 manual changes and cancellations × €12 × 40% reduction | 308,000 |
| Auto-release payment blocks | 41,694 manual releases × €12 × 50% reduction | 250,000 |
| Eliminate late payments | late value-days × statutory interest × 5% claimed × 70% reduction | 102,000 |
| **Total** | 0.41% of spend in scope | **4,092,000** |

Every lever is **volume × rate × unit cost**. Volumes are measured from the event log. Rates and unit costs are assumptions, each with a conservative, base and optimistic value and a written rationale in [`src/assumptions.py`](src/assumptions.py).

![Sensitivity](charts/03_tornado.png)

## Deliverables

| File | What it is |
|---|---|
| [`deliverables/Executive_Summary.pdf`](deliverables/Executive_Summary.pdf) | One-page executive summary ([Markdown version](deliverables/EXECUTIVE_SUMMARY.md)) |
| [`deliverables/P2P_Value_Model.xlsx`](deliverables/P2P_Value_Model.xlsx) | Live Excel value model: scenario selector, editable assumptions, business case (NPV, ROI, payback), all with formulas |
| [`dashboard/index.html`](dashboard/index.html) | Interactive value calculator: move the assumption sliders and every lever and the business case update. Open it in any browser. |
| Slide deck | 13-slide value-assessment presentation, built from the same results |
| [`charts/`](charts) | All charts used in the deck and summary |

## Method

1. **Discover.** Parse the XES event log and rebuild the as-is process: variants, timings and who does what (batch job or human user).
2. **Baseline.** Measure the KPIs: automation rate, clean-case rate, rework touches, payment-block rate, maverick rate, throughput time and payment timing.
3. **Quantify.** Size seven value levers with transparent formulas and documented assumptions.
4. **Stress-test.** Run three scenarios plus a one-at-a-time sensitivity (tornado) on every assumption, and a payment-terms sensitivity from net 30 to net 90.
5. **Prioritise.** Plot impact against effort and lay out a three-wave roadmap. Each wave pairs an insight with an automated action: a rule, an alert or a worklist.
6. **Business case.** Compute 3-year cash flows, NPV, ROI and payback per scenario.

### Key definitions
- **Maverick item:** the vendor's invoice is dated before the PO item was created.
- **Rework touch:** a manual (human-user) change, cancellation, deletion or block on a PO item, goods receipt or invoice.
- **Automation rate:** the share of internal activities (vendor-side events excluded) executed by batch users.
- **Payment days:** first vendor invoice date to first invoice clearing, kept only when between 0 and 365 days.

## Reproduce

```bash
python -m venv .venv && .venv/Scripts/activate      # or source .venv/bin/activate
pip install -r requirements.txt
# download BPI_Challenge_2019.xes (728 MB) from the DOI above into data/raw/
python src/01_parse_xes.py        # XES -> Parquet (~30 s)
python src/02_analyze.py          # KPIs, levers, scenarios, sensitivity, business case -> results/
python src/03_charts.py           # charts/
python src/04_excel_model.py      # deliverables/P2P_Value_Model.xlsx
python src/05_dashboard.py        # dashboard/index.html
python src/06_exec_summary.py     # deliverables/Executive_Summary.pdf + .md
```

The Excel model and the dashboard both reconcile exactly with the Python model (base case €4,092,018).

## Caveats
- **Assumptions, not measurements.** Payment terms, labour cost per touch, discount availability and price leakage are not in the log. Each is labelled, ranged and tested. In a customer engagement they would be validated in a value workshop.
- **Illustrative costs.** Implementation costs in the business case are placeholders (€600k one-time, €350k a year), not vendor pricing.
- **Incomplete items at the end of the log.** PO items created in late 2018 were still open when the log ends, so their rework and block rates are slightly understated.

## Repository structure

```
src/            analysis pipeline (01-06) and assumptions
results/        KPI tables, hotspots, scenario results (JSON/CSV)
charts/         PNG charts
deliverables/   executive summary (PDF/MD), Excel value model
dashboard/      interactive value calculator (single HTML file)
data/           raw and processed data (not committed)
```

Data © van Dongen, B.F. (2019), BPI Challenge 2019, 4TU.ResearchData, CC BY 4.0. This is an independent portfolio project.
