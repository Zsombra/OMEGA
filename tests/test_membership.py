"""Replay every derive_strategy_rule_view probe against the offline predictor."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from omega.contract import CONTRACT_DIR, DERIVED_DIR, load
from omega.membership import (
    analyse, check_allocations, modules_for, signals_for, suggest_columns_for,
)
from omega.types import Column, CustomSection, Report, Rule

# Metrics added to the platform after the August live sweeps. Their live behaviour has
# NOT been measured, so they are excluded from coverage assertions by name rather than
# silently assumed to behave like the rest. See data/derived/unmeasured_metrics.json.
UNMEASURED = set(json.loads(
    (Path(__file__).resolve().parents[1] / "data/derived/unmeasured_metrics.json")
    .read_text(encoding="utf-8"))["unmeasured"])

MAP = json.loads((DERIVED_DIR / "signal_module_map.json").read_text(encoding="utf-8"))
PROBES = [p for p in MAP["probes"] if "metrics" in p]
CONTRACT = load()
# Contract 110 (data/contract/metrics/_moves_110.json): the map is history - it may name a metric the platform has since
# retired (MACD, PPO, KC_MID), and the metrics added at 110 were never probed (no signal module exists since 108).
MOVES_110 = json.loads((CONTRACT_DIR / "metrics" / "_moves_110.json").read_text(encoding="utf-8"))
# 110.3-110.8 (data/contract/metrics/_moves_110_8.json) added six more, never probed for the same reason.
MOVES_110_8 = json.loads((CONTRACT_DIR / "metrics" / "_moves_110_8.json").read_text(encoding="utf-8"))
# 110.13-135.2 (data/contract/metrics/_moves_135.json) added 43, never probed for the same reason.
MOVES_144 = json.loads((CONTRACT_DIR / "metrics" / "_moves_144.json").read_text(encoding="utf-8"))
MOVES_135 = json.loads((CONTRACT_DIR / "metrics" / "_moves_135.json").read_text(encoding="utf-8"))
# 146.0.0 (data/contract/metrics/_moves_146.json) added 24, never probed: derive_strategy_rule_view left the surface.
MOVES_146 = json.loads((CONTRACT_DIR / "metrics" / "_moves_146.json").read_text(encoding="utf-8"))

# simplest legal transform per metric, so probe replay builds valid columns
SPECIAL = {"STRUCT_ZONES": "count"}



def _report(metrics) -> Report:
    cols = [Column(metric=m, transformId=SPECIAL.get(m, "value"),
                   timeframe={"rel": "anchor"},
                   **({"side": "support"} if m == "STRUCT_ZONES" else {}))
            for m in metrics]
    return Report(anchor="1h", sections=[
        CustomSection(title="P", benchmarkTicker=None, columns=cols)])


@pytest.mark.parametrize("probe", PROBES, ids=[p["id"] for p in PROBES])
def test_predicted_modules_match_connector(probe):
    predicted = modules_for(set(probe["metrics"]))
    expected = set(probe["modules"])
    assert predicted == expected, (
        f"\n  predicted: {sorted(predicted)}\n  connector: {sorted(expected)}")


@pytest.mark.parametrize("probe", PROBES, ids=[p["id"] for p in PROBES])
def test_predicted_signals_match_connector(probe):
    predicted = signals_for(set(probe["metrics"]))
    expected = {s for mod in probe["modules"] for s in MAP["moduleSignals"][mod]}
    assert predicted == expected


def test_map_is_internally_consistent():
    all_signals = {s for v in MAP["moduleSignals"].values() for s in v}
    assert len(all_signals) == 84, f"expected 84 distinct signals, got {len(all_signals)}"
    # every module in moduleSignals has a satisfiedBy entry
    assert set(MAP["moduleSignals"]) == set(MAP["moduleSatisfiedBy"])
    # no metric feeds two modules
    seen: dict[str, str] = {}
    for module, metrics in MAP["moduleSatisfiedBy"].items():
        for m in metrics:
            assert m not in seen, f"{m} maps to both {seen[m]} and {module}"
            seen[m] = module


def test_every_mapped_metric_exists_in_corpus():
    for module, metrics in MAP["moduleSatisfiedBy"].items():
        for m in metrics:
            assert m in CONTRACT.metrics or m in CONTRACT.retired_metrics, f"{module} references unknown metric {m}"


def test_mapped_plus_dead_covers_the_whole_corpus():
    """Membership is measured for every metric in the corpus again.

    It briefly was not: the 2026-09-09 refresh took the roster to 144 while the map had
    been probed against 86. The 58 added metrics were then probed individually with
    derive_strategy_rule_view - a control section carrying only CLOSE returns zero
    signals, so a non-empty result is attributable to the metric - and 31 feed a module
    while 27 feed none. That pass probed ONE transform per metric; the caveat it carried
    was then closed by probing every legal metric x transform cell - 663 cells, zero
    failures - which found membership is NOT transform-dependent and reproduced this map
    exactly. Spread cells are excluded from attribution because a spread column carries
    the base AND its operand, so it cannot isolate the base.
    """
    mapped = {m for v in MAP["moduleSatisfiedBy"].values() for m in v}
    dead = set(MAP["metricsSatisfyingNoModule"])
    assert not (mapped & dead), f"metric both mapped and dead: {mapped & dead}"
    # History since contract 108 (signals removed; derive_strategy_rule_view left discovery): the map covers the 156
    # metrics measured while membership existed. The 15 extracted in the re-extraction at 108.4.0, 2026-10-13 were never
    # probed and never can be - no signal module exists for them to feed.
    never_probed = set(json.loads((CONTRACT_DIR / "metrics" / "_unmeasured_108.json").read_text(
        encoding="utf-8"))["formerlyUnmeasured"])
    never_probed |= (set(MOVES_110["added"]) | set(MOVES_110_8["added"]) | set(MOVES_135["added"])
                     | set(MOVES_144["added"]) | set(MOVES_146["added"])
                     | set(json.loads((CONTRACT_DIR / "metrics" / "_moves_149.json").read_text(encoding="utf-8"))["added"])
                     # 161.0.0 (2026-11-09): VWMA20 and the two DONCHIAN_BROKEN_*_PRIOR joined after membership left discovery
                     | set(json.loads((CONTRACT_DIR / "metrics" / "_moves_161.json").read_text(encoding="utf-8"))["added"])
                     # 2026-11-11, contract 168.3.0 (extraction 20261111): the 47 metrics 157 - 168 added (_moves_168.json
                     # `added`: EMA55, EQH_LEVEL / EQL_LEVEL, the LIQUIDITY_POOL_*, the PRIOR_<session>_DEMAND_* /
                     # _SUPPLY_*, the *_PENDING_* and the ZONE_*) joined after membership left discovery too: no signal
                     # module exists for them to feed, so the map (84 mapped + 72 dead, the 156 probed) names none of them
                     | set(json.loads((CONTRACT_DIR / "metrics" / "_moves_168.json").read_text(encoding="utf-8"))["added"])
                     # 2026-11-19, contract 180.4.0: ATH and the four day / week levels (_moves_180_4.json)
                     | set(json.loads((CONTRACT_DIR / "metrics" / "_moves_180_4.json").read_text(encoding="utf-8"))["added"]) | set(json.loads((CONTRACT_DIR / "metrics" / "_moves_187_1.json").read_text(encoding="utf-8"))["added"]))   # 2026-11-30, 187.1.0: the two pool ages
    measured_then = (mapped | dead) - set(CONTRACT.retired_metrics)
    assert measured_then == set(CONTRACT.metrics) - never_probed, (
        f"unaccounted metrics: {sorted(set(CONTRACT.metrics) - never_probed - measured_then)}")


def test_coverage_counts_are_accurate():
    c = MAP["coverage"]
    mapped = {m for v in MAP["moduleSatisfiedBy"].values() for m in v}
    assert c["metricsMappedToAModule"] == len(mapped)
    assert c["metricsSatisfyingNothing"] == len(MAP["metricsSatisfyingNoModule"])
    unreachable = {s for k, u in MAP["unreachableModules"].items()
                   if not k.startswith("_") for s in u["signals"]}
    assert c["signalsUnreachable"] == len(unreachable) == 7
    assert c["signalsReachable"] == 84 - len(unreachable)


def test_dead_metrics_are_reported():
    # VWAP is the headline surprise: canonical MR reference, feeds nothing
    result = analyse(_report(["VWAP", "RSI14"]))
    assert "VWAP" in result.dead_metrics
    assert "RSI14" not in result.dead_metrics
    assert "RSI" in result.modules_in


def test_the_original_panel_reproduces_the_recorded_membership():
    """The 7-column MR Stretch Panel returned 15 signals from the connector."""
    recorded = json.loads(
        (DERIVED_DIR / "aggregate_oracle.json").read_text(encoding="utf-8"))["reportMembership"]
    panel = _report(["VWAP", "RSI14", "CLOSE", "FUNDING_RATE", "BUY_PRESSURE"])
    predicted = analyse(panel).signals_in
    assert predicted == set(recorded["inReport"])
    assert len(predicted) == recorded["inReportCount"] == 15


def test_wasted_allocation_is_flagged():
    panel = _report(["RSI14"])
    rules = [
        Rule(signalId="rsi_oversold", allocation=3, required=False),
        Rule(signalId="bollinger_lower_touch", allocation=2, required=False),
        Rule(signalId="mtf_aligned_bull", allocation=1, required=False),
    ]
    findings = check_allocations(panel, rules)
    errs = {f.signal_id for f in findings if f.severity == "error"}
    assert errs == {"bollinger_lower_touch", "mtf_aligned_bull"}
    boll = next(f for f in findings if f.signal_id == "bollinger_lower_touch")
    assert "BB_PCT_B" in boll.message
    mtf = next(f for f in findings if f.signal_id == "mtf_aligned_bull")
    assert "unreachable" in mtf.message


def test_zero_allocation_is_not_an_error():
    findings = check_allocations(
        _report(["RSI14"]),
        [Rule(signalId="bollinger_squeeze", allocation=0, required=False)])
    assert all(f.severity == "info" for f in findings)


def test_suggest_columns_round_trips():
    got = suggest_columns_for(["cvd_bullish", "mtf_aligned_bull"])
    assert "BUY_PRESSURE" in got["cvd_bullish"]
    assert got["mtf_aligned_bull"] == []
    # what it suggests must actually work
    assert "CVD" in modules_for({got["cvd_bullish"][0]})


def test_membership_is_union_not_intersection():
    a, b = signals_for({"RSI14"}), signals_for({"MACD"})
    assert signals_for({"RSI14", "MACD"}) == a | b


def test_transform_and_timeframe_do_not_affect_membership():
    r1 = Report(anchor="1h", sections=[CustomSection(
        title="a", benchmarkTicker=None,
        columns=[Column(metric="RSI14", transformId="value", timeframe={"rel": "anchor"})])])
    r2 = Report(anchor="4h", sections=[CustomSection(
        title="b", benchmarkTicker=None,
        columns=[Column(metric="RSI14", transformId="trajectory",
                        timeframe={"rel": "regime"}, window=8, bars="closed")])])
    assert analyse(r1).signals_in == analyse(r2).signals_in
