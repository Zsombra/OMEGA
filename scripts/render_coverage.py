"""How much of the shape space has actually been rendered against the live platform?

This exists because I answered the question twice with a one-liner and got it wrong both
times, in opposite directions:

  1. "300 of 488, 61% covered." Wrong: `outputs_for` on an unexpanded spread emits the
     placeholder header `ADX_?_spread`, which can never match a rendered header, so all
     175 spread structural shapes were counted uncovered BY CONSTRUCTION.
  2. "zero spread headers ever rendered." Wrong: I read only _sweep_seen.json. Six other
     caches hold renders; 27 spread headers live in them.

Both errors were edge cases in a throwaway script. So it is a real script now, with a
test, and it reports BOTH denominators because they answer different questions:

  structural      - is each (metric x transform) mechanism exercised at all?
  operand-expanded - is each concrete (metric x transform x operand) column proven?

The second is the risk-relevant one. A spread's legality depends on the OPERAND as well
as the base (both need a stored bar series), so an untested pair is an untested claim.

    python -m scripts.render_coverage
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from omega import contract as C, space
from omega.fanout import outputs_for

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/contract/columns"

# Caches recording what was actually RENDERED. *_plan.json files are intentions and are
# deliberately excluded - a plan is not a confirmation.
SEEN_FILES = [
    "_family_seen.json", "_sweep_seen.json", "_renders.json", "_renders_chains.json",
    "_renders_collision.json", "_renders_coverage.json", "_renders_infix.json",
    "_renders_tfvariants.json", "_contracts.json", "_coverage_sweep_2026-08-26.json", "_spread_sweep_2026-08-26.json",
    # 2026-09-09: the sweep that closed the gap the 144-metric corpus refresh opened.
    # 7,840 previously-unrendered shapes, 13,572 headers minted, zero refusals.
    "_coverage_sweep_2026-09-09.json",
    # 2026-09-20: the same again for the 156-metric refresh at contract 61.2.0. 1,266
    # previously-unrendered shapes, 1,266 headers minted, zero refusals, and zero headers
    # predicted by outputs_for that the platform did not mint - the authoring model matched
    # the new prior-session metrics exactly on the first pass.
    "_coverage_sweep_2026-09-20.json",
    # 2026-10-13: the 171-metric re-extraction at contract 108.4.0 - the 15 v100/v101.1 metrics and levelInteraction
    # on 43 levels. 1,394 previously-unrendered shapes, 2,672 headers minted, zero refusals, zero predicted-but-not-
    # rendered (data/audit/coverage_sweep_2026-10-13.json).
    "_coverage_sweep_2026-10-13.json",
    # 2026-10-14: the 177-metric re-extraction at contract 110.2.0 - the nine v110 metrics and ROC12's new code
    # (`ROC` -> `ROC12`, so every ROC12 shape was unrendered under its new header). 924 shapes, 1,804 headers minted,
    # zero refusals, zero predicted-but-not-rendered (data/audit/coverage_sweep_2026-10-14.json).
    "_coverage_sweep_2026-10-14.json",
    "_coverage_sweep_2026-10-15.json",   # the re-extraction at 110.8.0: 1,154 shapes, 1,738 headers, 0 refusals
    # 2026-10-26: the 226-metric re-extraction at contract 135.2.0 - the 43 added metrics, the six v135 statistics on
    # every series home and as chain outers, efficiency back over distance / spread. The first sweep after v123, so
    # its headers carry today's codes. 19,450 shapes, 20,697 headers, zero refusals, zero predicted-but-not-rendered
    # (data/audit/coverage_sweep_2026-10-26.json).
    "_coverage_sweep_2026-10-26.json",
    # 2026-10-30: the 302-metric re-extraction at contract 144.0.0 - the 78 added metrics, relativeTo (v142.3) on every
    # metric with a series home and as a chain inner, structural shapes only (SWEEP_SCOPE=structural: the operand
    # expansions of the 78 new metrics as spread operands are 80k+ re-mints of measured patterns, left unrendered).
    "_coverage_sweep_2026-10-30.json",
    # 2026-10-30, second pass (SWEEP_SCOPE=nonspread): the 35 uncovered expansions that were not spread pairs (rank
    # orderings and distance variants of the added metrics), 35 headers, zero refusals, zero mispredicted
    "_coverage_sweep_2026-10-30-expanded.json",
    # 2026-10-30: the targeted probes (relativeTo with an instrument, at each rung, as a chain inner; scoped ranks; the
    # v137 / v138 replacements) and the classifyZone vocabulary render
    "_probe_144_2026-10-30.json",
    # 2026-11-02: the re-extraction at contract 146.0.1 - the 24 metrics 146.0.0 added. Two sweeps, one per section
    # subject: the eleven coin-section metrics (CROWD_*_Z, PAR_DEV, REGIME_WARNING_*) on evaluated-coin sections as every
    # earlier sweep sent them, and the thirteen MKT_* on a MARKET section (marketScope crypto), the only subject that
    # reads them; plus the targeted subject / scope / applicability probe (data/audit/market_section_probe_146_2026-11-02.json).
    "_coverage_sweep_2026-11-02.json",
    "_coverage_sweep_2026-11-02-market.json",
    "_probe_146_2026-11-02.json",
    # 2026-11-07: the authoring probe at contract 149.1.0 (data/audit/authoring_probe_149_2026-11-07.json): the four
    # smoothers, the thirteen knobs, the 148.1.0 widening (swing pairs, structure, EQH / EQL, pivots, four subjects).
    "_probe_149_2026-11-07.json",
    # 2026-11-07: the coverage sweep at 149.1.0 over the 206 keys v146.5 / .8 / .10 / .11 added (pivots, structure,
    # swing, EQH / EQL) on evaluated-coin sections, structural scope: 557 shapes, 565 headers, zero refusals, zero
    # predicted-but-not-rendered (data/audit/coverage_sweep_2026-11-07-structural.json).
    "_coverage_sweep_2026-11-07-structural.json",
    # 2026-11-07, after the model step taught omega.fanout the smoother / knob / offset spellings: the shapes that then
    # read uncovered - the five smoothers as transform and as chain outer, distance after an offset rolling extreme -
    # on coin sections (2,074 shapes), on a market section (65, the MKT_* smoothers) and on a pair section bound to
    # USDT_USD (15, PAR_DEV relativeTo USDC_USDT: parDev_USDC_USDT_rel); 0 refusals, 0 predicted-but-not-rendered.
    "_coverage_sweep_2026-11-07-smoothers.json",
    "_coverage_sweep_2026-11-07-smoothers-market.json",
    "_coverage_sweep_2026-11-07-reference.json",
    # 2026-11-07: thirteen knob spellings the probe had not rendered (iStructLvl_s20_cf, stochRsiK_rsi14_p21s3d3, ...;
    # data/audit/knob_spelling_probe_149_2026-11-07.json), all as omega.fanout predicted.
    "_probe_149_knobs_2026-11-07.json",
    # 2026-11-08: the 27 (metric, knob) cells no render had shown off default (MACDsig_fast12slow26sig5, PPOhist_...;
    # data/audit/knob_spelling_probe_149_2026-11-08.json), all as predicted - 81 / 81 served cells now rendered.
    "_probe_149_knobs_2026-11-08.json",
    # 2026-11-09: the authoring probe at contract 161.0.0 (data/audit/authoring_probe_161_2026-11-09.json): 63 previews,
    # 37 rendered, 166 headers - the roc / chained-window / touchAtr / Ichimoku and period knob spellings.
    "_probe_161_2026-11-09.json",
    # 2026-11-09/10: the structural sweep at contract 161.0.0 (build ab5b6252) over the 15,876 shapes the 161 refresh
    # opened (roc, the chained-window outers, VWMA20, DONCHIAN_BROKEN_*_PRIOR, the new knob cells), coin sections:
    # 14,623 headers; every shape on a metric a coin section reads rendered as omega.fanout predicted. Its 1,289
    # refusals are the thirteen MKT_* and PAR_DEV sent on a coin section, which no coin section reads (the sweep had no
    # subject filter until that day; data/audit/coverage_sweep_2026-11-09.json). Those shapes are the market and
    # reference passes below.
    "_coverage_sweep_2026-11-09.json",
    # 2026-11-10, the subject filter in place: the 1,196 MKT_* shapes on a market section (marketScope crypto), the 93
    # PAR_DEV shapes on a pair section (benchmarkTicker USDT_USD), and the 9 non-spread coin expansions - every pass
    # 0 refusals, 0 predicted-but-not-rendered (data/audit/coverage_sweep_2026-11-10-{market,reference,nonspread}.json).
    "_coverage_sweep_2026-11-10-market.json",
    "_coverage_sweep_2026-11-10-reference.json",
    "_coverage_sweep_2026-11-10-nonspread.json",
    # 2026-11-11: the structural sweep at contract 168.3.0 (build af8b2c96) over the 557 shapes the 168 refresh opened -
    # the 47 added keys (EMA55, the EQH / EQL levels, the liquidity pools, the prior-session supply / demand zones,
    # the pending swings, ZONE_SUPPORT / ZONE_RESIST), coin sections, over one mcporter runtime: 673 headers, 0
    # refusals, 0 predicted-but-not-rendered (data/audit/coverage_sweep_2026-11-11.json). The chained `spread` 168 also
    # serves is not in the space (unmeasured: data/contract/metrics/_unmeasured_108.json).
    "_coverage_sweep_2026-11-11.json",
    # 2026-11-11, second pass (SWEEP_SCOPE=nonspread): the three uncovered expansions that were not spread pairs -
    # EMA55 x distance -> rank at lo / far / near (dist_EMA55_rank_lo, _far, _near; `hi` rendered in the structural
    # pass) - 0 refusals, 0 predicted-but-not-rendered (data/audit/coverage_sweep_2026-11-11-nonspread.json)
    "_coverage_sweep_2026-11-11-nonspread.json",
    # 2026-11-11: the knob-spelling probe at 168.3.0 (data/audit/knob_spelling_probe_168_2026-11-11-{a,b,c}.json): the
    # 85 served (metric, knob) cells contract 168 opened, each off its default (eqhLvl_e4, poolAbove_atr0.2,
    # iStructHi_s51_cf, pAsiaDemAvg_vt10.5res51, zoneResHi_close ...), 88 columns, all as omega.fanout now predicts
    "_probe_168_knobs_2026-11-11-a.json",
    "_probe_168_knobs_2026-11-11-b.json",
    "_probe_168_knobs_2026-11-11-c.json",
    # 2026-11-12: the authoring probe at contract 169.4.0 (data/audit/authoring_probe_169_2026-11-12.json, -c.json): what
    # v0.13.0 left unmeasured - `spread` as a chain outer after aggregate / ema / rma / wma (close_ema20_EMA50_spread,
    # RSI14_mean14_RSI7_spread, close_dev_ema20_EMA50_spread, ...) and a spread operand under an average
    # (close_close_ema20_spread, close_SMA50_rma14_spread, close_ema704_close_mean2436_spread, ...): 27 + 6 headers
    "_probe_169_2026-11-12.json",
    "_probe_169_2026-11-12-c.json",
    # 2026-11-12: the structural sweep at contract 169.4.0 (build c9703bf9) over the 660 chained-spread shapes v0.13.1
    # put in the space (aggregate / ema / rma / wma -> spread on 165 metrics, each against its first served operand):
    # 620 on coin sections and the 40 MKT_* ones on a market section (marketScope crypto), 660 headers, 0 refusals, 0
    # predicted-but-not-rendered (data/audit/coverage_sweep_2026-11-12.json, -market.json)
    "_coverage_sweep_2026-11-12.json",
    "_coverage_sweep_2026-11-12-market.json",
    # 2026-11-19, contract 180.4.0 (OMEGA v0.15.0): the 160 structural shapes the five added keys opened (ATH x every
    # transform and chain, the four day / week levels), 172 headers, 0 refusals, 0 predicted-but-not-rendered
    # (data/audit/coverage_sweep_2026-11-19.json)
    "_coverage_sweep_2026-11-19.json",
    # 2026-11-30, contract 187.1.0 (OMEGA v0.22.0): the 6 structural shapes the two LIQUIDITY_POOL_*_AGE opened (value,
    # trajectory, efficiency each), 14 headers, 0 refusals, 0 predicted-but-not-rendered
    # (data/audit/coverage_sweep_2026-11-30.json)
    "_coverage_sweep_2026-11-30.json",
    # 2026-11-20, contract 182.3.2 (OMEGA v0.16.0): the headers the re-extraction probes minted
    # (data/audit/reextraction_182_2026-11-20.json) - among them the four operand-expanded shapes v181's narrowed hints
    # opened, CLOSE x aggregate | ema | rma | wma -> spread(LAST) (close_mean24_last_spread, close_ema20_last_spread,
    # close_rma14_last_spread, close_wma20_last_spread; COV). No structural shape moved, so no sweep was owed.
    "_probe_182_2026-11-20.json",
]


def _walk(obj, out: set[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "header" and isinstance(v, str):
                out.add(v)
            else:
                _walk(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _walk(v, out)
    elif isinstance(obj, str):
        out.add(obj)


def rendered_headers() -> set[str]:
    """Every header the caches recorded, under today's codes. Each cache predates contract v123 (2026-10-20), which
    renamed eighteen codes and kept every affix (data/contract/metrics/_moves_123.json), so a recorded `CCI_now` is
    counted as the `CCI20_now` the same column renders now (omega.contract.header_since_123). That is the changelog's
    rule applied to old renders, not a new render: no post-v123 sweep has been run yet."""
    out: set[str] = set()
    for name in SEEN_FILES:
        _walk(json.loads((CACHE / name).read_text(encoding="utf-8")), out)
    return {C.header_since_123(h) for h in out}


# Declared legal by the contract, INTERNAL_ERROR on every render. They cannot be covered,
# so counting them as a coverage gap overstates the work remaining. See
# sweep_2026-08-24.json['columnSweep']['quarantined'].
QUARANTINED = {(m, "rank") for m in (
    "CROWD_ACC", "CROWD_ACC_LIVE", "CROWD_CAPT", "CROWD_CAPT_LIVE",
    "CROWD_PICK", "CROWD_PICK_LIVE", "CROWD_UPBIAS", "CROWD_UPBIAS_LIVE")}

# Transforms whose header cannot be formed until a parameter the shape does not carry is
# chosen. `spread` needs `operand`; the nearestZone family needs `side`. Both emit a
# placeholder header ("X_?_spread", "zones_None_type") that can never match a render, and
# omega's own validator refuses the column - SIDE_REQUIRED / OPERAND_REQUIRED. Scoring
# them counts a whole family uncovered by construction.
SIDE_REQUIRED = {"nearestZoneType", "nearestZoneRange", "nearestZoneDist",
                 "nearestZoneAge"}


def is_placeholder(shape) -> bool:
    """True when the shape cannot yet form a testable header."""
    if shape.transform == "spread" and shape.operand is None:
        return True
    return shape.transform in SIDE_REQUIRED and getattr(shape, "side", None) is None


def coverage(expand_operands: bool, contract=None):
    """(covered, uncovered_shapes, by_transform), over RENDERABLE, testable shapes."""
    c = contract or C.load()
    seen = rendered_headers()
    covered, uncovered, by_transform = 0, [], Counter()
    for s in space.enumerate_shapes(expand_operands=expand_operands, contract=c):
        if is_placeholder(s) or (s.metric, s.transform) in QUARANTINED:
            continue
        if c.metric(s.metric).subject is None:
            # Served by the enum, the vocabulary and a hint, read by NO section subject (PAR_DEV since 146: refused on
            # an evaluated-coin section and on a market section alike, data/contract/metrics/_subjects_146.json). Its
            # shapes cannot render on any section, so they are not a coverage gap - the same reasoning as QUARANTINED.
            continue
        headers = [o.header for o in outputs_for(s.to_column(), c)]
        if headers and all(h in seen for h in headers):
            covered += 1
        else:
            uncovered.append(s)
            by_transform[s.transform] += 1
    return covered, uncovered, by_transform


def main() -> int:
    c = C.load()
    seen = rendered_headers()
    print(f"headers rendered live across {len(SEEN_FILES)} caches: {len(seen)}")
    print(f"  of which spread: {sum(1 for h in seen if h.endswith('_spread'))}\n")
    for expand, label in ((False, "structural   "), (True, "operand-expanded")):
        cov, unc, byt = coverage(expand, c)
        total = cov + len(unc)
        print(f"{label}: {cov}/{total} rendered ({cov/total:.0%}), {len(unc)} never")
        for t, n in byt.most_common():
            print(f"      {t:18s} {n}")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
