#!/usr/bin/env python3
"""Summarize Bytex sweep2b: one CSV row per variant + robust selection.

Selection rule pre-registered in PREREGISTRATION2B.md, applied
mechanically per configuration across the 3 nested catalogs:
eligible = return>0 and PF>1 in >=2/3 catalogs, median catalog
return > 0, positions >=30 at 20k and 40k, and wide-grid family
median return at 20k > -0.30% (EMA baseline). Anchors at 20k must
reproduce sweep1 v09 (+1.78916%, 73 pos) and v26 (+1.94489%, 72 pos)
or the run is declared invalid. Failed variants stay in the CSV.
"""
import argparse
import csv
import json
import os
import statistics
import sys

EMA_BASELINE = -0.30
ANCHORS = {  # config -> (return_pct, positions) at 20000 bars, sweep1
    "g-stop3-tgt3": (1.78916, 73),
    "c-stop3-tgt3-cmo-m20": (1.94489, 72),
}


def lower_keys(obj):
    if isinstance(obj, dict):
        return {str(k).lower(): lower_keys(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [lower_keys(v) for v in obj]
    return obj


def num(v):
    return v if isinstance(v, (int, float)) else None


def read_result(path):
    with open(path) as f:
        r = lower_keys(json.load(f))
    usdt = next((c for c in r.get("currencies", [])
                 if str(c.get("currency", "")).upper() == "USDT"), None)
    trades = r.get("trades", {})
    return {
        "return_pct": num(usdt.get("returnpercent")) if usdt else None,
        "profit_factor": num(usdt.get("profitfactor")) if usdt else None,
        "max_dd_pct": num(usdt.get("maxdrawdownpercent")) if usdt else None,
        "sharpe": num(usdt.get("sharperatio")) if usdt else None,
        "commissions": num(usdt.get("totalcommissions")) if usdt else None,
        "positions": num(trades.get("totalpositions")),
        "closed": num(trades.get("closedpositions")),
        "win_rate": num(trades.get("winrate")),
    }


def fmt(v):
    if v is None:
        return ""
    return f"{v:.6g}" if isinstance(v, float) else str(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", required=True)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--note", required=True)
    args = ap.parse_args()
    with open(os.path.join(args.variants, "manifest.json")) as f:
        manifest = json.load(f)
    rows = []
    for e in manifest:
        vdir = os.path.join(args.variants, e["variant"])
        row = {"variant": e["variant"], "config": e["config"],
               "family": e["family"], "catalog_bars": e["catalog_bars"],
               "overrides": json.dumps(e["overrides"], sort_keys=True),
               "node_edits": json.dumps(e["node_edits"], sort_keys=True),
               "status": "no_result", "failure": ""}
        sp = os.path.join(vdir, "status.txt")
        if os.path.exists(sp):
            row["status"] = open(sp).read().strip() or row["status"]
        rp = os.path.join(vdir, "result.json")
        if os.path.exists(rp):
            try:
                row.update(read_result(rp))
                if row["status"] == "no_result":
                    row["status"] = "ok"
            except Exception as exc:
                row["status"] = "result_unreadable"
                row["failure"] = str(exc)[:200]
        rows.append(row)

    by_config = {}
    for r in rows:
        by_config.setdefault(r["config"], {})[r["catalog_bars"]] = r
    grid20 = [r["return_pct"] for r in rows
              if r["family"] == "wide_grid" and r["catalog_bars"] == 20000
              and r.get("return_pct") is not None]
    grid_median = statistics.median(grid20) if grid20 else None

    anchor_ok, anchor_lines = True, []
    for cfg, (exp_ret, exp_pos) in ANCHORS.items():
        r = by_config.get(cfg, {}).get(20000, {})
        ok = (r.get("return_pct") is not None
              and abs(r["return_pct"] - exp_ret) < 0.01
              and r.get("positions") == exp_pos)
        anchor_ok = anchor_ok and ok
        anchor_lines.append(
            f"Anchor {cfg}@20000: return={fmt(r.get('return_pct'))}% "
            f"positions={fmt(r.get('positions'))} expected "
            f"{exp_ret}%/{exp_pos} -> {'OK' if ok else 'MISMATCH'}")

    verdicts = []
    for cfg, cats in sorted(by_config.items()):
        ok_rows = [cats[b] for b in (10000, 20000, 40000)
                   if cats.get(b, {}).get("return_pct") is not None]
        wins = sum(1 for r in ok_rows
                   if r["return_pct"] > 0 and (r.get("profit_factor") or 0) > 1)
        rets = [r["return_pct"] for r in ok_rows]
        med = statistics.median(rets) if rets else None
        pfs = [r["profit_factor"] for r in ok_rows
               if r.get("profit_factor") is not None]
        pos_ok = all((cats.get(b, {}).get("positions") or 0) >= 30
                     for b in (20000, 40000))
        eligible = bool(anchor_ok and wins >= 2 and med is not None
                        and med > 0 and pos_ok
                        and grid_median is not None
                        and grid_median > EMA_BASELINE)
        verdicts.append({
            "config": cfg, "family": ok_rows[0]["family"] if ok_rows else "",
            "catalogs_ok": len(ok_rows), "wins": wins,
            "median_return_pct": med,
            "min_pf": min(pfs) if pfs else None,
            "max_dd_pct_20k": cats.get(20000, {}).get("max_dd_pct"),
            "pos_ok": pos_ok, "eligible": eligible})
    eligible = sorted((v for v in verdicts if v["eligible"]),
                      key=lambda v: (-(v["median_return_pct"] or 0),
                                     -(v["min_pf"] or 0),
                                     v["max_dd_pct_20k"]
                                     if v["max_dd_pct_20k"] is not None
                                     else 1e18))
    for r in rows:
        v = next(x for x in verdicts if x["config"] == r["config"])
        r["config_wins"] = v["wins"]
        r["config_median_return_pct"] = v["median_return_pct"]
        r["eligible"] = v["eligible"]

    fields = ["variant", "config", "family", "catalog_bars", "status",
              "failure", "overrides", "node_edits", "return_pct",
              "profit_factor", "positions", "closed", "win_rate",
              "max_dd_pct", "sharpe", "commissions", "config_wins",
              "config_median_return_pct", "eligible"]
    with open(args.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: fmt(r.get(k)) for k in fields})

    lines = ["# Sweep2b robust-selection note (pre-registered rule)", "",
             f"Variants: {len(rows)}; with result: "
             f"{sum(1 for r in rows if r.get('return_pct') is not None)}; "
             f"configs eligible: {len(eligible)}.",
             f"Wide-grid median return @20000: {fmt(grid_median)}% "
             f"(gate > {EMA_BASELINE}%)."] + anchor_lines + [""]
    for v in verdicts:
        lines.append(f"- {v['config']}: wins {v['wins']}/3 "
                     f"median={fmt(v['median_return_pct'])}% "
                     f"minPF={fmt(v['min_pf'])} pos_ok={v['pos_ok']} "
                     f"eligible={v['eligible']}")
    if not anchor_ok:
        lines += ["", "RUN INVALID: anchor mismatch; do not conclude, "
                  "do not PR. Investigate catalog/engine change first."]
    elif eligible:
        t = eligible[0]
        lines += ["", f"SELECTED (robust): {t['config']} "
                  f"median={fmt(t['median_return_pct'])}% "
                  f"wins={t['wins']}/3 minPF={fmt(t['min_pf'])}. "
                  "Next: rerun 2x @20000 exact reproduction, package "
                  "honestly, PR + DoraHacks; do not extend the grid."]
    else:
        lines += ["", "SELECTED: none. Do not PR these numbers; pivot "
                  "hypothesis/track, do not cherry-pick a single row."]
    with open(args.note, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
