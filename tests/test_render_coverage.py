"""Guards the two bugs that made me report live-render coverage wrong twice.

Both were edge cases in a throwaway measurement, and both produced a confident number:

  1. Unexpanded `spread` shapes have no operand, so outputs_for emits the placeholder
     header "ADX_?_spread". Scoring those against real rendered headers counts every
     spread uncovered no matter what was rendered -> "61% covered, 188 untested".
  2. Reading only _sweep_seen.json and concluding no spread had ever been rendered.
     Six other caches hold renders and 27 spread headers sit in them.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from omega import contract as C
from omega.fanout import outputs_for
from omega.space import ColumnShape, enumerate_shapes
from scripts.render_coverage import (
    QUARANTINED, SEEN_FILES, coverage, is_placeholder, rendered_headers,
)

# Operand-expanded spread shapes: 1807, then 1743 after rankableSpreadOperands, then
# 1386 after the series-chain operand rule, then 8190 when the corpus was refreshed to
# the 144-metric roster on 2026-09-09 - spread expands over its operand pool, and the
# price-unit pool alone widened from 17 to 43 members. Now 7640 at contract 61.2.0
# (156 metrics): unchained spread shapes actually GREW (3146 -> 4378) because every
# metric's spreadOperands pool widened to include the twelve metrics added at 61.2.0,
# and eleven of those twelve offer their own unchained spread atom (61 operands each).
# Chained spread shapes fell far more (5044 -> 3262): PDH, PDL and the seven pivots lost
# the chainSuccessors on their own distance/spread atoms when they went candle ->
# timeless, AND those nine plus the twelve new metrics are all timeless, so any OTHER
# metric's spread chained into a series (aggregate/trajectory/efficiency) now refuses
# whenever one of those 21 names is the operand (tests/test_spread_chain_operand.py) -
# shapes blocked by a timeless operand rose from 1782 to 3171. Net: 8190 - 550 = 7640.
# 7810 since the re-extraction at 108.4.0, 2026-10-13: 5014 unchained (every pool gained the new price metrics - CLOSE's
# 61 operands became 66) and 2796 chained (efficiency left every spread chain, so each operand pairs with two series
# successors, not three).
# 8302 since the re-extraction at 110.2.0, 2026-10-14: 5262 unchained and 3040 chained - pools lost MACD, PPO and
# KC_MID and gained the seven v110 oscillator metrics and the two Donchian break levels (CLOSE's 66 operands became 67),
# and the nine new metrics offer their own spread atoms (data/contract/metrics/_moves_110.json).
# 8302 at 110.2.0; 9432 at 110.8.0, 2026-10-15 (data/contract/metrics/_moves_110_8.json); 28958 at 135.2.0, 2026-10-26: each
# spread chains into nine series outers over its served operands (data/contract/metrics/_moves_135.json)
# 110392 at 146.0.1 (109492 at 144.0.0; + 900 at 146.0.1, 2026-11-02: the ten MKT_* spread atoms x 10 (plain + nine
# chains) x 9 MKT_* operands); 263502 at 149.1.0 (2026-11-07): the 206 added keys' spread atoms and operands, and every
# spread's five smoother outers (ema / rma / wma / rsi / cci) over its served operands
# 283118 at 161.0.0 (2026-11-09): the thirteen chain outers each rolling transform gained (with chainedWindow) widen every
# spread's chains over its served operands, `roc` joins the smoothers' outer set, and VWMA20 / the two
# DONCHIAN_BROKEN_*_PRIOR add spread atoms and operands (BB_TOUCH's left).
# 322892 at 168.3.0 (2026-11-11, extraction 20261111; _moves_168.json), recounted from the corpus: 171232 unchained (139046 at
# 161.0.0: 372 existing pools gained 41 operands and 10 gained 2 = 15272, and the 43 spread atoms of the 47 added metrics
# bring their own pools, 41 x 412 + 2 x 11 = 16914) and 151660 chained (144072: + 3621 on the added metrics, + 300 on
# HIGH_DEV / LOW_DEV, whose spread gained the fifteen outers when they went timeless -> candle, + 3397 where an added
# metric is the operand of an existing chain, + 270 where HIGH_DEV / LOW_DEV is - a per-bar operand now, so a series chain
# takes it). The chained `spread` 168 serves after an average (spread as the OUTER) is unmeasured and not among them.
# 2026-11-19, contract 180.4.0 (OMEGA v0.15.0, _moves_180_4.json): five keys in (ATH in every price operand list, the four day / week levels as anchor-rung operands), and the announced v181 rule leaves out every reference price (CLOSE, LAST) as the plain operand of a spread whose base is not one: 327674.
EXPANDED_SPREAD_SHAPES = 327800   # 327674 at 180.4.0 - 187.0.0 (2026-11-30, 187.1.0: the two pool ages as operands of twelve count-unit records); 322892 at 169.4.0 - 171.0.0


@pytest.fixture(scope="module")
def contract():
    return C.load()


def test_unexpanded_spread_header_is_a_placeholder(contract):
    """Bug 1's root cause, stated as a fact so the skip in coverage() stays justified."""
    shape = ColumnShape("ADX", "spread")
    assert shape.operand is None
    headers = [o.header for o in outputs_for(shape.to_column(), contract)]
    assert headers == ["ADX14_?_spread"]          # the code is ADX14 since v123
    assert "?" in headers[0], (
        "an unexpanded spread no longer emits a placeholder; the skip in "
        "scripts.render_coverage.coverage() may now be hiding real shapes")


def test_expanded_spread_header_names_both_sides(contract):
    expanded = [s for s in enumerate_shapes(expand_operands=True, contract=contract)
                if s.transform == "spread"]
    assert len(expanded) == EXPANDED_SPREAD_SHAPES
    shape = next(s for s in expanded if s.metric == "ADX" and s.operand == "RSI14")
    assert [o.header for o in outputs_for(shape.to_column(), contract)] == ["ADX14_RSI14_spread"]


def test_rendered_headers_spans_every_cache():
    """Bug 2: a single cache is not the record of what was rendered."""
    # 11 until the 09-09 sweep, 13 since the 09-20 one, 14 since 10-13, 15 since 10-14, 16 since 10-15, 17 since 10-26
    # 23 since 2026-11-02: + the two 146.0.1 sweeps (one per section subject) and the 146 probe headers
    # 25 since 2026-11-07: + the 149.1.0 authoring probe headers and the 149.1.0 structural sweep over the 206 keys
    # 29 since the model step of 2026-11-07: + the three sweeps over the smoother / distance-chain / pair-relative shapes
    # (coin, market, reference sections) and the knob-spelling probe headers
    # 35 since 2026-11-10: + the 161.0.0 probe headers, the 161.0.0 structural sweep and its market / reference /
    # non-spread passes
    # 40 since 2026-11-11: + the 168.3.0 structural sweep over the 47 added keys (_coverage_sweep_2026-11-11.json), its
    # non-spread pass (-nonspread) and the three knob-spelling probe caches (_probe_168_knobs_2026-11-11-{a,b,c}.json)
    # 44 since 2026-11-12: + the 169.4.0 authoring probe headers (_probe_169_2026-11-12.json, -c.json) and the chained
    # spread's structural sweep, coin and market (_coverage_sweep_2026-11-12.json, -market.json)
    assert len(SEEN_FILES) == 47   # 47 since 2026-11-30 (the 187.1.0 structural sweep); 46 since 2026-11-20 (the 182.3.2 probes); 45 since 2026-11-19 (the 180.4.0 structural sweep); 44 since 2026-11-12; 40 since 2026-11-11; 36 with the structural sweep alone; 35 since 2026-11-10; 30 from the second knob probe of 2026-11-08; 29 until the second knob probe of 2026-11-08; 20 at 144.0.0: 17 at 135.2.0 + the two 2026-10-30 sweeps and the 144 probe headers
    seen = rendered_headers()
    assert len(seen) > 900
    # The point of this test is bug 2 itself: NO single cache is the record. Assert that
    # directly rather than pinning a count, which the ongoing spread sweep keeps moving.
    import json
    from scripts.render_coverage import CACHE, _walk
    per_file = {}
    for name in SEEN_FILES:
        one = set()
        _walk(json.loads((CACHE / name).read_text(encoding="utf-8")), one)
        per_file[name] = {h for h in one if h.endswith("_spread")}
    spreads = {h for h in seen if h.endswith("_spread")}
    assert len(spreads) > max(len(v) for v in per_file.values()), (
        "the union of spread headers must exceed every individual cache - reading one "
        "cache understates coverage, which is how this was got wrong the first time")
    assert sum(1 for v in per_file.values() if v) >= 3, (
        "spread renders live in several caches: _family_seen, _renders_tfvariants and "
        "the sweep file")


def test_no_plan_file_is_counted_as_a_render():
    """A plan is an intention. Counting one would inflate coverage silently."""
    assert not [f for f in SEEN_FILES if "_plan" in f]



# --- scoping the coverage claim to what was actually rendered -------------------------
# The live sweep ran against the 86-metric roster of 2026-08-24. The corpus is now 144
# (contract 54.1.0). Shapes touching a metric added since have never been rendered, so
# they are counted separately instead of being dropped from the denominator - a shape
# that has not been rendered is not covered by declaring it out of scope.
_REC = json.loads((Path(__file__).resolve().parents[1]
                   / "data/derived/unmeasured_metrics.json").read_text(encoding="utf-8"))
UNMEASURED = set(_REC["unmeasured"])
RENDERED_ROSTER = set(_REC["renderedMechanisms"]["roster"])
RENDERED_MECHANISMS = _REC["renderedMechanisms"]["mechanisms"]


def _is_measured(shape) -> bool:
    """True when the sweep could actually have rendered this shape.

    Metric alone is not enough: `aggregate` became a top-level transform on 40 metrics
    that WERE in the rendered roster, so ADX x aggregate is a mechanism the sweep never
    saw even though ADX was swept. The chained successor and the spread operand have to
    have existed then too.
    """
    key = f"{shape.metric}|{shape.transform}"
    if key not in RENDERED_MECHANISMS:
        return False
    if shape.chained and shape.chained not in RENDERED_MECHANISMS[key]:
        return False
    return not (shape.operand and shape.operand not in RENDERED_ROSTER)


def _split(expand, contract):
    """(covered, uncovered_measured, uncovered_unmeasured) over renderable shapes."""
    cov, unc, _ = coverage(expand, contract)
    measured = [s for s in unc if _is_measured(s)]
    unmeasured = [s for s in unc if not _is_measured(s)]
    return cov, measured, unmeasured

def test_coverage_partitions_the_space(contract):
    """The partition itself must hold at any roster size: covered + uncovered is the whole
    renderable space, and the by-transform tally accounts for every uncovered shape."""
    for expand in (False, True):
        cov, unc, byt = coverage(expand, contract)
        # ... less the shapes of a metric no section subject reads (PAR_DEV since 146.0.1, 2026-11-02: refused on an
        # evaluated-coin section and on a market section alike, data/contract/metrics/_subjects_146.json)
        assert cov + len(unc) == len(
            [s for s in enumerate_shapes(expand_operands=expand, contract=contract)
             if not is_placeholder(s) and (s.metric, s.transform) not in QUARANTINED
             and contract.metric(s.metric).subject is not None])
        assert sum(byt.values()) == len(unc)


def test_structural_coverage_is_complete(contract):
    """Every metric x transform mechanism has been rendered live at least once.

    True on the 86-metric roster (301 shapes), briefly false when the 2026-09-09 refresh
    took the corpus to 144, true again after that date's sweep rendered the 7,840 shapes the
    older caches had never seen (675), briefly false again when the 2026-09-20 refresh took it
    to 156 at contract 61.2.0, and true again after that date's sweep. 655 now, BELOW the 675
    it was: twelve metrics arrived carrying 45 mechanisms between them, while PDH, PDL and the
    seven pivots each lost three (trajectory, aggregate, efficiency) when they went timeless.
    The denominator shrank faster than it grew; what matters is that the uncovered set is empty.
    593 since 2026-10-12: the 62 bandTouch mechanisms - each rendered live before v100 retired it - left the space
    with the transform, so nothing was uncovered by the move.
    """
    cov, unc, _ = coverage(False, contract)
    # 623 since the re-extraction at 108.4.0, 2026-10-13 (docs/plans/2026-10-13-omega-reextraction-108-4.md): the new metrics and levelInteraction on 43 levels, all rendered by that day's
    # sweep; bandTouch's 62 had already left, and the efficiency cells 108.4 removed left with the corpus.
    # 623 at 108.4.0; 653 at 110.2.0 (2026-10-14); 677 at 110.8.0 (2026-10-15); 1647 at 135.2.0 (2026-10-26)
    # 4252 at 144.0.0 (2026-10-30: 2,631 structural shapes rendered by the structural sweep, 0 refusals, 0 mispredicted)
    # 4408 at 146.0.1 (2026-11-02: the 24 added metrics' mechanisms rendered by the two sweeps of that day, one per section
    # subject - 200 shapes on an evaluated-coin section, 1,015 on a market section - 0 refusals, 0 mispredicted; PAR_DEV's
    # 12 mechanisms are outside the space: no subject reads it, see coverage())
    # 7197 at 149.1.0 (2026-11-07): the 206 added keys (557 shapes, the structural sweep), then - once omega.fanout spelled
    # them - the five smoothers as transform and as chain outer and distance after an offset rolling extreme (2,074 on a
    # coin section, 65 on a market section) and PAR_DEV's mechanisms on a pair section (15, relativeTo USDC_USDT): every
    # sweep 0 refusals, 0 mispredicted. PAR_DEV is inside the space since 149 (subject `reference`).
    # 161.0.0 (2026-11-09): the contract refresh at 161.0.0 enlarged the structural space to 23,022 shapes (roc as a
    # transform and chain outer, the 13 chained-window outers per rolling transform, VWMA20, the two DONCHIAN_BROKEN_*_PRIOR,
    # the Ichimoku/ADX/ATR/DI/VWMA20 knob cells; BB_TOUCH's 51 left the space). 7,146 are rendered by the stored sweeps;
    # the 15,876 uncovered are the shapes the 161.0.0 coverage sweep has still to render - pinned as MEASURED, as the
    # 144.0.0 live pin below was, so the number moves only when a sweep file is added to scripts.render_coverage.SEEN_FILES
    # (then this becomes (23022, 0) again).
    # 23022 at 161.0.0 (2026-11-10): the 161.0.0 structural sweep (14,623 headers on coin sections; its 1,289 refusals
    # are the MKT_* and PAR_DEV it sent on a coin section before the sweep filtered by subject) and the market (1,196),
    # reference (93) and coin non-spread (9) passes after it - 0 refusals, 0 mispredicted on every shape a section reads.
    # 23579 at 168.3.0 (2026-11-11, extraction 20261111): the 26,584 structural shapes less the 2,993 unexpanded spread
    # placeholders, the 4 nearestZone side placeholders and the 8 quarantined CROWD ranks (23022 = 25915 - 2881 - 4 - 8 at
    # 161.0.0). The 557 more are exactly the shapes of the 168.3.0 structural sweep (data/audit/coverage_sweep_2026-11-11.json:
    # 557 shapes, 673 headers, 0 refusals, 0 predicted-but-not-rendered) - without its cache the stored renders cover
    # 23022 of them. The chained `spread` 168 serves is unmeasured, in no shape, and so on neither side of this pin.
    # 24239 at 169.4.0 (2026-11-12, OMEGA v0.13.1): the chained `spread` is modelled and its 660 structural shapes are in
    # the space; the sweep of that day rendered every one (620 on coin sections, 40 MKT_* on a market section, 0 refusals,
    # 0 mispredicted: data/audit/coverage_sweep_2026-11-12.json, -market.json).
    # 24399 at 180.4.0 (2026-11-19): the 160 structural shapes the five added keys opened, every one rendered by that
    # day's sweep (data/audit/coverage_sweep_2026-11-19.json: 172 headers, 0 refusals, 0 mispredicted)
    # 24405 at 187.1.0 (2026-11-30): the 6 structural shapes the two LIQUIDITY_POOL_*_AGE opened (value, trajectory,
    # efficiency each; their spread is an unexpanded placeholder), every one rendered by that day's sweep
    # (data/audit/coverage_sweep_2026-11-30.json: 14 headers, 0 refusals, 0 mispredicted)
    assert (cov, len(unc)) == (24405, 0), (
        "a structural shape is enumerated that has never been rendered")


def test_live_coverage_is_complete(contract):
    """COMPLETED 2026-08-26 on the 86-metric roster, RE-COMPLETED 2026-09-09 on 144.

    Every operand-expanded shape omega can emit has been rendered against the live
    platform at least once, and every header matched omega.fanout.outputs_for exactly.
    The 2026-09-09 sweep rendered the 7,840 shapes the corpus refresh had put out of
    reach: 13,572 headers minted, ZERO refusals and ZERO predicted-but-not-rendered,
    which is the strongest agreement between omega and the platform measured so far.
    Run record: data/audit/coverage_sweep_2026-09-09.json.

    RE-COMPLETED 2026-09-20 on the 156-metric roster at contract 61.2.0. That refresh put
    1,266 operand-expanded shapes out of reach - the twelve new prior-session metrics had
    never been rendered - and the sweep of that date closed them: 1,266 headers minted, ZERO
    refusals, and ZERO predicted-but-not-rendered, so omega.fanout.outputs_for described the
    new metrics correctly on the first pass without a single correction.
    Run record: data/audit/coverage_sweep_2026-09-20.json.

    This is the strongest form of the claim the sweep set out to make, and it is only
    meaningful because the denominator is honest: the 357 shapes the platform refuses
    were REMOVED from the space rather than excused from the count. A shape that cannot
    render is not covered by declaring it out of scope.
    """
    cov, unc, byt = coverage(True, contract)
    # 8,347 since 2026-10-12: the 62 bandTouch shapes left with the transform at v100 (all had rendered live)
    # 8,555 since the re-extraction at 108.4.0, 2026-10-13 (docs/plans/2026-10-13-omega-reextraction-108-4.md) (1,394 shapes rendered that day, 0 refusals, 0 mispredicted)
    # 8555 at 108.4.0; 9083 at 110.2.0 (2026-10-14); 10237 at 110.8.0 (2026-10-15, 1,154 shapes rendered, 0 refusals,
    # 0 mispredicted); 30741 at 135.2.0 (2026-10-26, 19,450 shapes rendered, 0 refusals, 0 mispredicted)
    # 144.0.0 (2026-10-30): 113,914 expanded shapes. Every structural mechanism and every non-spread expansion is rendered
    # (33,108); the 80,806 spread operand pairs that the 78 added metrics opened are NOT - a deliberate stop, recorded in
    # docs/plans/2026-10-30-omega-reextraction-144.md (they re-mint `<code>_<operandCode>_spread[_<outer>]`, a pattern
    # rendered thousands of times; at ~4 shapes/s they are five hours of read-only renders). The pin below is the
    # measured state, so a regression on the rendered side still fails here.
    # 146.0.1 (2026-11-02): 114,994 expanded shapes in the space (115,035 less PAR_DEV's 21 and 20 placeholders). The 900
    # MKT_* spread pairs rendered on a market section (the only subject that reads them) and the coin sweep also rendered
    # the CVD / CUM_VOLUME_DELTA / SPOT_CVD pairs (167 of the 80,806), so the deliberate stop is 80,639 spread pairs now.
    # 149.1.0 (2026-11-07): 270,893 expanded shapes. Every structural mechanism and every non-spread expansion is
    # rendered (37,153); the spread operand pairs stay unrendered by the same deliberate stop, now 233,740 of them: the
    # 206 added keys as spread atoms and operands, and each spread's five smoother outers over its served operands.
    # 161.0.0 (2026-11-09): 306,337 expanded shapes; 37,096 rendered by the stored sweeps (BB_TOUCH's 57 left the rendered
    # side with the metric) and 269,241 unrendered: 253,356 spread operand pairs (the deliberate stop) and 15,885 shapes of
    # other transforms (the structural ones above, not yet swept at 161.0.0, plus the non-spread expansions of them).
    # 161.0.0 swept (2026-11-10): 52,985 rendered (4 spread pairs by the 161 probe); the 253,352 unrendered are the
    # spread operand pairs only (the deliberate stop) - every structural mechanism and every non-spread expansion is rendered.
    # 168.3.0 (2026-11-11): 346,671 expanded shapes (346,691 enumerated less the 20 placeholders). 53,545 rendered:
    # the 52,985 of 161, the 557 structural shapes the 168 refresh opened (_coverage_sweep_2026-11-11.json) and the three
    # non-spread expansions of EMA55 x distance -> rank (lo / far / near, _coverage_sweep_2026-11-11-nonspread.json).
    # The 293,126 unrendered are spread operand pairs only (the deliberate stop): 253,352 + 32,186 unchained pairs
    # (the 47 added keys as atoms and operands) + 7,588 chained ones. The chained `spread` outer 168 serves is in no shape.
    # 169.4.0 (2026-11-12, OMEGA v0.13.1): the chained `spread` is in the space - 161,516 operand-expanded shapes
    # (aggregate / ema / rma / wma -> spread over every served operand). 54,208 rendered: the 53,545 above, the 660
    # structural ones of that day's sweep and 3 more operand pairs the 169 authoring probe rendered. The deliberate stop
    # extends to the chained spread's other operands, 160,853 pairs that re-mint `<inner>_<operandCode>_spread` with
    # another operand code; they count under their inner transform (aggregate / ema / rma / wma) here.
    # 180.4.0 (2026-11-19, OMEGA v0.15.0): 515,941 expanded shapes less placeholders. 53,806 rendered: the 54,208 above
    # less 562 rendered shapes the v181 rule took out of the space (X x spread(CLOSE | LAST) pairs the earlier sweeps
    # rendered; omega refuses the form now), plus the 160 structural shapes of that day's sweep. The deliberate stop is
    # 298,470 unchained spread pairs and 163,665 chained-spread ones (ATH and the four day / week levels as operands).
    # 182.3.2 (2026-11-20, OMEGA v0.16.0): 515,945 expanded shapes less placeholders - four more than at 180.4.0, CLOSE's
    # own averages spread against LAST (v181, served: the base decides), each rendered that day (COV): 53,810 rendered.
    # The unrendered are the same spread operand pairs as at 180.4.0.
    # 187.1.0 (2026-11-30, OMEGA v0.22.0): 516,133 expanded shapes less placeholders. 53,816 rendered: the 53,810
    # above and the 6 structural shapes of that day's sweep. The deliberate stop grew by the pairs the two pool ages
    # opened as spread operands and as spread bases: 298,596 unchained pairs and 163,721 chained ones.
    assert (cov, len(unc)) == (53816, 298596 + 163721), (
        "live coverage regressed - a shape is enumerated that has never been rendered")
    assert byt["spread"] == 298596 and sum(byt.values()) == 298596 + 163721
    assert all(s.transform == "spread" or s.chained == "spread" for s in unc)
