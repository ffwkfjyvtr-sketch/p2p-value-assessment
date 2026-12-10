"""Generate dashboard/index.html: a self-contained interactive value calculator.

All figures are embedded from results/; the JS value function mirrors value() in 02_analyze.py.
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import assumptions as A  # noqa: E402

spec = importlib.util.spec_from_file_location("an", ROOT / "src" / "02_analyze.py")
an = importlib.util.module_from_spec(spec)
spec.loader.exec_module(an)

R = json.loads((ROOT / "results" / "results.json").read_text())
cf = pd.read_parquet(ROOT / "results" / "case_features.parquet")

pay = {}
for terms in (30, 45, 60, 75, 90):
    pay[terms] = an.payment_drivers(cf, dict(A.get("base"), payment_terms_days=terms))

p = cf.dropna(subset=["pay_days"])
p = p[p.pay_days <= 150]
bins = np.arange(0, 151, 5)
hist = np.histogram(p.pay_days, bins=bins, weights=p.value)[0]

g = pd.read_csv(ROOT / "results" / "hotspots_spend_area.csv")
g = g[g["items"] >= 100]
hot = g[["spend_area", "items", "spend_eur", "rework_rate", "payment_block_rate", "maverick_spend_eur", "median_pay_days"]].round(4).to_dict("records")

keys = ["rework_touches", "payment_block_removals_manual", "invoices_recorded_manual", "maverick_spend_eur", "spend_eur",
        "items", "variants", "automation_rate", "clean_case_rate", "median_throughput_days", "invoice_automation_rate",
        "maverick_rate", "payment_block_case_rate", "vendors"]
DATA = {
    "B": {k: R["baseline"][k] for k in keys},
    "PAY": pay,
    "A": {k: {s: v[s] for s in A.SCENARIOS} for k, v in A.ASSUMPTIONS.items()},
    "LABEL": {k: v["label"] for k, v in A.ASSUMPTIONS.items()},
    "LEVERS": [[l["key"], l["name"]] for l in R["levers"]],
    "BC": {k: A.BUSINESS_CASE[k] for k in A.BUSINESS_CASE},
    "HIST": [round(float(x)) for x in hist],
    "HOT": hot,
    "CHECK": R["totals"]["base"],
}

TEMPLATE = (ROOT / "src" / "dashboard_template.html").read_text(encoding="utf-8")
out = ROOT / "dashboard" / "index.html"
out.parent.mkdir(exist_ok=True)
out.write_text(TEMPLATE.replace("/*__DATA__*/null", json.dumps(DATA, default=float)), encoding="utf-8")
print(out, out.stat().st_size)
