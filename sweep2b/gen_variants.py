#!/usr/bin/env python3
"""Generate pre-registered Bytex sweep2b variants (wide-exit hypothesis).

Original tooling. 20 configurations (see PREREGISTRATION2B.md) crossed
with 3 nested sample catalogs (10000/20000/40000 bars) = 60 variant
dirs, each with strategy.json + backtest.json pointing at its catalog.
No engine code runs here; validate/backtest happen in CI.
"""
import argparse
import copy
import json
import os
import sys

CATALOGS = [10000, 20000, 40000]

# (config_id, family, parameterOverrides, node_edits)
# node_edits values replace whole params keys (protect trail/timeStop).
CONFIGS = []
for _s in ("2.5", "3", "3.5", "4"):
    for _t in ("2.5", "3", "4"):
        CONFIGS.append((f"g-stop{_s}-tgt{_t}", "wide_grid",
                        {"stopAtr": _s, "targetR": _t}, {}))
CONFIGS += [
    ("c-stop3-tgt3-cmo-m20", "cmo_loose", {"stopAtr": "3", "targetR": "3"},
     {"cmoPos": {"value": "-20"}}),
    ("c-stop35-tgt3-cmo-m20", "cmo_loose", {"stopAtr": "3.5", "targetR": "3"},
     {"cmoPos": {"value": "-20"}}),
    ("c-stop3-tgt4-cmo-m20", "cmo_loose", {"stopAtr": "3", "targetR": "4"},
     {"cmoPos": {"value": "-20"}}),
    ("t-stop3-tgt3-trail-off", "trail_time", {"stopAtr": "3", "targetR": "3"},
     {"protect": {"trail": {"enabled": False, "afterR": "1",
                            "to": "breakeven", "value": "0"}}}),
    ("t-stop3-tgt3-trail-atr2", "trail_time", {"stopAtr": "3", "targetR": "3"},
     {"protect": {"trail": {"enabled": True, "afterR": "1",
                            "to": "atr", "value": "2"}}}),
    ("t-stop3-tgt3-trail-be2", "trail_time", {"stopAtr": "3", "targetR": "3"},
     {"protect": {"trail": {"enabled": True, "afterR": "2",
                            "to": "breakeven", "value": "0"}}}),
    ("t-stop3-tgt3-timestop240", "trail_time", {"stopAtr": "3", "targetR": "3"},
     {"protect": {"timeStopBars": 240}}),
    ("t-stop3-tgt3-timestop1440", "trail_time", {"stopAtr": "3", "targetR": "3"},
     {"protect": {"timeStopBars": 1440}}),
]
assert len(CONFIGS) == 20, len(CONFIGS)


def node_by_id(strategy, node_id):
    for node in strategy["nodes"]:
        if node["id"] == node_id:
            return node
    raise KeyError(f"node {node_id} not in base strategy")


def check_structure(strategy, variant_id):
    ids = [n["id"] for n in strategy["nodes"]]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{variant_id}: duplicate node ids")
    idset = set(ids)
    for edge in strategy["edges"]:
        for end in (edge["from"], edge["to"]):
            if end.split(":")[0] not in idset:
                raise ValueError(f"{variant_id}: edge to unknown node {end}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-dir", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    with open(os.path.join(args.base_dir, "strategy.json")) as f:
        base_strategy = json.load(f)
    with open(os.path.join(args.base_dir, "backtest.json")) as f:
        base_backtest = json.load(f)
    os.makedirs(args.out, exist_ok=True)
    manifest = []
    for config_id, family, overrides, edits in CONFIGS:
        for bars in CATALOGS:
            variant_id = f"{config_id}__{bars}"
            strategy = copy.deepcopy(base_strategy)
            for node_id, params in edits.items():
                node_by_id(strategy, node_id).setdefault("params", {}).update(params)
            strategy["id"] = f"{base_strategy['id']}-{variant_id}"
            strategy["name"] = f"{base_strategy['name']} [{variant_id}]"
            check_structure(strategy, variant_id)
            backtest = copy.deepcopy(base_backtest)
            backtest["engine"]["runId"] = f"sweep2b-{variant_id}"
            backtest["data"][0]["catalogPath"] = f"./catalog-{bars}"
            payload = backtest["strategies"][0]["payload"]
            payload["documentPath"] = f"./{args.out}/{variant_id}/strategy.json"
            payload["strategyId"] = f"Sweep2b-{variant_id}"
            payload["parameterOverrides"] = overrides
            backtest["outputDirectory"] = f"./reports/{variant_id}"
            vdir = os.path.join(args.out, variant_id)
            os.makedirs(vdir, exist_ok=True)
            with open(os.path.join(vdir, "strategy.json"), "w") as f:
                json.dump(strategy, f, indent=2); f.write("\n")
            with open(os.path.join(vdir, "backtest.json"), "w") as f:
                json.dump(backtest, f, indent=2); f.write("\n")
            manifest.append({"variant": variant_id, "config": config_id,
                             "family": family, "catalog_bars": bars,
                             "overrides": overrides, "node_edits": edits})
    with open(os.path.join(args.out, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2); f.write("\n")
    print(f"generated {len(manifest)} variants "
          f"({len(CONFIGS)} configs x {len(CATALOGS)} catalogs) in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
