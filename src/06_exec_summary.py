"""One-page executive summary (PDF + Markdown), numbers pulled from results/results.json."""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "results" / "results.json").read_text())
B, T, BC = R["baseline"], R["totals"], R["business_case"]
CASH = R["one_time_cash_release"]
LV = sorted(R["levers"], key=lambda l: -l["base"])
VC = R["vendor_concentration"]

INK, SOFT, BLUE = colors.HexColor("#0F1B2D"), colors.HexColor("#4A5568"), colors.HexColor("#1757AC")
m = lambda v: f"€{v/1e6:.1f}M"

H = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=17, leading=20, textColor=INK, spaceAfter=4)
K = ParagraphStyle("k", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=BLUE, spaceAfter=3)
P = ParagraphStyle("p", fontName="Helvetica", fontSize=9, leading=12.2, textColor=SOFT, spaceAfter=5)
S = ParagraphStyle("s", fontName="Helvetica-Bold", fontSize=10.5, leading=13, textColor=INK, spaceBefore=6, spaceAfter=3)
N = ParagraphStyle("n", fontName="Helvetica-Bold", fontSize=18, leading=20, textColor=INK)
L = ParagraphStyle("l", fontName="Helvetica", fontSize=7.8, leading=9.5, textColor=SOFT)
F = ParagraphStyle("f", fontName="Helvetica", fontSize=7, leading=9, textColor=SOFT)

quick = sum(l["base"] for l in LV if R["lever_meta"][l["key"]]["effort"] <= 2.5)
mav_g = __import__("pandas").read_csv(ROOT / "results" / "hotspots_spend_area.csv")
top4 = mav_g.nlargest(4, "maverick_spend_eur")
top4_share = top4.maverick_spend_eur.sum() / B["maverick_spend_eur"]

TEXT = {
    "kicker": "PURCHASE-TO-PAY VALUE ASSESSMENT · EXECUTIVE SUMMARY",
    "title": f"{m(T['base'])} a year of recurring value, plus a {m(CASH['base'])} one-time cash release",
    "intro": (f"Process mining on one year of SAP purchasing data ({B['items']:,} PO items, {m(B['spend_eur'])[:-1]}M of spend, "
              f"{B['vendors']:,} vendors, {B['events']/1e6:.2f}M events) shows a largely manual process: "
              f"{B['automation_rate']:.0%} of internal activities are automated, {1-B['invoice_automation_rate']:.0%} of invoices are recorded by hand "
              f"and only {B['clean_case_rate']:.0%} of items run without rework or a payment block. Seven levers are worth "
              f"{m(T['base'])} a year in the base case (range {m(T['conservative'])} to {m(T['optimistic'])})."),
    "findings": [
        f"<b>Manual invoice handling is the biggest lever.</b> {B['invoices_recorded_manual']:,} invoices were keyed by hand.",
        f"<b>After-the-fact buying is concentrated.</b> {m(B['maverick_spend_eur'])} of spend was invoiced before a PO existed; "
        f"{top4_share:.0%} of it sits in {', '.join(top4.spend_area.head(3))} and {top4.spend_area.iloc[3]}.",
        f"<b>Payments are mistimed both ways.</b> {B['early_rate_value']:.0%} of value is paid early (tying up cash) and "
        f"{B['late_rate_value']:.0%} late against assumed net-60 terms; under {max(B['discount_window_capture_value'],0.01):.0%} is paid inside a 10-day discount window.",
        f"<b>Friction is concentrated in few vendors.</b> {VC['vendors_for_50pct_friction']} of {VC['vendors_with_friction']:,} vendors cause half of all rework and payment-block touches.",
    ],
    "recs": [
        f"<b>Wave 1 (0-3 months):</b> fix the payment run: pay on the due date, prioritise discount invoices, auto-release payment blocks within tolerance.",
        f"<b>Wave 2 (3-6 months):</b> flag invoices that arrive before a PO and route requesters to catalogues, starting with Logistics and Marketing.",
        f"<b>Wave 3 (6-12 months):</b> e-invoicing for top-volume vendors; fix catalogue prices for the {VC['vendors_for_50pct_friction']} highest-friction vendors.",
    ],
    "next": ("Validate three swing assumptions with the customer (cost per manual touch, actual payment terms, maverick price leakage), "
             "then pilot wave 1 in one company code for 90 days."),
    "foot": ("Data: BPI Challenge 2019 (van Dongen, 4TU.ResearchData), real anonymised SAP data. Volumes are measured; labour cost, payment "
             "terms, discount availability and price leakage are labelled assumptions. Business-case costs are illustrative "
             f"(€{BC['one_time_cost_eur']/1e3:.0f}k one-time, €{BC['annual_run_cost_eur']/1e3:.0f}k/yr). Portfolio project; code and live Excel model in the repository."),
}


def pdf():
    out = ROOT / "deliverables" / "Executive_Summary.pdf"
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=11 * mm, bottomMargin=9 * mm,
                            title="P2P value assessment: executive summary")
    W = A4[0] - 30 * mm
    stats = [(m(T["base"]), "recurring value a year (base case)"), (m(CASH["base"]), "one-time cash release"),
             (f"{BC['payback_months']:.0f} months", f"payback ({BC['by_scenario']['conservative']['payback_months']:.0f} conservative)"),
             (f"{m(BC['npv_3y'])}", "3-year NPV")]
    st = Table([[Paragraph(a, N) for a, _ in stats], [Paragraph(b, L) for _, b in stats]], colWidths=[W / 4] * 4)
    st.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 2, BLUE), ("TOPPADDING", (0, 0), (-1, 0), 5),
                            ("LEFTPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 1), (-1, 1), 6), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    lv = [["Lever", "Conservative", "Base", "Optimistic"]] + [[l["name"], m(l["conservative"]), m(l["base"]), m(l["optimistic"])] for l in LV] \
         + [["Total recurring value", m(T["conservative"]), m(T["base"]), m(T["optimistic"])]]
    lt = Table(lv, colWidths=[W * 0.52, W * 0.16, W * 0.16, W * 0.16])
    lt.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 8), ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8),
                            ("FONT", (0, -1), (-1, -1), "Helvetica-Bold", 8), ("FONT", (2, 1), (2, -1), "Helvetica-Bold", 8),
                            ("TEXTCOLOR", (0, 0), (-1, -1), INK), ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                            ("LINEBELOW", (0, 0), (-1, 0), 0.8, INK), ("LINEABOVE", (0, -1), (-1, -1), 0.8, INK),
                            ("LINEBELOW", (0, 1), (-1, -2), 0.25, colors.HexColor("#D5D9D2")),
                            ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    img = ROOT / "charts" / "05_hotspots_spend_area.png"
    chart = Image(str(img), width=W * 0.62, height=W * 0.62 / 2.387)
    story = [Paragraph(TEXT["kicker"], K), Paragraph(TEXT["title"], H), Paragraph(TEXT["intro"], P), Spacer(1, 2), st,
             Paragraph("What the data shows", S)] + [Paragraph("• " + f, P) for f in TEXT["findings"]] + [chart,
             Paragraph("Value by lever (€ a year)", S), lt,
             Paragraph(f"What to do: five quick wins carry {quick/T['base']:.0%} of the value", S)] + \
            [Paragraph("• " + r, P) for r in TEXT["recs"]] + [
             Paragraph("Next step", S), Paragraph(TEXT["next"], P), Spacer(1, 4), Paragraph(TEXT["foot"], F)]
    doc.build(story)
    return out


def md():
    lines = [f"# {TEXT['title']}", "", TEXT["intro"], "",
             f"| Recurring value / yr | One-time cash | Payback | 3-yr NPV |", "|---|---|---|---|",
             f"| {m(T['base'])} | {m(CASH['base'])} | {BC['payback_months']:.0f} months | {m(BC['npv_3y'])} |", "",
             "## What the data shows", ""] + ["- " + f.replace("<b>", "**").replace("</b>", "**") for f in TEXT["findings"]] + \
            ["", "## Value by lever (€ a year)", "", "| Lever | Conservative | Base | Optimistic |", "|---|---:|---:|---:|"] + \
            [f"| {l['name']} | {m(l['conservative'])} | {m(l['base'])} | {m(l['optimistic'])} |" for l in LV] + \
            [f"| **Total** | {m(T['conservative'])} | **{m(T['base'])}** | {m(T['optimistic'])} |", "",
             f"## What to do: five quick wins carry {quick/T['base']:.0%} of the value", ""] + \
            ["- " + r.replace("<b>", "**").replace("</b>", "**") for r in TEXT["recs"]] + \
            ["", "## Next step", "", TEXT["next"], "", f"_{TEXT['foot']}_", ""]
    out = ROOT / "deliverables" / "EXECUTIVE_SUMMARY.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(pdf(), md())
