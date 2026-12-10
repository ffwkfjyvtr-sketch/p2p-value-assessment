"""Value-model assumptions. Every monetary figure in the assessment traces back to one of these.

Each driver has a conservative / base / optimistic value. These are illustrative assumptions for a
portfolio project, not client-validated figures. In a real engagement they would be validated with
the customer's procurement and AP teams in a value workshop.
"""

SCENARIOS = ("conservative", "base", "optimistic")

ASSUMPTIONS = {
    # --- labour cost -------------------------------------------------------------------------
    "cost_per_manual_touch_eur": {
        "conservative": 8.0, "base": 12.0, "optimistic": 18.0,
        "label": "Cost per manual P2P touch (EUR)",
        "rationale": "~10-15 min of buyer / AP clerk time at a fully loaded EUR 50-70/h.",
    },
    # --- lever 1: PO rework ------------------------------------------------------------------
    "rework_reduction": {
        "conservative": 0.25, "base": 0.40, "optimistic": 0.55,
        "label": "Achievable reduction in PO rework",
        "rationale": "Root-cause fixes (master data, catalog prices, vendor confirmations) remove a share, not all, of changes.",
    },
    # --- lever 2: payment blocks -------------------------------------------------------------
    "payment_block_reduction": {
        "conservative": 0.30, "base": 0.50, "optimistic": 0.70,
        "label": "Achievable reduction in manual payment-block removals",
        "rationale": "73% of block removals are done by hand; rule-based auto-release (on GR posting or within price/qty tolerance) removes part of that work.",
    },
    # --- lever 3: invoice automation ---------------------------------------------------------
    "invoice_automation_share": {
        "conservative": 0.30, "base": 0.50, "optimistic": 0.70,
        "label": "Share of manually recorded invoices that can be automated",
        "rationale": "E-invoicing / OCR + auto-posting for PO-backed invoices with a clean 3-way match.",
    },
    # --- lever 4: maverick buying ------------------------------------------------------------
    "maverick_price_leakage": {
        "conservative": 0.03, "base": 0.05, "optimistic": 0.08,
        "label": "Price premium on after-the-fact (maverick) spend",
        "rationale": "Spend committed before a PO exists bypasses negotiated terms; leakage commonly estimated at several % of that spend.",
    },
    "maverick_preventable_share": {
        "conservative": 0.30, "base": 0.50, "optimistic": 0.70,
        "label": "Share of maverick spend that can be steered to compliant POs",
        "rationale": "Some after-the-fact POs are legitimate (emergencies, utilities).",
    },
    # --- lever 5: early-payment discounts ----------------------------------------------------
    "discount_eligible_spend_share": {
        "conservative": 0.05, "base": 0.10, "optimistic": 0.15,
        "label": "Share of spend with an early-payment discount on offer",
        "rationale": "The log has no payment terms; assume a minority of suppliers offer e.g. 2/10 net 60.",
    },
    "discount_rate": {
        "conservative": 0.015, "base": 0.02, "optimistic": 0.02,
        "label": "Early-payment discount (% of invoice)",
        "rationale": "Typical '2/10' style discount.",
    },
    "discount_window_days": {
        "conservative": 10, "base": 10, "optimistic": 10,
        "label": "Discount window (days from invoice date)",
        "rationale": "'2/10' terms.",
    },
    "discount_target_capture": {
        "conservative": 0.50, "base": 0.70, "optimistic": 0.80,
        "label": "Target capture rate of eligible discounts",
        "rationale": "Achievable with prioritised payment runs and faster invoice approval.",
    },
    # --- lever 6: payment timing / working capital -------------------------------------------
    "payment_terms_days": {
        "conservative": 60, "base": 60, "optimistic": 60,
        "label": "Assumed standard payment terms (days)",
        "rationale": "The log has no terms; net 60 is common for European manufacturers. Tested separately in sensitivity.",
    },
    "early_payment_tolerance_days": {
        "conservative": 5, "base": 5, "optimistic": 5,
        "label": "Tolerance before a payment counts as early (days)",
        "rationale": "Payment-run cadence: paying a few days early is unavoidable.",
    },
    "cost_of_capital": {
        "conservative": 0.08, "base": 0.08, "optimistic": 0.08,
        "label": "Cost of capital (WACC)",
        "rationale": "Typical for an industrial chemicals company. Held constant: it is a finance input, not a lever.",
    },
    "wc_capture_share": {
        "conservative": 0.50, "base": 0.70, "optimistic": 0.85,
        "label": "Share of early payments that can be shifted to the due date",
        "rationale": "Some vendors / payment runs cannot be retimed.",
    },
    # --- lever 7: late payments --------------------------------------------------------------
    "late_interest_rate": {
        "conservative": 0.10, "base": 0.10, "optimistic": 0.10,
        "label": "Statutory late-payment interest rate (p.a.)",
        "rationale": "EU Late Payment Directive: ECB reference rate + 8 points (approx.).",
    },
    "late_interest_claim_rate": {
        "conservative": 0.02, "base": 0.05, "optimistic": 0.10,
        "label": "Share of late-payment interest suppliers actually claim / price in",
        "rationale": "Most suppliers don't claim interest but price late payers higher or deprioritise them.",
    },
    "late_payment_reduction": {
        "conservative": 0.50, "base": 0.70, "optimistic": 0.85,
        "label": "Achievable reduction in late payments",
        "rationale": "Driven by faster block release and invoice automation.",
    },
}

# Illustrative implementation cost for the business case (not vendor pricing).
BUSINESS_CASE = {
    "one_time_cost_eur": 600_000,      # implementation, integration, change management
    "annual_run_cost_eur": 350_000,    # licences, CoE time, maintenance
    "ramp_up": [0.50, 0.85, 1.00],     # share of annual value realised in years 1-3
    "discount_rate": 0.08,
}


def get(scenario: str) -> dict:
    return {k: v[scenario] for k, v in ASSUMPTIONS.items()}

# Qualitative implementation profile per lever (judgement, used for the impact/effort matrix).
LEVER_META = {
    "rework": {"effort": 3.5, "time_to_value_months": 6, "owner": "Procurement",
               "action": "Weekly alert to buyers on POs with repeated price/qty changes; fix catalog & contract prices for top vendors."},
    "payment_blocks": {"effort": 1.5, "time_to_value_months": 2, "owner": "Accounts Payable",
                       "action": "Auto-release payment blocks once GR and price/qty sit within tolerance; flag blocks older than 5 days."},
    "invoice_automation": {"effort": 3.0, "time_to_value_months": 6, "owner": "AP / Shared Services",
                           "action": "Onboard top-volume vendors to e-invoicing; auto-post invoices with a clean 3-way match."},
    "maverick": {"effort": 2.5, "time_to_value_months": 4, "owner": "Procurement / Compliance",
                 "action": "Flag invoices that arrive before a PO exists; route the requester and vendor to the catalog / contract."},
    "discounts": {"effort": 1.5, "time_to_value_months": 2, "owner": "Treasury / AP",
                  "action": "Prioritise discount-eligible invoices in the payment run; alert when the discount window is about to expire."},
    "working_capital": {"effort": 1.0, "time_to_value_months": 1, "owner": "Treasury",
                        "action": "Hold invoices until due date in the payment run unless a discount applies."},
    "late_payments": {"effort": 2.0, "time_to_value_months": 3, "owner": "AP",
                      "action": "Daily worklist of invoices approaching due date that are still blocked or unposted."},
}
