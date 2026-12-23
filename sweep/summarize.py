#!/usr/bin/env python3
"""Summarize a Bytex sweep into one CSV row per variant.

Original tooling. Reads manifest.json plus each variant's engine
result.json (copied unchanged by the workflow) and validate status,
then writes sweep-summary.csv and a robust-selection note. Figures come
only from result.json; a variant that failed validation or produced no
result stays in the CSV with its failure reason, never dropped.

Selection rule (pre-registered in PREREGISTRATION.md, applied here
mechanically): eligible = positions >= 30, profit factor >= 1.0,
return > 0, and the variant's family median return (its one-factor
neighbours, control included for single-variant families) beats the
EMA baseline of -0.30%. Eligible variants rank by family median return,
then profit factor, then lower max drawdown percent. The single best
return alone never wins: an isolated spike in a losing family is
reported as fragile, not selected.
"""
import argparse
import csv
import json
import os
import statistics
import sys

EMA_BASELINE_RETURN = -0.30  # percent, evidence run 51439609225
MIN_POSITIONS = 30


def lower_keys(obj):
    if isinstance(obj, dict):
        return {str(k).lower(): lower_keys(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [lower_keys(v) for v in obj]
    return obj


def num(value):
    return value if isinstance(value, (int, float)) else None


def read_result(path):
    with open(path) as f:
        r = lower_keys(json.load(f))
    usdt = None
    for c in r.get("currencies", []):
        if str(c.get("currency", "")).upper() == "USDT":
            usdt = c
            break
    trades = r.get("trades", {})
    return {
        "return_pct": num(usdt.get("returnpercent")) if usdt else None,
        "ending_balance": num(usdt.get("endingbalance")) if usdt else None,
        "total_pnl": num(usdt.get("totalpnl")) if usdt else None,
        "commissions": num(usdt.get("totalcommissions")) if usdt else None,
        "max_dd": num(usdt.get("maxdrawdown")) if usdt else None,
        "max_dd_pct": num(usdt.get("maxdrawdownpercent")) if usdt else None,
        "sharpe": num(usdt.get("sharperatio")) if usdt else None,
        "sortino": num(usdt.get("sortinoratio")) if usdt else None,
        "profit_factor": num(usdt.get("profitfactor")) if usdt else None,
        "expectancy": num(usdt.get("expectancy")) if usdt else None,
        "positions": num(trades.get("totalpositions")),
        "closed": num(trades.get("closedpositions")),
        "win_rate": num(trades.get("winrate")),
        "long_positions": num(trades.get("longpositions")),
        "short_positions": num(trades.get("shortpositions")),
        "faulted": ";".join(r.get("faultedstrategies") or []),
    }


def fmt(value):
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", required=True, help="dir with manifest.json + variant dirs")
    ap.add_argument("--csv", required=True)
    ap.add_argument("--note", required=True)
    args = ap.parse_args()

    with open(os.path.join(args.variants, "manifest.json")) as f:
        manifest = json.load(f)

    rows = []
    for entry in manifest:
        variant = entry["variant"]
        vdir = os.path.join(args.variants, variant)
        row = {
            "variant": variant,
            "family": entry["family"],
            "overrides": json.dumps(entry["overrides"], sort_keys=True),
            "node_edits": json.dumps(entry["node_edits"], sort_keys=True),
            "mirror": entry["mirror"],
            "status": "no_result",
            "failure": "",
        }
        status_path = os.path.join(vdir, "status.txt")
        if os.path.exists(status_path):
            with open(status_path) as f:
                row["status"] = f.read().strip() or row["status"]
        result_path = os.path.join(vdir, "result.json")
        if os.path.exists(result_path):
            try:
                row.update(read_result(result_path))
                if row["status"] == "no_result":
                    row["status"] = "ok"
            except Exception as exc:  # keep the row, name the failure
                row["status"] = "result_unreadable"
                row["failure"] = str(exc)[:200]
        rows.append(row)

    # Family neighbourhood medians (robustness against isolated spikes).
    by_family = {}
    for row in rows:
        if row.get("return_pct") is not None:
            by_family.setdefault(row["family"], []).append(row["return_pct"])
    control_return = next((r["return_pct"] for r in rows
                           if r["family"] == "control" and r.get("return_pct") is not None), None)
    for row in rows:
        vals = by_family.get(row["family"], [])
        if row["family"] in ("control", "two_direction") and control_return is not None:
            vals = vals + [control_return] if row["family"] != "control" else vals
        row["family_median_return_pct"] = statistics.median(vals) if vals else None
        row["family_n"] = len(vals)

    for row in rows:
        pf, ret = row.get("profit_factor"), row.get("return_pct")
        pos, med = row.get("positions"), row.get("family_median_return_pct")
        row["eligible"] = bool(
            ret is not None and ret > 0 and pf is not None and pf >= 1.0
            and pos is not None and pos >= MIN_POSITIONS
            and med is not None and med > EMA_BASELINE_RETURN)
    eligible = sorted(
        (r for r in rows if r["eligible"]),
        key=lambda r: (-(r["family_median_return_pct"] or 0),
                       -(r["profit_factor"] or 0),
                       r.get("max_dd_pct") if r.get("max_dd_pct") is not None else 1e18))

    fields = ["variant", "family", "status", "failure", "overrides", "node_edits",
              "mirror", "return_pct", "family_median_return_pct", "family_n",
              "profit_factor", "positions", "closed", "win_rate",
              "long_positions", "short_positions", "max_dd", "max_dd_pct",
              "sharpe", "sortino", "expectancy", "ending_balance", "total_pnl",
              "commissions", "faulted", "eligible"]
    with open(args.csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: fmt(row.get(k)) for k in fields})

    best_single = max((r for r in rows if r.get("return_pct") is not None),
                      key=lambda r: r["return_pct"], default=None)
    lines = [
        "# Sweep robust-selection note (mechanical, pre-registered rule)",
        "",
        f"Variants: {len(rows)}; with result: "
        f"{sum(1 for r in rows if r.get('return_pct') is not None)}; "
        f"eligible: {len(eligible)}.",
        f"Control return: {fmt(control_return)}% (known anchor: -1.6779%).",
    ]
    if best_single:
        lines.append(
            f"Best single return: {best_single['variant']} "
            f"{fmt(best_single['return_pct'])}% "
            f"(family median {fmt(best_single['family_median_return_pct'])}%, "
            f"eligible={best_single['eligible']}).")
    if eligible:
        top = eligible[0]
        lines += ["",
                  f"SELECTED (robust): {top['variant']} family={top['family']} "
                  f"return={fmt(top['return_pct'])}% "
                  f"family_median={fmt(top['family_median_return_pct'])}% "
                  f"PF={fmt(top['profit_factor'])} positions={fmt(top['positions'])} "
                  f"maxDD%={fmt(top['max_dd_pct'])}.",
                  "Next: rerun selected variant twice for exact reproduction, "
                  "then package it as the community entry; do not extend the grid."]
    else:
        lines += ["",
                  "SELECTED: none. No variant cleared the pre-registered gate; "
                  "do not PR these numbers. Report the sweep honestly and "
                  "pivot (new family hypothesis or other track), do not "
                  "cherry-pick the best single row."]
    with open(args.note, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
