"""Baseline KPIs, value-lever drivers, value quantification, sensitivity and business case.

Writes results/results.json plus CSV tables used by the charts, deck, Excel model and dashboard.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import assumptions as A

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
RES = ROOT / "results"

REWORK = [
    "Change Quantity", "Change Price", "Delete Purchase Order Item", "Change Approval for Purchase Order",
    "Cancel Invoice Receipt", "Change Delivery Indicator", "Cancel Goods Receipt", "Reactivate Purchase Order Item",
    "Block Purchase Order Item", "Cancel Subsequent Invoice", "Change Storage Location", "Change Currency",
    "Change Final Invoice Indicator", "Change payment term", "Change Rejection Indicator", "Update Order Confirmation",
]
INTERNAL_EXCLUDE_PREFIX = ("Vendor ",)  # vendor-side events are not internal work


# ---------------------------------------------------------------------------------------------
# Load & scope
# ---------------------------------------------------------------------------------------------
def load():
    cases = pd.read_parquet(PROC / "cases.parquet")
    ev = pd.read_parquet(PROC / "events.parquet")
    ev["activity"] = ev["activity"].astype(str)
    ev["utype"] = ev["user"].astype(str).str.extract(r"^([a-zA-Z]+)")[0]  # user / batch / NONE

    po = (ev[ev.activity == "Create Purchase Order Item"].groupby("case_id")
          .agg(po_ts=("timestamp", "min"), value=("net_worth", "first")))
    cases = cases.merge(po, left_on="case_id", right_index=True, how="left")
    # Scope: PO items created in calendar year 2018 = one full year of activity
    cases = cases[cases.po_ts.dt.year == 2018].copy()
    ev = ev[ev.case_id.isin(cases.case_id)]
    # Drop events with implausible timestamps (system defaults like 1948)
    ev = ev[ev.timestamp >= pd.Timestamp("2017-01-01", tz="UTC")]
    return cases.set_index("case_id"), ev


def case_features(cases, ev):
    first = ev.groupby(["case_id", "activity"]).timestamp.min().unstack()
    f = pd.DataFrame(index=cases.index)
    f["po_ts"] = cases.po_ts
    f["inv_ts"] = first["Vendor creates invoice"].reindex(f.index)
    f["clear_ts"] = first["Clear Invoice"].reindex(f.index)
    f["gr_ts"] = first["Record Goods Receipt"].reindex(f.index)
    f["rir_ts"] = first["Record Invoice Receipt"].reindex(f.index)

    manual = ev[ev.utype == "user"]
    rw = manual[manual.activity.isin(REWORK)]
    f["rework_touches"] = rw.groupby("case_id").size().reindex(f.index, fill_value=0)
    pb = ev[ev.activity == "Remove Payment Block"]
    f["pb_removals"] = pb.groupby("case_id").size().reindex(f.index, fill_value=0)
    f["pb_removals_manual"] = pb[pb.utype == "user"].groupby("case_id").size().reindex(f.index, fill_value=0)
    f["inv_manual"] = (manual.activity == "Record Invoice Receipt").groupby(manual.case_id).sum().reindex(f.index, fill_value=0)
    internal = ev[~ev.activity.str.startswith(INTERNAL_EXCLUDE_PREFIX) & ev.utype.isin(["user", "batch"])]
    f["internal_events"] = internal.groupby("case_id").size().reindex(f.index, fill_value=0)
    f["manual_events"] = manual.groupby("case_id").size().reindex(f.index, fill_value=0)

    f["maverick"] = (f.inv_ts < f.po_ts)
    days = (f.clear_ts - f.inv_ts).dt.total_seconds() / 86400
    f["pay_days"] = days.where((days >= 0) & (days <= 365))
    f["throughput_days"] = ((f.clear_ts - f.po_ts).dt.total_seconds() / 86400).where(lambda d: (d >= 0) & (d <= 730))
    f["clean"] = (f.rework_touches == 0) & (f.pb_removals == 0)
    return pd.concat([cases, f.drop(columns="po_ts")], axis=1)


# ---------------------------------------------------------------------------------------------
# Baseline KPIs & drivers
# ---------------------------------------------------------------------------------------------
def payment_drivers(df, a):
    """Payment-timing drivers that depend on assumed terms."""
    paid = df[df.pay_days.notna()]
    v, d = paid.value, paid.pay_days
    due, tol, win = a["payment_terms_days"], a["early_payment_tolerance_days"], a["discount_window_days"]
    early_days = np.clip(due - tol - d, 0, None)
    late_days = np.clip(d - due, 0, None)
    after_window = d > win
    return {
        "paid_spend": float(v.sum()),
        "paid_items": int(len(paid)),
        "on_time_rate_count": float((d <= due).mean()),
        "late_rate_count": float((d > due).mean()),
        "late_rate_value": float(v[d > due].sum() / v.sum()),
        "early_rate_count": float((d < due - tol).mean()),
        "early_rate_value": float(v[d < due - tol].sum() / v.sum()),
        "discount_window_capture_value": float(v[d <= win].sum() / v.sum()),
        "early_value_days": float((v * early_days).sum()),
        "late_value_days": float((v * late_days).sum()),
        "avg_pay_days_after_window_vw": float((v[after_window] * d[after_window]).sum() / v[after_window].sum()),
        "median_pay_days": float(d.median()),
    }


def baseline(df, ev):
    internal = ev[~ev.activity.str.startswith(INTERNAL_EXCLUDE_PREFIX) & ev.utype.isin(["user", "batch"])]
    b = {
        "items": int(len(df)),
        "purchase_orders": int(df.po.nunique()),
        "vendors": int(df.vendor.nunique()),
        "companies": int(df.company.nunique()),
        "spend_eur": float(df.value.sum()),
        "events": int(len(ev)),
        "variants": int(ev.groupby("case_id").activity.agg(tuple).nunique()),
        "automation_rate": float((internal.utype == "batch").mean()),
        "manual_events": int((ev.utype == "user").sum()),
        "clean_case_rate": float(df.clean.mean()),
        "rework_case_rate": float((df.rework_touches > 0).mean()),
        "rework_touches": int(df.rework_touches.sum()),
        "rework_touches_per_100": float(df.rework_touches.sum() / len(df) * 100),
        "payment_block_case_rate": float((df.pb_removals > 0).mean()),
        "payment_block_removals": int(df.pb_removals.sum()),
        "payment_block_removals_manual": int(df.pb_removals_manual.sum()),
        "invoices_recorded": int(ev[ev.activity == "Record Invoice Receipt"].shape[0]),
        "invoices_recorded_manual": int(df.inv_manual.sum()),
        "maverick_items": int(df.maverick.sum()),
        "maverick_rate": float(df.maverick.mean()),
        "maverick_spend_eur": float(df.loc[df.maverick, "value"].sum()),
        "median_throughput_days": float(df.throughput_days.median()),
        "pct_pb_invoice_before_gr": float((df.rir_ts < df.gr_ts)[df.pb_removals > 0].mean()),
    }
    b["invoice_automation_rate"] = 1 - b["invoices_recorded_manual"] / b["invoices_recorded"]
    b.update(payment_drivers(df, A.get("base")))
    return b


# ---------------------------------------------------------------------------------------------
# Value model
# ---------------------------------------------------------------------------------------------
LEVERS = [
    ("rework", "Reduce PO rework (price/qty changes, cancellations)"),
    ("payment_blocks", "Auto-release payment blocks within tolerance"),
    ("invoice_automation", "Automate manual invoice recording"),
    ("maverick", "Stop after-the-fact (maverick) purchasing"),
    ("discounts", "Capture early-payment discounts"),
    ("working_capital", "Pay on due date, not early (working capital)"),
    ("late_payments", "Eliminate late payments"),
]


def value(b, df, a):
    p = payment_drivers(df, a)
    t = a["cost_per_manual_touch_eur"]
    out = {}
    out["rework"] = b["rework_touches"] * t * a["rework_reduction"]
    out["payment_blocks"] = b["payment_block_removals_manual"] * t * a["payment_block_reduction"]
    out["invoice_automation"] = b["invoices_recorded_manual"] * t * a["invoice_automation_share"]
    out["maverick"] = b["maverick_spend_eur"] * a["maverick_price_leakage"] * a["maverick_preventable_share"]
    # discounts: net of financing cost of paying earlier than today
    days_pulled_forward = max(p["avg_pay_days_after_window_vw"] - a["discount_window_days"], 0)
    net_rate = a["discount_rate"] - a["cost_of_capital"] * days_pulled_forward / 365
    gap = max(a["discount_target_capture"] - p["discount_window_capture_value"], 0)
    out["discounts"] = p["paid_spend"] * a["discount_eligible_spend_share"] * gap * max(net_rate, 0)
    # working capital: annual financing benefit of paying on due date (non-discount spend only)
    cash = p["early_value_days"] / 365 * a["wc_capture_share"] * (1 - a["discount_eligible_spend_share"])
    out["working_capital"] = cash * a["cost_of_capital"]
    out["late_payments"] = (p["late_value_days"] / 365 * a["late_interest_rate"]
                            * a["late_interest_claim_rate"] * a["late_payment_reduction"])
    out["_one_time_cash_release"] = cash
    return out


def scenario_table(b, df):
    rows = {}
    for s in A.SCENARIOS:
        rows[s] = value(b, df, A.get(s))
    return rows


def tornado(b, df):
    base_a = A.get("base")
    base_total = sum(v for k, v in value(b, df, base_a).items() if not k.startswith("_"))
    rows = []
    for k, spec in A.ASSUMPTIONS.items():
        if spec["conservative"] == spec["optimistic"]:
            continue
        lo = dict(base_a, **{k: spec["conservative"]})
        hi = dict(base_a, **{k: spec["optimistic"]})
        tl = sum(v for kk, v in value(b, df, lo).items() if not kk.startswith("_"))
        th = sum(v for kk, v in value(b, df, hi).items() if not kk.startswith("_"))
        rows.append({"driver": spec["label"], "low": tl, "high": th, "swing": abs(th - tl)})
    return base_total, sorted(rows, key=lambda r: -r["swing"])


def terms_sensitivity(b, df):
    rows = []
    for terms in (30, 45, 60, 90):
        a = dict(A.get("base"), payment_terms_days=terms)
        v = value(b, df, a)
        p = payment_drivers(df, a)
        rows.append({"terms_days": terms, "late_rate_value": p["late_rate_value"],
                     "early_rate_value": p["early_rate_value"],
                     "working_capital": v["working_capital"], "late_payments": v["late_payments"],
                     "one_time_cash_release": v["_one_time_cash_release"],
                     "total": sum(x for k, x in v.items() if not k.startswith("_"))})
    return rows


def business_case(annual_value):
    bc = A.BUSINESS_CASE
    flows, cum, payback = [], -bc["one_time_cost_eur"], None
    for y, r in enumerate(bc["ramp_up"], start=1):
        net = annual_value * r - bc["annual_run_cost_eur"]
        prev = cum
        cum += net
        if payback is None and cum >= 0 and net > 0:
            payback = round(12 * (y - 1 + (-prev) / net), 1)
        flows.append({"year": y, "benefit": annual_value * r, "run_cost": bc["annual_run_cost_eur"], "net": net, "cumulative": cum})
    npv = -bc["one_time_cost_eur"] + sum(f["net"] / (1 + bc["discount_rate"]) ** f["year"] for f in flows)
    total_cost = bc["one_time_cost_eur"] + bc["annual_run_cost_eur"] * len(flows)
    total_benefit = sum(f["benefit"] for f in flows)
    return {"flows": flows, "npv_3y": npv, "roi_3y": (total_benefit - total_cost) / total_cost,
            "payback_months": payback, **{k: v for k, v in bc.items() if k != "ramp_up"}, "ramp_up": bc["ramp_up"]}


# ---------------------------------------------------------------------------------------------
# Hotspots, process map, trends
# ---------------------------------------------------------------------------------------------
def hotspots(df, b):
    t = A.get("base")["cost_per_manual_touch_eur"]
    d = df.assign(spend_area=df.spend_area.replace("", "(blank)"))
    g = d.groupby("spend_area").agg(
        items=("value", "size"), spend_eur=("value", "sum"),
        rework_rate=("rework_touches", lambda s: (s > 0).mean()), rework_touches=("rework_touches", "sum"),
        payment_block_rate=("pb_removals", lambda s: (s > 0).mean()),
        maverick_rate=("maverick", "mean"), maverick_spend_eur=("value", lambda s: s[d.loc[s.index, "maverick"]].sum()),
        manual_events=("manual_events", "sum"), median_pay_days=("pay_days", "median"),
    ).sort_values("spend_eur", ascending=False)
    g["manual_cost_eur"] = g.manual_events * t
    v = d.groupby("vendor").agg(items=("value", "size"), spend_eur=("value", "sum"),
                                rework_touches=("rework_touches", "sum"),
                                payment_block_removals=("pb_removals", "sum"),
                                maverick_items=("maverick", "sum"))
    v["friction_touches"] = v.rework_touches + v.payment_block_removals
    v = v.sort_values("friction_touches", ascending=False)
    v["cum_share_friction"] = v.friction_touches.cumsum() / v.friction_touches.sum()
    return g, v


def process_map(ev, top_n=12):
    acts = ev.activity.value_counts().head(top_n).index
    e = ev[ev.activity.isin(acts)][["case_id", "activity", "timestamp"]]
    e = e.sort_values(["case_id", "timestamp"], kind="stable")
    nxt = e.groupby("case_id").activity.shift(-1)
    dfg = pd.DataFrame({"src": e.activity, "dst": nxt}).dropna().value_counts().rename("count").reset_index()
    nodes = ev.activity.value_counts().head(top_n).rename("count").reset_index()
    return nodes, dfg


def variants(ev, top=10):
    v = ev.groupby("case_id").activity.agg(" > ".join).value_counts()
    out = (v / v.sum()).head(top).rename("share").reset_index().rename(columns={"activity": "variant"})
    out["cases"] = v.head(top).values
    return out


def monthly(df):
    m = df.assign(month=df.po_ts.dt.tz_localize(None).dt.to_period("M").astype(str)).groupby("month").agg(
        items=("value", "size"), spend_eur=("value", "sum"),
        rework_rate=("rework_touches", lambda s: (s > 0).mean()),
        payment_block_rate=("pb_removals", lambda s: (s > 0).mean()),
        maverick_rate=("maverick", "mean"), clean_case_rate=("clean", "mean"))
    return m


def rework_by_activity(ev):
    rw = ev[(ev.utype == "user") & ev.activity.isin(REWORK)]
    return rw.activity.value_counts().rename("touches").reset_index()


def main():
    RES.mkdir(exist_ok=True)
    cases, ev = load()
    df = case_features(cases, ev)
    b = baseline(df, ev)
    scen = scenario_table(b, df)
    base_total, torn = tornado(b, df)
    terms = terms_sensitivity(b, df)
    totals = {s: sum(v for k, v in scen[s].items() if not k.startswith("_")) for s in scen}
    bc = business_case(totals["base"])
    bc["by_scenario"] = {s: {k: business_case(totals[s])[k] for k in ("npv_3y", "roi_3y", "payback_months")} for s in totals}
    g, v = hotspots(df, b)
    nodes, dfg = process_map(ev)

    results = {
        "scope": "PO items created 1 Jan - 31 Dec 2018 (BPI Challenge 2019 event log)",
        "baseline": b,
        "levers": [{"key": k, "name": n, **{s: scen[s][k] for s in scen}} for k, n in LEVERS],
        "totals": totals,
        "one_time_cash_release": {s: scen[s]["_one_time_cash_release"] for s in scen},
        "tornado": torn,
        "terms_sensitivity": terms,
        "business_case": bc,
        "assumptions": A.ASSUMPTIONS,
        "vendor_concentration": {
            "vendors_for_50pct_friction": int((v.cum_share_friction < 0.5).sum() + 1),
            "vendors_for_80pct_friction": int((v.cum_share_friction < 0.8).sum() + 1),
            "vendors_with_friction": int((v.friction_touches > 0).sum()),
        },
    }
    (RES / "results.json").write_text(json.dumps(results, indent=2, default=float))
    df[["value", "pay_days", "throughput_days", "rework_touches", "pb_removals", "maverick", "clean", "spend_area", "company", "vendor", "item_category"]].assign(
        spend_area=lambda d: d.spend_area.replace("", "(blank)")).to_parquet(RES / "case_features.parquet")
    results["lever_meta"] = A.LEVER_META
    (RES / "results.json").write_text(json.dumps(results, indent=2, default=float))
    g.to_csv(RES / "hotspots_spend_area.csv")
    v.head(50).to_csv(RES / "hotspots_vendors_top50.csv")
    nodes.to_csv(RES / "process_nodes.csv", index=False)
    dfg.to_csv(RES / "process_edges.csv", index=False)
    variants(ev).to_csv(RES / "top_variants.csv", index=False)
    monthly(df).to_csv(RES / "monthly_kpis.csv")
    rework_by_activity(ev).to_csv(RES / "rework_by_activity.csv", index=False)

    print(json.dumps(b, indent=1, default=float))
    for l in results["levers"]:
        print(f"{l['name']:<55} {l['conservative']/1e6:6.2f} {l['base']/1e6:6.2f} {l['optimistic']/1e6:6.2f} M")
    print("TOTAL", {k: round(x / 1e6, 2) for k, x in totals.items()})
    print("cash release", {k: round(x / 1e6, 1) for k, x in results["one_time_cash_release"].items()})
    print("BC", {k: bc[k] for k in ("npv_3y", "roi_3y", "payback_months")})
    print(results["vendor_concentration"])
    print(pd.DataFrame(terms).to_string())


if __name__ == "__main__":
    main()
