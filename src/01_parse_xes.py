"""Stream-parse the BPI Challenge 2019 XES log into two Parquet tables.

cases.parquet  - one row per PO item (case attributes)
events.parquet - one row per event (case_id, activity, timestamp, user, cumulative net worth)
"""
from pathlib import Path
import xml.etree.ElementTree as ET

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "BPI_Challenge_2019.xes"
OUT = ROOT / "data" / "processed"

CASE_KEYS = {
    "concept:name": "case_id",
    "Purchasing Document": "po",
    "Item": "item",
    "Item Type": "item_type",
    "Item Category": "item_category",
    "GR-Based Inv. Verif.": "gr_based_iv",
    "Goods Receipt": "goods_receipt",
    "Document Type": "doc_type",
    "Company": "company",
    "Spend area text": "spend_area",
    "Sub spend area text": "sub_spend_area",
    "Spend classification text": "spend_class",
    "Vendor": "vendor",
    "Source": "source",
}
EVENT_KEYS = {
    "concept:name": "activity",
    "time:timestamp": "timestamp",
    "User": "user",
    "Cumulative net worth (EUR)": "net_worth",
}


def parse():
    cases, events = [], []
    case, in_event, ev = None, False, None
    for action, el in ET.iterparse(RAW, events=("start", "end")):
        tag = el.tag
        if action == "start":
            if tag == "trace":
                case = {}
            elif tag == "event":
                in_event, ev = True, {}
            continue
        # end
        if tag in ("string", "date", "float", "boolean") and case is not None:
            k, v = el.get("key"), el.get("value")
            if in_event:
                if k in EVENT_KEYS:
                    ev[EVENT_KEYS[k]] = v
            elif k in CASE_KEYS:
                case[CASE_KEYS[k]] = v
        elif tag == "event":
            ev["case_id"] = case.get("case_id")  # trace attrs precede events
            events.append(ev)
            in_event = False
            el.clear()
        elif tag == "trace":
            # case_id may come after events in some writers: backfill
            cid = case.get("case_id")
            for e in reversed(events):
                if e["case_id"] is not None:
                    break
                e["case_id"] = cid
            cases.append(case)
            case = None
            el.clear()
    return pd.DataFrame(cases), pd.DataFrame(events)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cases, events = parse()
    for c in ("gr_based_iv", "goods_receipt"):
        cases[c] = cases[c].eq("true")
    events["timestamp"] = pd.to_datetime(events["timestamp"], utc=True, format="ISO8601")
    events["net_worth"] = events["net_worth"].astype(float)
    events = events.sort_values(["case_id", "timestamp"], kind="stable").reset_index(drop=True)
    for c in ("activity", "user"):
        events[c] = events[c].astype("category")
    cases.to_parquet(OUT / "cases.parquet", index=False)
    events.to_parquet(OUT / "events.parquet", index=False)
    print(f"cases: {len(cases):,}  events: {len(events):,}")
    print(f"time range: {events.timestamp.min()} -> {events.timestamp.max()}")


if __name__ == "__main__":
    main()
