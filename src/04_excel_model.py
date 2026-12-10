"""Excel value model with live formulas.

Scenario selector on the Assumptions sheet drives every lever; baseline drivers come from the event-log
analysis (results/results.json). Colour convention: blue = input, black = formula, green = cross-sheet link.
"""
import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "results" / "results.json").read_text())
B = R["baseline"]
OUT = ROOT / "deliverables" / "P2P_Value_Model.xlsx"

F = "Arial"
H1 = Font(name=F, size=14, bold=True)
H2 = Font(name=F, size=11, bold=True, color="FFFFFF")
BOLD = Font(name=F, bold=True)
NORM = Font(name=F)
INPUT = Font(name=F, color="0000FF")
LINK = Font(name=F, color="008000")
NOTE = Font(name=F, size=9, italic=True, color="666666")
HEAD_FILL = PatternFill("solid", fgColor="0E3D7E")
KEY_FILL = PatternFill("solid", fgColor="FFFF00")
TOTAL_FILL = PatternFill("solid", fgColor="E8F1FC")
THIN = Border(top=Side(style="thin", color="999999"))

EUR = '€#,##0;(€#,##0);"-"'
NUM = '#,##0;(#,##0);"-"'
PCT = '0.0%;(0.0%);"-"'


def header(ws, row, labels, widths=None):
    for i, l in enumerate(labels, start=1):
        c = ws.cell(row, i, l)
        c.font, c.fill = H2, HEAD_FILL
        c.alignment = Alignment(horizontal="center" if i > 1 else "left", vertical="center", wrap_text=True)
    if widths:
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[chr(64 + i)].width = w


def build():
    wb = Workbook()

    # ------------------------------------------------------------------ README
    ws = wb.active
    ws.title = "README"
    ws.column_dimensions["A"].width = 110
    lines = [
        ("P2P Value Assessment: Value Model", H1),
        (R["scope"], NORM),
        ("", NORM),
        ("How to use", BOLD),
        ("1. Pick a scenario in Assumptions!C3 (conservative / base / optimistic). Every lever and the business case update.", NORM),
        ("2. Override any assumption by typing into the blue cells on the Assumptions sheet (columns C-E).", NORM),
        ("3. Baseline drivers (sheet 'Baseline') are measured from the event log; edit them only to test what-ifs.", NORM),
        ("", NORM),
        ("Colour code", BOLD),
        ("Blue text = input · Black text = formula · Green text = link to another sheet · Yellow fill = key assumption", NORM),
        ("", NORM),
        ("Caveats", BOLD),
        ("Payment terms, labour costs and discount availability are NOT in the event log. They are assumptions and are labelled as such.", NORM),
        ("Payment-timing drivers (early / late value-days) are measured at the base payment-terms assumption (net 60).", NORM),
        ("Implementation costs in the business case are illustrative, not vendor pricing.", NORM),
        ("Data: BPI Challenge 2019 (van Dongen, 4TU.ResearchData, doi:10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1).", NORM),
    ]
    for i, (t, f) in enumerate(lines, start=1):
        ws.cell(i, 1, t).font = f

    # ------------------------------------------------------------------ Assumptions
    wa = wb.create_sheet("Assumptions")
    wa["A1"] = "Assumptions"; wa["A1"].font = H1
    wa["A3"] = "Active scenario"; wa["A3"].font = BOLD
    wa["C3"] = "base"; wa["C3"].font = INPUT; wa["C3"].fill = KEY_FILL
    wa["D3"] = "← choose: conservative / base / optimistic"; wa["D3"].font = NOTE
    dv = DataValidation(type="list", formula1='"conservative,base,optimistic"', allow_blank=False)
    wa.add_data_validation(dv); dv.add("C3")
    header(wa, 5, ["Key", "Assumption", "Conservative", "Base", "Optimistic", "Active", "Rationale"],
           [30, 52, 14, 14, 14, 14, 90])
    arow = {}
    r = 6
    for key, spec in R["assumptions"].items():
        wa.cell(r, 1, key).font = NOTE
        wa.cell(r, 2, spec["label"]).font = NORM
        is_pct = isinstance(spec["base"], float) and spec["base"] < 1
        fmt = PCT if is_pct else ('€#,##0.00' if "eur" in key else "0")
        for j, s in enumerate(("conservative", "base", "optimistic"), start=3):
            c = wa.cell(r, j, spec[s]); c.font = INPUT; c.number_format = fmt
        c = wa.cell(r, 6, f'=INDEX(C{r}:E{r},MATCH($C$3,$C$5:$E$5,0))')
        c.number_format = fmt; c.font = BOLD
        wa.cell(r, 7, spec["rationale"]).font = NOTE
        arow[key] = r
        r += 1
    # lower-case headers so MATCH works with the scenario names
    for j, s in enumerate(("conservative", "base", "optimistic"), start=3):
        wa.cell(5, j, s)
    for k in ("cost_per_manual_touch_eur", "maverick_price_leakage", "invoice_automation_share"):
        wa.cell(arow[k], 6).fill = KEY_FILL
    A = lambda k: f"Assumptions!$F${arow[k]}"

    # ------------------------------------------------------------------ Baseline
    wbs = wb.create_sheet("Baseline")
    wbs["A1"] = "Baseline drivers (measured from the event log)"; wbs["A1"].font = H1
    header(wbs, 3, ["Key", "Driver", "Value", "Definition"], [34, 52, 18, 95])
    drivers = [
        ("items", "PO items in scope", NUM, "PO line items created in 2018."),
        ("spend_eur", "Spend in scope (EUR)", EUR, "Net value of those PO items at creation."),
        ("vendors", "Vendors", NUM, ""),
        ("variants", "Process variants", NUM, "Distinct activity sequences."),
        ("automation_rate", "Automation rate (internal activities)", PCT, "Share of internal activities executed by batch users."),
        ("clean_case_rate", "Clean-case rate", PCT, "Items with no manual rework and no payment block."),
        ("rework_touches", "Manual PO rework touches", NUM, "Manual changes, cancellations, deletions, blocks on PO items, GRs and invoices."),
        ("payment_block_removals_manual", "Manual payment-block removals", NUM, "'Remove Payment Block' events by human users."),
        ("invoices_recorded_manual", "Manually recorded invoices", NUM, "'Record Invoice Receipt' by human users."),
        ("invoices_recorded", "All recorded invoices", NUM, ""),
        ("maverick_spend_eur", "Maverick (after-the-fact) spend (EUR)", EUR, "Items where the vendor invoice is dated before the PO was created."),
        ("maverick_rate", "Maverick rate (items)", PCT, ""),
        ("paid_spend", "Paid spend with valid invoice & clearing dates (EUR)", EUR, "Basis for payment-timing levers."),
        ("discount_window_capture_value", "Value paid within 10 days of invoice", PCT, "Current discount capture (value-weighted)."),
        ("avg_pay_days_after_window_vw", "Avg days to pay, invoices paid after 10 days", "0.0", "Value-weighted."),
        ("early_value_days", "Early value-days (EUR × days before due − 5)", NUM, "At net-60 assumption."),
        ("late_value_days", "Late value-days (EUR × days after due)", NUM, "At net-60 assumption."),
        ("late_rate_value", "Value paid late (vs net 60)", PCT, ""),
        ("median_pay_days", "Median days invoice → payment", "0.0", ""),
    ]
    brow = {}
    for i, (k, lab, fmt, d) in enumerate(drivers, start=4):
        wbs.cell(i, 1, k).font = NOTE
        wbs.cell(i, 2, lab).font = NORM
        c = wbs.cell(i, 3, B[k]); c.font = INPUT; c.number_format = fmt
        wbs.cell(i, 4, d).font = NOTE
        brow[k] = i
    Bc = lambda k: f"Baseline!$C${brow[k]}"

    # ------------------------------------------------------------------ Value Model
    wv = wb.create_sheet("Value Model")
    wv["A1"] = "Value model: annual recurring value by lever"; wv["A1"].font = H1
    wv["A2"] = '="Active scenario: "&Assumptions!$C$3'; wv["A2"].font = BOLD
    header(wv, 4, ["Lever", "Formula (plain English)", "Annual value (EUR)", "Owner", "Action"], [52, 80, 20, 22, 90])
    meta = R["lever_meta"]
    names = {l["key"]: l["name"] for l in R["levers"]}
    formulas = {
        "rework": (f"={Bc('rework_touches')}*{A('cost_per_manual_touch_eur')}*{A('rework_reduction')}",
                   "Rework touches × cost per touch × achievable reduction"),
        "payment_blocks": (f"={Bc('payment_block_removals_manual')}*{A('cost_per_manual_touch_eur')}*{A('payment_block_reduction')}",
                           "Manual block removals × cost per touch × achievable reduction"),
        "invoice_automation": (f"={Bc('invoices_recorded_manual')}*{A('cost_per_manual_touch_eur')}*{A('invoice_automation_share')}",
                               "Manually recorded invoices × cost per touch × share automatable"),
        "maverick": (f"={Bc('maverick_spend_eur')}*{A('maverick_price_leakage')}*{A('maverick_preventable_share')}",
                     "Maverick spend × price leakage × preventable share"),
        "discounts": (f"={Bc('paid_spend')}*{A('discount_eligible_spend_share')}"
                      f"*MAX({A('discount_target_capture')}-{Bc('discount_window_capture_value')},0)"
                      f"*MAX({A('discount_rate')}-{A('cost_of_capital')}*MAX({Bc('avg_pay_days_after_window_vw')}-{A('discount_window_days')},0)/365,0)",
                      "Paid spend × eligible share × capture gap × (discount − financing cost of paying earlier)"),
        "working_capital": (f"=C14*{A('cost_of_capital')}",
                            "One-time cash release (row 14) × cost of capital"),
        "late_payments": (f"={Bc('late_value_days')}/365*{A('late_interest_rate')}*{A('late_interest_claim_rate')}*{A('late_payment_reduction')}",
                          "Late value-days / 365 × statutory rate × claim rate × achievable reduction"),
    }
    r = 5
    for k in ("rework", "payment_blocks", "invoice_automation", "maverick", "discounts", "working_capital", "late_payments"):
        wv.cell(r, 1, names[k]).font = NORM
        wv.cell(r, 2, formulas[k][1]).font = NOTE
        c = wv.cell(r, 3, formulas[k][0]); c.number_format = EUR; c.font = NORM
        wv.cell(r, 4, meta[k]["owner"]).font = NORM
        wv.cell(r, 5, meta[k]["action"]).font = NOTE
        wv.cell(r, 5).alignment = Alignment(wrap_text=True, vertical="top")
        r += 1
    wv.cell(12, 1, "Total annual recurring value").font = BOLD
    c = wv.cell(12, 3, "=SUM(C5:C11)"); c.number_format = EUR; c.font = BOLD
    for col in range(1, 6):
        wv.cell(12, col).fill = TOTAL_FILL; wv.cell(12, col).border = THIN
    wv.cell(13, 1, "As % of spend in scope").font = NORM
    c = wv.cell(13, 3, f"=C12/{Bc('spend_eur')}"); c.number_format = "0.00%"
    wv.cell(14, 1, "One-time working-capital (cash) release").font = BOLD
    wv.cell(14, 2, "Early value-days / 365 × share shiftable × (1 − discount-eligible share)").font = NOTE
    c = wv.cell(14, 3, f"={Bc('early_value_days')}/365*{A('wc_capture_share')}*(1-{A('discount_eligible_spend_share')})")
    c.number_format = EUR; c.font = BOLD
    wv["A16"] = "Python reference (base case), for reconciliation:"; wv["A16"].font = NOTE
    c = wv["C16"]; c.value = R["totals"]["base"]; c.number_format = EUR; c.font = NOTE
    wv["C16"].comment = Comment("Total computed by src/02_analyze.py at the base scenario. C12 should match when C3 = base.", "model")

    # ------------------------------------------------------------------ Scenarios (static comparison)
    wsx = wb.create_sheet("Scenario Summary")
    wsx["A1"] = "Scenario comparison (values from the Python model)"; wsx["A1"].font = H1
    wsx["A2"] = "Static snapshot for quick reference. The live model is on 'Value Model'."; wsx["A2"].font = NOTE
    header(wsx, 4, ["Lever", "Conservative", "Base", "Optimistic"], [52, 18, 18, 18])
    for i, l in enumerate(R["levers"], start=5):
        wsx.cell(i, 1, l["name"])
        for j, s in enumerate(("conservative", "base", "optimistic"), start=2):
            c = wsx.cell(i, j, l[s]); c.number_format = EUR; c.font = INPUT
    t = 5 + len(R["levers"])
    wsx.cell(t, 1, "Total").font = BOLD
    for j in range(2, 5):
        col = chr(64 + j)
        c = wsx.cell(t, j, f"=SUM({col}5:{col}{t-1})"); c.number_format = EUR; c.font = BOLD; c.fill = TOTAL_FILL

    # ------------------------------------------------------------------ Business case
    wc = wb.create_sheet("Business Case")
    bc = R["business_case"]
    wc["A1"] = "Business case (illustrative costs)"; wc["A1"].font = H1
    wc.column_dimensions["A"].width = 40
    for col in "BCDE":
        wc.column_dimensions[col].width = 16
    inputs = [("One-time implementation cost (EUR)", bc["one_time_cost_eur"], EUR),
              ("Annual run cost (EUR)", bc["annual_run_cost_eur"], EUR),
              ("Discount rate", bc["discount_rate"], PCT)]
    for i, (lab, v, fmt) in enumerate(inputs, start=3):
        wc.cell(i, 1, lab); c = wc.cell(i, 2, v); c.font = INPUT; c.number_format = fmt
    wc["C3"] = "Illustrative, not vendor pricing"; wc["C3"].font = NOTE
    wc.cell(6, 1, "Annual recurring value at full run-rate"); c = wc.cell(6, 2, "='Value Model'!C12"); c.font = LINK; c.number_format = EUR
    header(wc, 8, ["", "Year 0", "Year 1", "Year 2", "Year 3"])
    wc.cell(9, 1, "Value ramp-up (% of run-rate)")
    wc.cell(9, 2, 0).number_format = PCT
    for j, rr in enumerate(bc["ramp_up"], start=3):
        c = wc.cell(9, j, rr); c.font = INPUT; c.number_format = PCT
    rows = [("Benefit", "=$B$6*{c}9"), ("Run cost", "=-$B$4"), ("One-time cost", None), ("Net cash flow", "={c}10+{c}11+{c}12"),
            ("Cumulative", "={p}14+{c}13"), ("Discounted net cash flow", "={c}13/(1+$B$5)^{y}")]
    for i, (lab, f) in enumerate(rows, start=10):
        wc.cell(i, 1, lab).font = BOLD if lab in ("Net cash flow", "Cumulative") else NORM
        for j, col in enumerate("BCDE"):
            if lab == "One-time cost":
                v = "=-$B$3" if col == "B" else 0
            elif col == "B":
                v = {"Benefit": 0, "Run cost": 0, "Net cash flow": "=B10+B11+B12", "Cumulative": "=B13",
                     "Discounted net cash flow": "=B13"}[lab]
            else:
                v = f.format(c=col, p=chr(ord(col) - 1), y=j)
            c = wc.cell(i, j + 2, v); c.number_format = EUR
    out = [("3-year NPV (EUR)", "=SUM(B15:E15)", EUR),
           ("3-year ROI", "=(SUM(C10:E10)+SUM(B11:E12))/-SUM(B11:E12)", PCT),
           ("Payback (months)", "=IF(C14>=0,12*-B14/C13,IF(D14>=0,12+12*-C14/D13,IF(E14>=0,24+12*-D14/E13,\"> 36\")))", "0.0")]
    for i, (lab, f, fmt) in enumerate(out, start=17):
        wc.cell(i, 1, lab).font = BOLD
        c = wc.cell(i, 2, f); c.number_format = fmt; c.font = BOLD; c.fill = TOTAL_FILL

    # ------------------------------------------------------------------ Hotspots
    g = pd.read_csv(ROOT / "results" / "hotspots_spend_area.csv")
    wh = wb.create_sheet("Hotspots")
    wh["A1"] = "Hotspots by spend area"; wh["A1"].font = H1
    cols = [("spend_area", "Spend area", None, 28), ("items", "Items", NUM, 10), ("spend_eur", "Spend (EUR)", EUR, 16),
            ("rework_rate", "Rework rate", PCT, 12), ("payment_block_rate", "Payment-block rate", PCT, 14),
            ("maverick_rate", "Maverick rate", PCT, 12), ("maverick_spend_eur", "Maverick spend (EUR)", EUR, 18),
            ("median_pay_days", "Median days to pay", "0", 12), ("manual_cost_eur", "Manual-touch cost (EUR)", EUR, 18)]
    header(wh, 3, [c[1] for c in cols], [c[3] for c in cols])
    for i, row in enumerate(g.itertuples(index=False), start=4):
        for j, (k, _, fmt, _) in enumerate(cols, start=1):
            c = wh.cell(i, j, getattr(row, k)); c.font = NORM
            if fmt:
                c.number_format = fmt
    wh.cell(4 + len(g) + 1, 1, "Manual-touch cost = manual events × base cost per touch. Measured, not a savings estimate.").font = NOTE

    for w in wb.worksheets:
        w.sheet_view.showGridLines = False
        w.freeze_panes = None
    OUT.parent.mkdir(exist_ok=True)
    wb.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
