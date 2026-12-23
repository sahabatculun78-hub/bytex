#!/usr/bin/env python3
"""Generate the pre-registered Bytex strategy sweep variants.

Original tooling written for this sweep. Reads the base community package
(strategy.json + backtest.json), emits one directory per variant under the
output root, each with its own strategy.json/backtest.json, plus a
manifest.json describing every variant. Document parameters are varied
through backtest parameterOverrides; node-level settings (CMO threshold,
session window, cooldown, daily-loss, time stop, two-direction mirror)
are edited into the variant's strategy copy. No engine code is executed
here; validation/backtest happen in CI against the real engine.
"""
import argparse
import copy
import json
import os
import sys

# Pre-registered grid (see PREREGISTRATION.md). One factor at a time around
# the base point, plus four declared combinations and one two-direction
# experiment. Do not extend after seeing results; that would be overfitting.
# Each entry: (variant_id, family, overrides, node_edits)
#   overrides: document parameterOverrides for backtest.json
#   node_edits: {node_id: {param: value}} merged into strategy nodes
VARIANTS = [
    ("w00-anchor-stop3-tgt3", "control", {"stopAtr": "3", "targetR": "3"}, {}),
]
# Wide-stop family: full declared grid stop x target, CMO base 0
for _s in ("2.5", "3", "3.5", "4"):
    for _t in ("2.5", "3", "3.5"):
        if (_s, _t) == ("3", "3"):
            continue
        VARIANTS.append((f"w-stop{_s}-tgt{_t}", "wide_stop",
                         {"stopAtr": _s, "targetR": _t}, {}))
# Declared neighbours of the anchor (fixed before run)
VARIANTS += [
    ("w-stop3-tgt3-cmo-m20", "wide_stop", {"stopAtr": "3", "targetR": "3"}, {"cmoPos": {"value": "-20"}}),
    ("w-stop3-tgt25-cmo-m20", "wide_stop", {"stopAtr": "3", "targetR": "2.5"}, {"cmoPos": {"value": "-20"}}),
    ("w-stop3-tgt35-cmo-m20", "wide_stop", {"stopAtr": "3", "targetR": "3.5"}, {"cmoPos": {"value": "-20"}}),
    ("w-stop3-tgt3-us", "wide_stop", {"stopAtr": "3", "targetR": "3"}, {"session": {"from": "13:00", "to": "21:00"}}),
    ("w-stop3-tgt3-size10", "wide_stop", {"stopAtr": "3", "targetR": "3", "sizePct": "10"}, {}),
    ("w-stop35-tgt3-cmo-m20", "wide_stop", {"stopAtr": "3.5", "targetR": "3"}, {"cmoPos": {"value": "-20"}}),
]


def node_by_id(strategy, node_id):
    for node in strategy["nodes"]:
        if node["id"] == node_id:
            return node
    raise KeyError(f"node {node_id} not in base strategy")


def add_mirror(strategy):
    """Append a mirrored short branch reusing the shared risk gates."""
    s = copy.deepcopy(strategy)
    s["description"] = (s.get("description", "") +
                        " Two-direction mirror experiment: short branch mirrors the long rules.")
    new_nodes = [
        {"id": "stDown", "type": "cond.compare", "params": {"op": "lt", "value": "0"}},
        {"id": "psarDown", "type": "cond.compare", "params": {"op": "lt", "value": "0"}},
        {"id": "cmoNeg", "type": "cond.compare", "params": {"op": "lt", "value": "0"}},
        {"id": "entryCoreS", "type": "cond.all"},
        {"id": "entryGateS", "type": "cond.all"},
        {"id": "sell", "type": "act.order", "params": {
            "side": "sell", "orderType": "market",
            "sizing": {"mode": "percentOfBalance", "value": {"$param": "sizePct"}},
            "onlyWhenFlat": True, "tag": "psar-supertrend-cmo-session-short"}},
        {"id": "protectS", "type": "risk.exit", "params": copy.deepcopy(
            node_by_id(s, "protect")["params"])},
    ]
    s["nodes"].extend(new_nodes)
    s["edges"].extend([
        {"from": "supertrend:direction", "to": "stDown:a"},
        {"from": "psar:direction", "to": "psarDown:a"},
        {"from": "cmo:value", "to": "cmoNeg:a"},
        {"from": "stDown:out", "to": "entryCoreS:a"},
        {"from": "psarDown:out", "to": "entryCoreS:b"},
        {"from": "cmoNeg:out", "to": "entryCoreS:c"},
        {"from": "session:out", "to": "entryCoreS:d"},
        {"from": "entryCoreS:out", "to": "entryGateS:a"},
        {"from": "cooldown:ok", "to": "entryGateS:b"},
        {"from": "dailyLoss:ok", "to": "entryGateS:c"},
        {"from": "maxPos:ok", "to": "entryGateS:d"},
        {"from": "entryGateS:out", "to": "sell:trigger"},
        {"from": "atr:value", "to": "sell:atr"},
        {"from": "sell:position", "to": "protectS:position"},
        {"from": "atr:value", "to": "protectS:atr"},
    ])
    return s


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
    ap.add_argument("--base-dir", required=True,
                    help="dir containing base strategy.json and backtest.json")
    ap.add_argument("--out", required=True, help="output root for variants")
    ap.add_argument("--doc-prefix", default=None,
                    help="path prefix written into backtest documentPath "
                         "(default: <out> as given)")
    args = ap.parse_args()

    with open(os.path.join(args.base_dir, "strategy.json")) as f:
        base_strategy = json.load(f)
    with open(os.path.join(args.base_dir, "backtest.json")) as f:
        base_backtest = json.load(f)

    os.makedirs(args.out, exist_ok=True)
    manifest = []
    for variant_id, family, overrides, edits in VARIANTS:
        strategy = copy.deepcopy(base_strategy)
        mirror = edits.pop("__mirror__", False) if edits else False
        for node_id, params in edits.items():
            node_by_id(strategy, node_id).setdefault("params", {}).update(params)
        if mirror:
            strategy = add_mirror(strategy)
        strategy["id"] = f"{base_strategy['id']}-{variant_id}"
        strategy["name"] = f"{base_strategy['name']} [{variant_id}]"
        check_structure(strategy, variant_id)

        backtest = copy.deepcopy(base_backtest)
        backtest["engine"]["runId"] = f"sweep-{variant_id}"
        payload = backtest["strategies"][0]["payload"]
        prefix = args.doc_prefix or args.out
        payload["documentPath"] = f"./{prefix}/{variant_id}/strategy.json"
        payload["strategyId"] = f"Sweep-{variant_id}"
        payload["parameterOverrides"] = overrides
        backtest["outputDirectory"] = f"./reports/{variant_id}"

        vdir = os.path.join(args.out, variant_id)
        os.makedirs(vdir, exist_ok=True)
        with open(os.path.join(vdir, "strategy.json"), "w") as f:
            json.dump(strategy, f, indent=2)
            f.write("\n")
        with open(os.path.join(vdir, "backtest.json"), "w") as f:
            json.dump(backtest, f, indent=2)
            f.write("\n")
        manifest.append({
            "variant": variant_id,
            "family": family,
            "overrides": overrides,
            "node_edits": edits,
            "mirror": bool(mirror),
        })

    with open(os.path.join(args.out, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print(f"generated {len(manifest)} variants in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
