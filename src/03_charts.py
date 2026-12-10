"""Static charts (PNG) for the deck, README and executive summary."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "charts"

BLUE, ORANGE, AQUA, RED = "#257de0", "#f47230", "#00b894", "#ec4647"
BLUE_LIGHT, GREY = "#9dc8f7", "#bdbdbd"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.edgecolor": GRID, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlelocation": "left", "figure.dpi": 200,
})
R = json.loads((RES / "results.json").read_text())
B = R["baseline"]
eur_m = mt.FuncFormatter(lambda x, _: f"€{x/1e6:.1f}M")


def caption(fig, text):
    fig.text(0.01, -0.03, text, fontsize=7.5, color=TEXT2, ha="left", va="top")


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def value_by_lever():
    lv = sorted(R["levers"], key=lambda l: l["base"])
    fig, ax = plt.subplots(figsize=(8, 4.2))
    y = np.arange(len(lv))
    base = [l["base"] for l in lv]
    ax.barh(y, base, color=BLUE, height=0.55, zorder=2)
    for i, l in enumerate(lv):
        ax.plot([l["conservative"], l["optimistic"]], [i, i], color=TEXT, lw=1.2, zorder=3)
        ax.plot([l["conservative"]] * 2, [i - .12, i + .12], color=TEXT, lw=1.2, zorder=3)
        ax.plot([l["optimistic"]] * 2, [i - .12, i + .12], color=TEXT, lw=1.2, zorder=3)
        ax.text(l["optimistic"] + 4e4, i, f"€{l['base']/1e6:.2f}M", va="center", fontsize=9, color=TEXT)
    ax.set_yticks(y, [l["name"] for l in lv])
    ax.xaxis.set_major_formatter(eur_m)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, max(l["optimistic"] for l in lv) * 1.18)
    t = R["totals"]
    ax.set_title(f"Annual value by lever: base case €{t['base']/1e6:.1f}M "
                 f"(range €{t['conservative']/1e6:.1f}M to €{t['optimistic']/1e6:.1f}M)")
    caption(fig, "Bar = base case; whisker = conservative to optimistic scenario. Recurring annual EBIT impact; "
                 "excludes the one-time working-capital release.")
    save(fig, "01_value_by_lever.png")


def waterfall():
    lv = sorted(R["levers"], key=lambda l: -l["base"])
    fig, ax = plt.subplots(figsize=(8, 4))
    cum = 0
    for i, l in enumerate(lv):
        ax.bar(i, l["base"], bottom=cum, color=BLUE, width=0.62, zorder=2)
        ax.text(i, cum + l["base"] + 4e4, f"€{l['base']/1e6:.2f}M", ha="center", fontsize=8.5)
        cum += l["base"]
    ax.bar(len(lv), cum, color="#0e3d7e", width=0.62, zorder=2)
    ax.text(len(lv), cum + 4e4, f"€{cum/1e6:.1f}M", ha="center", fontsize=9.5, fontweight="bold")
    short = {"rework": "PO rework", "payment_blocks": "Payment\nblocks", "invoice_automation": "Invoice\nautomation",
             "maverick": "Maverick\nbuying", "discounts": "Early-pay\ndiscounts", "working_capital": "Working\ncapital",
             "late_payments": "Late\npayments"}
    ax.set_xticks(range(len(lv) + 1), [short[l["key"]] for l in lv] + ["Total"], fontsize=8.5)
    ax.yaxis.set_major_formatter(eur_m)
    ax.grid(axis="x", visible=False)
    ax.set_title("Build-up of annual value opportunity (base case)")
    save(fig, "02_value_waterfall.png")


def tornado():
    t = R["tornado"][:8][::-1]
    base = R["totals"]["base"]
    fig, ax = plt.subplots(figsize=(8, 4))
    for i, r in enumerate(t):
        ax.barh(i, r["low"] - base, left=base, color=ORANGE, height=0.55, zorder=2)
        ax.barh(i, r["high"] - base, left=base, color=BLUE, height=0.55, zorder=2)
    ax.axvline(base, color=TEXT, lw=1)
    ax.set_yticks(range(len(t)), [r["driver"] for r in t], fontsize=8.5)
    ax.xaxis.set_major_formatter(eur_m)
    ax.grid(axis="y", visible=False)
    ax.set_title("Sensitivity of annual value to each assumption")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=ORANGE, label="Conservative value"), Patch(color=BLUE, label="Optimistic value")],
              loc="lower right", frameon=False, fontsize=8)
    caption(fig, f"One assumption moved at a time; all others held at base. Centre line = base case €{base/1e6:.1f}M.")
    save(fig, "03_tornado.png")


def payment_days():
    cf = pd.read_parquet(RES / "case_features.parquet")
    p = cf.dropna(subset=["pay_days"])
    p = p[p.pay_days <= 180]
    terms = R["assumptions"]["payment_terms_days"]["base"]
    bins = np.arange(0, 181, 5)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    h, _ = np.histogram(p.pay_days, bins=bins, weights=p.value)
    colors = [AQUA if b < 10 else (BLUE_LIGHT if b < terms - 5 else (BLUE if b < terms else ORANGE)) for b in bins[:-1]]
    ax.bar(bins[:-1] + 2.5, h, width=4.6, color=colors, zorder=2)
    ax.axvline(terms, color=TEXT, lw=1, ls="--")
    ax.text(terms + 1.5, h.max() * 0.95, f"Assumed terms: net {terms}", fontsize=8.5)
    ax.yaxis.set_major_formatter(eur_m)
    ax.set_xlabel("Days from vendor invoice date to payment (clearing)")
    ax.set_ylabel("Invoiced value")
    ax.grid(axis="x", visible=False)
    ax.set_title(f"When invoices get paid: median {B['median_pay_days']:.0f} days; "
                 f"{B['late_rate_value']:.0%} of value paid after net {terms}")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=AQUA, label="Within 10-day discount window"),
                       Patch(color=BLUE_LIGHT, label="Early (>5 days before due)"),
                       Patch(color=BLUE, label="On time"), Patch(color=ORANGE, label="Late")],
              frameon=False, fontsize=8, loc="upper right")
    caption(fig, "Payment terms are not in the log; net 60 is an assumption (see terms sensitivity). Value-weighted, 5-day bins, ≤180 days shown.")
    save(fig, "04_payment_timing.png")


def hotspots():
    g = pd.read_csv(RES / "hotspots_spend_area.csv").head(12)
    g = g.sort_values("spend_eur")
    fig, axes = plt.subplots(1, 3, figsize=(10, 4.2), sharey=True)
    for ax, col, title, color in [
        (axes[0], "spend_eur", "Spend", BLUE),
        (axes[1], "rework_rate", "Items with PO rework", BLUE),
        (axes[2], "maverick_spend_eur", "Maverick spend", ORANGE),
    ]:
        ax.barh(g.spend_area, g[col], color=color, height=0.6, zorder=2)
        ax.set_title(title, fontsize=10)
        ax.grid(axis="y", visible=False)
        if col == "rework_rate":
            ax.xaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
        else:
            ax.xaxis.set_major_formatter(mt.FuncFormatter(lambda x, _: f"€{x/1e6:.0f}M"))
    axes[0].tick_params(axis="y", labelsize=8.5)
    fig.suptitle("Hotspots by spend area (top 12 by spend)", x=0.01, ha="left", fontweight="bold", fontsize=12)
    fig.tight_layout()
    save(fig, "05_hotspots_spend_area.png")


def vendor_pareto():
    cf = pd.read_parquet(RES / "case_features.parquet")
    v = cf.groupby("vendor")[["rework_touches", "pb_removals"]].sum().sum(axis=1).sort_values(ascending=False)
    v = v[v > 0]
    cum = v.cumsum() / v.sum()
    vc = R["vendor_concentration"]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    x = np.arange(1, len(cum) + 1)
    ax.plot(x, cum.values, color=BLUE, lw=2)
    for n, share in [(vc["vendors_for_50pct_friction"], 0.5), (vc["vendors_for_80pct_friction"], 0.8)]:
        ax.plot([n], [cum.iloc[n - 1]], "o", color=BLUE, ms=7, markeredgecolor="white", markeredgewidth=2)
        ax.annotate(f"{n} vendors = {share:.0%} of friction", (n, cum.iloc[n - 1]), xytext=(10, -14),
                    textcoords="offset points", fontsize=9)
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(mt.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.yaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("Number of vendors, ranked by friction touches (log scale)")
    ax.set_ylabel("Cumulative share of friction")
    ax.set_title(f"Cumulative share of friction touches by vendor ({vc['vendors_with_friction']:,} vendors with any)")
    caption(fig, "Friction touches = manual PO rework + payment-block removals.")
    save(fig, "06_vendor_pareto.png")


def monthly():
    m = pd.read_csv(RES / "monthly_kpis.csv")
    m = m[m.month.str.startswith("2018")]
    fig, ax = plt.subplots(figsize=(8, 3.4))
    x = range(len(m))
    for col, color, label in [("clean_case_rate", BLUE, "Clean cases (no rework, no block)"),
                              ("payment_block_rate", ORANGE, "Items with payment block"),
                              ("rework_rate", AQUA, "Items with PO rework")]:
        ax.plot(x, m[col], color=color, lw=2, marker="o", ms=4)
        ax.text(len(m) - 0.7, m[col].iloc[-1], label, color=TEXT, fontsize=8.5, va="center")
    ax.set_xticks(list(x), [s[5:] for s in m.month])
    ax.set_xlabel("Month of PO creation (2018)")
    ax.yaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
    ax.set_ylim(0, 1)
    ax.set_xlim(-0.3, len(m) + 3.8)
    ax.set_title("Process quality by month of PO creation, 2018")
    caption(fig, "Rates are flat Jan-Oct. Nov-Dec items were still open when the log ends, so their rework and block rates are understated.")
    save(fig, "07_monthly_trend.png")


def impact_effort():
    meta = R["lever_meta"]
    fig, ax = plt.subplots(figsize=(7, 4.6))
    short = {"rework": "PO rework", "payment_blocks": "Payment blocks", "invoice_automation": "Invoice automation",
             "maverick": "Maverick buying", "discounts": "Early-pay discounts", "working_capital": "Working capital",
             "late_payments": "Late payments"}
    for l in R["levers"]:
        e = meta[l["key"]]["effort"]
        quick = e <= 2.5
        ax.scatter(e, l["base"], s=110, color=BLUE if quick else GREY, edgecolor="white", linewidth=2, zorder=3)
        ax.annotate(short[l["key"]], (e, l["base"]), xytext=(8, 4), textcoords="offset points", fontsize=9)
    ax.axvline(2.5, color=GRID, lw=1.5)
    ax.axhline(0.5e6, color=GRID, lw=1.5)
    ax.set_xlim(0.5, 4.5)
    ax.set_ylim(0, max(l["base"] for l in R["levers"]) * 1.2)
    ax.set_xlabel("Implementation effort (1 = config change, 5 = programme)")
    ax.set_ylabel("Annual value, base case")
    ax.yaxis.set_major_formatter(eur_m)
    ax.set_title("Impact vs effort: blue = quick wins (effort ≤ 2.5)")
    caption(fig, "Effort scores are analyst judgement (see assumptions.py, LEVER_META).")
    save(fig, "08_impact_effort.png")


def business_case():
    bcs = R["business_case"]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    import importlib.util, sys
    sys.path.insert(0, str(ROOT / "src"))
    spec = importlib.util.spec_from_file_location("an", ROOT / "src" / "02_analyze.py")
    an = importlib.util.module_from_spec(spec); spec.loader.exec_module(an)
    for s, color in [("conservative", ORANGE), ("base", BLUE), ("optimistic", AQUA)]:
        bc = an.business_case(R["totals"][s])
        ys = [-bcs["one_time_cost_eur"]] + [f["cumulative"] for f in bc["flows"]]
        ax.plot(range(4), ys, color=color, lw=2, marker="o", ms=5)
        ax.text(3.08, ys[-1], f"{s.title()}: €{ys[-1]/1e6:.1f}M", va="center", fontsize=8.5)
    ax.axhline(0, color=TEXT, lw=0.8)
    ax.set_xticks(range(4), ["Start", "Year 1", "Year 2", "Year 3"])
    ax.set_xlim(-0.2, 3.9)
    ax.yaxis.set_major_formatter(eur_m)
    ax.grid(axis="x", visible=False)
    ax.set_title(f"Cumulative net benefit: base case pays back in {bcs['payback_months']:.0f} months")
    caption(fig, f"Illustrative cost: €{bcs['one_time_cost_eur']/1e3:.0f}k one-time + €{bcs['annual_run_cost_eur']/1e3:.0f}k/yr; "
                 f"value ramp {', '.join(f'{r:.0%}' for r in bcs['ramp_up'])} in years 1-3.")
    save(fig, "09_business_case.png")


def variants():
    v = pd.read_csv(RES / "top_variants.csv").head(8)[::-1]
    lab = v.variant.str.replace("Create Purchase Order Item", "Create PO").str.replace("Vendor creates invoice", "Vendor invoice") \
        .str.replace("Record Goods Receipt", "GR").str.replace("Record Invoice Receipt", "Record invoice") \
        .str.replace("Clear Invoice", "Pay").str.replace("Remove Payment Block", "Remove block") \
        .str.replace("Record Service Entry Sheet", "Service entry").str.replace("Receive Order Confirmation", "Order conf.") \
        .str.replace("Create Purchase Requisition Item", "Create PR")
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.barh(range(len(v)), v.share, color=BLUE, height=0.6, zorder=2)
    for i, s in enumerate(v.share):
        ax.text(s + 0.003, i, f"{s:.1%}", va="center", fontsize=8.5)
    ax.set_yticks(range(len(v)), lab, fontsize=7.5)
    ax.xaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
    ax.grid(axis="y", visible=False)
    top8 = pd.read_csv(RES / "top_variants.csv").head(8).share.sum()
    ax.set_title(f"Top 8 of {B['variants']:,} process variants cover only {top8:.0%} of items")
    save(fig, "10_top_variants.png")


if __name__ == "__main__":
    for f in (value_by_lever, waterfall, tornado, payment_days, hotspots, vendor_pareto, monthly, impact_effort,
              business_case, variants):
        f()
    print(sorted(p.name for p in OUT.iterdir()))
