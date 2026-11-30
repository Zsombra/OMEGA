"""The custom-column design space, enumerated from the extracted corpus.

The counts pinned here are the whole point: chaining is capped at two stages
(composition_rules.chaining.stages), which is what makes the space finite and
countable rather than open-ended.
"""
from __future__ import annotations

import csv
from pathlib import Path

from omega.contract import DERIVED_DIR, load
from omega.space import (
    ColumnShape, enumerate_shapes, header_cost, platform_used, query,
)

ROOT = Path(__file__).resolve().parents[1]


def _matrix_rows():
    with (DERIVED_DIR / "composability_matrix.csv").open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_matrix_is_the_full_metric_by_transform_grid():
    """156 x 16 as of 2026-09-21 (contract 61.2.0). Was 144 x 16 = 2304 on 2026-09-09,
    86 x 16 = 1376 on 2026-08-24 and 135 metrics on 2026-09-05; the roster is the
    platform's to grow, so these track it."""
    rows = _matrix_rows()
    # 171 x 16 since the re-extraction at 108.4.0, 2026-10-13 - still 16 transforms: the served list swapped bandTouch for
    # levelInteraction (data/contract/vocabulary/_shared.json, list_strategy_vocabulary)
    # 177 x 16 since the re-extraction at 110.2.0, 2026-10-14 (data/contract/metrics/_moves_110.json): MACD, PPO, KC_MID out, nine in.
    # 183 x 16 since the re-extraction at 110.8.0, 2026-10-15 (data/contract/metrics/_moves_110_8.json): six in, none out.
    # 6946 = 302 x 23 since the re-extraction at 144.0.0, 2026-10-30 (4972 = 226 x 22 at 135.2.0; 2928 = 183 x 16 before)
    # 7498 = 326 x 23 since the re-extraction at 146.0.1, 2026-11-02 (_moves_146.json: 24 added)
    # 14896 = 532 x 28 since the refresh at 149.1.0, 2026-11-07 (_moves_149.json: 206 added, 5 smoothers)
    # 161.0.0 (2026-11-09): 15486 = 534 x 29 (_moves_161.json: BB_TOUCH retired, three added, `roc` joins the transforms)
    # 2026-11-11, contract 168.3.0 (extraction 20261111): 16849 = 581 x 29 (_moves_168.json: 47 added, none retired; the
    # transform roster did not move, so the grid grew by 47 x 29 = 1363 rows). The manifest's composabilityCells 17430 is
    # 581 x 30: it counts the retired `bandTouch` too, which no metric serves and the matrix therefore has no column for.
    # 2026-11-19, contract 180.4.0: 16994 = 586 x 29 (_moves_180_4.json: five added, none retired)
    assert len(rows) == 17052   # 2026-11-30, contract 187.1.0: 588 x 29 (_moves_187_1.json: two added)
    assert len({r["metric"] for r in rows}) == 588
    assert len({r["transform"] for r in rows}) == 29      # + the six v135 statistics; + relativeTo (v142.3); + the 5 smoothers; + roc (161.0.0); unchanged at 168.3.0
    assert "levelInteraction" in {r["transform"] for r in rows} and "bandTouch" not in {r["transform"] for r in rows}


def test_structural_shape_count_is_1018():
    """619 legal atoms + 301 chained forms = 920 since 2026-10-12: the 61.2.0 corpus less the 62 `bandTouch`
    atoms that left at v100 (the 108 write schema's transformId enum has no `bandTouch`; omega.contract derives
    the retirement and drops it from every Metric.transforms). bandTouch never chained, so the 301 are unchanged.

    It was 681 + 301 = 982 at contract 61.2.0.

    Was 663 + 355 = 1018 at 54.1.0 (name kept for history; the number moved). Atoms grew
    12 -> 681 (663 + 18): the twelve new metrics contribute 45 atoms of their own (eleven
    at 4 transforms each plus PRIOR_TPO_SHAPE at 1), while PDH, PDL and the seven pivots
    each shed 3 atoms (trajectory, aggregate, efficiency) going candle -> timeless,
    -27. 45 - 27 = 18, matching the corpus's own 663 -> 681.

    Chained forms FELL despite atoms growing, because the same nine metrics also lost
    `chainSuccessors: [trajectory, aggregate, efficiency]` on their `distance` and
    `spread` atoms - two chain-bearing atoms per metric, 18 removed from the
    "three general successors" bucket (93 -> 75 below), each worth 3 chained forms:
    18 x 3 = 54 fewer chained shapes (355 -> 301). The "four successors" (+rank) bucket
    is untouched (19 -> 19) because none of the nine ever chained spread into rank."""
    shapes = enumerate_shapes()
    atoms = [s for s in shapes if s.chained is None]
    chained = [s for s in shapes if s.chained is not None]
    # 670 + 229 = 899 since the re-extraction at 108.4.0, 2026-10-13. Atoms: 619 + 42 (the 15 new metrics' cells)
    # + 41 (levelInteraction on existing levels) - 30 (efficiency left oscillators/ratios) - 1 (a maxShare) - 1
    # (SPOT_CVD's spread) = 670. Chained: efficiency left every distance/spread chain, 301 -> 229. 920 on 2026-10-12.
    # 705 + 242 = 947 since the re-extraction at 110.2.0, 2026-10-14 (data/contract/metrics/_moves_110.json): atoms 670 - 18 (MACD 5, PPO 6, KC_MID 7) + 53 (the nine new metrics);
    # chained 229 -> 242 (the new metrics' distance/spread chains, less KC_MID's).
    # 731 + 250 = 981 since the re-extraction at 110.8.0, 2026-10-15 (data/contract/metrics/_moves_110_8.json): atoms + 26 (the two prior-bar Donchian edges
    # 7 each with levelInteraction; the four single-print edges value/distance/spread, 3 each); chained + 8 (the Donchian
    # edges' distance and spread chains; the single-print edges are timeless and chain nothing).
    # 1449 + 1155 = 2604 since the re-extraction at 135.2.0, 2026-10-26 (data/contract/metrics/_moves_135.json): atoms + 718
    # (43 metrics, and the six v135 statistics on every metric with a series home); chained: each distance / spread atom
    # chains into nine series outers (efficiency is back, README v135) and 21 of them into rank too.
    # 2429 + 3416 = 5845 since the re-extraction at 144.0.0, 2026-10-30 (_moves_144.json): 78 metrics, relativeTo on
    # every metric with a series home and its nine outers (1449 + 1155 = 2604 at 135.2.0)
    # 2607 + 3515 = 6122 since the re-extraction at 146.0.1, 2026-11-02 (_moves_146.json): the 13 MKT_* (value, the
    # series statistics, spread into its nine outers over market operands only, maxShare on the shares, classifyZone on
    # MKT_ABOVE_EMA), the eight CROWD_*_Z (value, rank), the two REGIME_WARNING_* (value), PAR_DEV (twelve cells the
    # hint serves, read by no section subject), and classifyZone on CVD, CUM_VOLUME_DELTA and SPOT_CVD
    # 4242 + 5642 = 9884 since the refresh at 149.1.0, 2026-11-07 (_moves_149.json): the 206 keys of 148.1.0 (pivots,
    # structure, swings, EQH / EQL) and the five smoothers on the 165 metrics that serve them; chained: each series inner
    # chains into the smoothers too, and rollingMin / rollingMax chain into distance (184, at offset 1)
    # 161.0.0 (2026-11-09): 4493 + 21422 = 25915 (4242 + 5642 = 9884 at 149.1.0). Atoms: `roc` on every metric that serves
    # it, VWMA20 and the two DONCHIAN_BROKEN_*_PRIOR in, BB_TOUCH out, levelInteraction on 33 more levels (_moves_161.json).
    # Chained: each rolling transform (aggregate, ema, rma, wma, rsi, cci, roc) gained 13 chain outers with chainedWindow,
    # and `roc` is a new outer on every series inner.
    # 2026-11-11, contract 168.3.0 (extraction 20261111): 4735 + 21849 = 26584 (4493 + 21422 = 25915 at 161.0.0), recounted
    # from data/contract/metrics/*.json and decomposed against the 161.0.0 records (_moves_168.json). Atoms + 242: 212
    # cells on the 47 added metrics, and 30 on HIGH_DEV / LOW_DEV, which went timeless -> candle and gained the fifteen
    # series transforms (trajectory, relativeTo and the thirteen rolling ones); none lost. Chained + 427: 185 on the added
    # metrics (EMA55 141; four each on the ten new candle levels - distance and spread into trajectory / efficiency; two
    # each on the two LIQUIDITY_POOL_*_TOUCHES - spread only) and 242 on HIGH_DEV / LOW_DEV (121 each: 7 rolling inners x
    # 13 outers, spread x 15, relativeTo x 15). NOT counted: the 660 `spread` chain successors 168 serves after aggregate /
    # ema / rma / wma on 165 metrics - recorded unmeasured (_unmeasured_108.json chainOuters.spread), so enumerate_shapes
    # holds no shape for them: 22509 served chainSuccessors entries - 660 = 21849.
    # 2026-11-12, contract 169.4.0 (OMEGA v0.13.1): the chained `spread` is measured and modelled, so the 660 are shapes
    # (each with its first served operand): 22509 chained, 4735 + 22509 = 27244. The corpus did not move.
    # 2026-11-19, contract 180.4.0: 4771 atoms (+ 36 on the five added keys), 22653 chained (+ 144, ATH's chains and the
    # day / week levels' spread chains), 27424 shapes; the v181 rule removes no structural shape
    assert len(atoms) == 4779   # 2026-11-30, contract 187.1.0: + 8, the four transforms of each of the two pool ages
    assert len(chained) == 22657   # + 4: each pool age's two chains
    assert len(shapes) == 27436


def test_enumeration_agrees_with_the_matrix_on_which_atoms_are_legal():
    """The enumeration must not invent or drop an atom the corpus disagrees with. The matrix is the 61.2.0
    extraction's record and keeps `bandTouch`; the space has dropped what the served enum retired since."""
    retired = set(load().retired_transforms)
    from_matrix = {(r["metric"], r["transform"])
                   for r in _matrix_rows() if r["legal"] == "yes" and r["transform"] not in retired}
    from_code = {(s.metric, s.transform)
                 for s in enumerate_shapes() if s.chained is None}
    assert from_code == from_matrix


def test_chain_successors_split_93_and_19():
    """75 atoms take the 3 general successors; 19 also take rank, at contract 61.2.0.

    Was 93/19 at 54.1.0 (name kept for history), 42/10 on the 86-metric August roster.
    The three-successor bucket lost exactly PDH, PDL and the seven pivots' `distance`
    and `spread` atoms (9 metrics x 2 = 18) when those nine went candle -> timeless and
    dropped chainSuccessors from both: 93 - 18 = 75. The four-successor (+rank) bucket
    is untouched at 19 - none of the nine ever offered a rank chain."""
    shapes = enumerate_shapes()
    by_atom: dict[tuple[str, str], set[str]] = {}
    for s in shapes:
        if s.chained:
            by_atom.setdefault((s.metric, s.transform), set()).add(s.chained)
    three = [k for k, v in by_atom.items() if v == {"trajectory", "aggregate", "efficiency"}]
    four = [k for k, v in by_atom.items()
            if v == {"trajectory", "aggregate", "efficiency", "rank"}]
    # since the re-extraction at 108.4.0, 2026-10-13 the general successors are TWO (trajectory, aggregate): 83 atoms take
    # them, 21 also take rank. Was 75 x {trajectory, aggregate, efficiency} and 19 with rank at 61.2.0.
    two = [k for k, v in by_atom.items() if v == {"trajectory", "aggregate"}]
    two_rank = [k for k, v in by_atom.items() if v == {"trajectory", "aggregate", "rank"}]
    assert (len(three), len(four)) == (0, 0)
    # since the re-extraction at 135.2.0, 2026-10-26 the general successors are NINE (README v135: efficiency is accepted
    # over distance and spread again, and six series statistics): 105 atoms take them, 21 also take rank.
    nine = {"trajectory", "aggregate", "efficiency", "zscore", "stddev", "linregSlope", "pctl", "rollingMin",
            "rollingMax"}
    # 355 since the re-extraction at 146.0.1, 2026-11-02 (_moves_146.json): + the ten MKT_* that offer spread (MKT_BREADTH,
    # MKT_REGIME and MKT_STRENGTH do not) and PAR_DEV's relativeTo; 344 at 144.0.0, 105 at 135.2.0; relativeTo chains the
    # nine, never rank
    # since the refresh at 149.1.0, 2026-11-07 each of those atoms also chains into the five smoothers: fourteen outers
    smoothers = {"ema", "rma", "wma", "rsi", "cci"}
    assert len([k for k, v in by_atom.items() if v == nine]) == 0
    # 161.0.0 (2026-11-09): `roc` is a sixth smoother-class outer (fifteen outers in all); 360 atoms take the fifteen (355
    # at 149.1.0 with fourteen) and 33 also take rank (32 at 149.1.0)
    smoothers6 = smoothers | {"roc"}
    assert len([k for k, v in by_atom.items() if v == nine | smoothers]) == 0
    # 2026-11-11, contract 168.3.0 (extraction 20261111): 366 take the fifteen (360 at 161.0.0: + spread and relativeTo on
    # EMA55, HIGH_DEV and LOW_DEV) and 34 also take rank (33: + EMA55 x distance)
    # 2026-11-19, contract 180.4.0: 369 (+ ATH's distance, spread and relativeTo)
    assert len([k for k, v in by_atom.items() if v == nine | smoothers6]) == 369
    assert len([k for k, v in by_atom.items() if v == nine | smoothers6 | {"rank"}]) == 34   # 33 at 161.0.0; 21 at 135.2.0
    # 161.0.0: the rolling transforms (aggregate, ema, rma, wma, rsi, cci, roc) chain into thirteen outers (the fifteen
    # less trajectory and efficiency), 1162 atoms - each outer carries `chainedWindow`
    # 2026-11-11, contract 168.3.0: 1183 = 169 metrics x 7 inners (1162 = 166 x 7 at 161.0.0: + EMA55, HIGH_DEV, LOW_DEV).
    # The corpus now also lists `spread` after aggregate / ema / rma / wma on 165 of the 169; it is recorded unmeasured and
    # enumerate_shapes skips it, so the ENUMERATED successor set of those inners is still these thirteen.
    # 2026-11-12, contract 169.4.0 (OMEGA v0.13.1): `spread` is enumerated, so 660 of the 1183 (aggregate / ema / rma /
    # wma on 165 metrics) take the thirteen AND spread; 523 the thirteen alone (rsi / cci / roc everywhere, and the
    # averages on the four metrics that serve no spread after them)
    thirteen = (nine | smoothers6) - {"trajectory", "efficiency"}
    # 2026-11-19, contract 180.4.0: 526 (+ ATH x rsi / cci / roc)
    assert len([k for k, v in by_atom.items() if v == thirteen]) == 526
    assert len([k for k, v in by_atom.items() if v == thirteen | {"spread"}]) == 664   # 660 until 180.4.0 (+ ATH)
    # 148.1.0: rollingMin / rollingMax -> distance (offsetMinimum 1), and the two structure levels' distance / spread
    # chain into trajectory and efficiency only; 161.0.0: levelInteraction became a chain outer on those 190 atoms (184 at 149.1.0)
    # 2026-11-11, contract 168.3.0: 192 (+ EMA55's rollingMin and rollingMax)
    # 2026-11-19, contract 180.4.0: 194 (+ ATH's rollingMin and rollingMax)
    assert len([k for k, v in by_atom.items() if v == {"distance", "levelInteraction"}]) == 194
    assert len([k for k, v in by_atom.items() if v == {"distance"}]) == 0
    # 2026-11-11, contract 168.3.0: 26 (4 at 161.0.0): + distance and spread on the ten new candle levels (EQH_LEVEL,
    # EQL_LEVEL, INTERNAL_PENDING_HIGH / _LOW, SWING_PENDING_HIGH / _LOW, LIQUIDITY_POOL_ABOVE / _BELOW and their
    # _RETIRED: 20) and spread on the two LIQUIDITY_POOL_*_TOUCHES (2)
    assert len([k for k, v in by_atom.items() if v == {"trajectory", "efficiency"}]) == 28   # 2026-11-30, contract 187.1.0: + the two LIQUIDITY_POOL_*_AGE
    # 91 and 20 since the re-extraction at 110.2.0, 2026-10-14 (data/contract/metrics/_moves_110.json): KC_MID's distance -> rank left with it.
    # 95 since the re-extraction at 110.8.0, 2026-10-15 (data/contract/metrics/_moves_110_8.json): the Donchian prior edges' distance and spread.
    assert (len(two), len(two_rank)) == (0, 0)     # 95 and 20 at 110.8.0


def test_expanding_operands_and_orderings_gives_8999():
    """8,429 at contract 61.2.0 (name kept for history - was 8999 at 54.1.0, 2,200 until
    2026-08-26, when 64 illegal shapes came out of the enumeration).

    The 570-shape drop nets two opposing moves. Unchained spread shapes grew (every
    metric's spreadOperands pool widened to include the twelve new metrics, and eleven
    of those twelve offer their own unchained spread atom). Chained spread shapes fell
    much further: PDH, PDL and the seven pivots no longer chain spread into a series at
    all (they lost the chainSuccessors), AND every one of those nine plus the twelve new
    metrics is timeless, so any OTHER metric's spread chained into aggregate/trajectory/
    efficiency now refuses whenever the operand is one of these 21 names (see
    tests/test_spread_chain_operand.py - a series chain needs a candle-backed operand).
    Net effect verified directly against the corpus: -570.

    Chaining spread -> rank narrows the legal operand set via the contract's
    `rankableSpreadOperands`; the enumerator paired the chain with all of spread's
    operands instead. omega's own validator had always refused those 64 - only
    enumerate_shapes disagreed. See tests/test_space_validate_agreement.py.
    """
    # 8,575 since the re-extraction at 108.4.0, 2026-10-13; 8,367 on 2026-10-12 (bandTouch retired).
    # 9,103 since the re-extraction at 110.2.0, 2026-10-14 (data/contract/metrics/_moves_110.json).
    # 10,257 since the re-extraction at 110.8.0, 2026-10-15 (data/contract/metrics/_moves_110_8.json).
    # 30,761 since the re-extraction at 135.2.0, 2026-10-26: each spread chain into the nine outers over its served operands.
    # 113934 at 144.0.0 (30761 at 135.2.0: the 78 added metrics as spread operands)
    # 115035 at 146.0.1: the MKT_* spread pairs and the CROWD_*_Z rank orderings
    # 2026-11-11, contract 168.3.0 (extraction 20261111): 346691 (306357 at 161.0.0), recounted from the corpus: + 40334 =
    # 32186 unchained spread pairs (139046 -> 171232, the sum of spreadOperands over the 501 spread atoms) + 7588 chained
    # spread pairs (144072 -> 151660) + 560 shapes of other transforms (23239 -> 23799). The 32186: 43 of the 47 added
    # metrics offer spread and are operands, so 372 existing pools gained 41 names and 10 gained 2 (15272, _moves_168.json
    # spreadOperandListsMoved) and the 43 new atoms bring their own pools (41 x 412 + 2 x 11 = 16914). The chained `spread`
    # 168 serves after an average is unmeasured and in none of the three.
    # 2026-11-12, contract 169.4.0 (OMEGA v0.13.1): 508207 = 346691 + 161516 chained-spread shapes (aggregate / ema / rma
    # / wma -> spread over every operand the inner serves in chainedOuters.spread.operands); the corpus did not move.
    # 2026-11-19, contract 180.4.0 (OMEGA v0.15.0, _moves_180_4.json): five keys in (ATH in every price operand list, the four day / week levels as anchor-rung operands), and the announced v181 rule leaves out every reference price (CLOSE, LAST) as the plain operand of a spread whose base is not one: 515961 (519029 without the v181 rule)
    # 2026-11-20, contract 182.3.2 (OMEGA v0.16.0, _moves_182.json): v181 is served - the hints themselves list no
    # reference price for a base that is not one (the same pairs v0.15.0 left out by rule), and CLOSE's own averages
    # keep LAST as a chained spread operand, four shapes v0.15.0 left out (CLOSE x aggregate | ema | rma | wma)
    assert len(enumerate_shapes(expand_operands=True)) == 516153   # 515965 at 182.3.2 - 187.0.0; 515961 at 180.4.0; 508207 at 169.4.0 - 171.0.0; 306357 at 161.0.0 (2026-11-09); 270913 at 149.1.0: the 206 keys, the smoothers over each spread (then the 13 chained-window outers, roc, VWMA20)


def test_chained_rank_expands_over_its_own_ordering_axis():
    """chainedRankOrderings is separate from the metric's own rankOrderings.

    Missing this axis undercounts the space. The rank-chain atoms carry
    [hi, lo, far, near] and expand to 40 forms - 104 until 2026-08-26, when the
    rankableSpreadOperands narrowing was applied and 64 illegal pairings were dropped.
    """
    expanded = enumerate_shapes(expand_operands=True)
    rank_chains = [s for s in expanded if s.chained == "rank"]
    # 76 at 61.2.0; the swing fractals +8 (108.4); KC_MID's -4 at 110.2.0 (2026-10-14); the prior swing fractals +4 (135.2.0)
    # 2026-11-11, contract 168.3.0 (extraction 20261111): 148 = 144 + EMA55 x distance -> rank over its four orderings (the
    # one rank chain among the 47 added metrics; no existing rank chain moved)
    assert len(rank_chains) == 148   # 144 at 161.0.0 (2026-11-09); 132 at 149.1.0; 84 at 135.2.0
    assert {s.ordering for s in rank_chains} == {"hi", "lo", "far", "near"}


def test_expansion_produces_no_duplicate_rows():
    expanded = enumerate_shapes(expand_operands=True)
    assert len(expanded) == len(set(expanded))


# Structural shapes that legally enumerate but have NO legal expansion. Measured
# 2026-09-09, not assumed: RVOL gained the `spread` transform (the August corpus noted it
# had none), and its whole operand pool is the two ratio-unit regime metrics
# REGIME_VOL_ATR_RATIO and REGIME_VOL_BBW_RATIO - both TIMELESS. Chaining a spread whose
# operand is timeless is refused (REPORT_COLUMN_CHAIN_UNSUPPORTED, see
# tests/test_spread_chain_operand.py), so every expansion of RVOL x spread x <successor>
# is illegal and the shape drops out. The unchained RVOL x spread survives.
# Since the re-extraction at 135.2.0, 2026-10-26 the set is EMPTY: v135 "A series chain over a spread operand with no
# per-bar value ... is no longer offered", so RVOL x spread serves no chainSuccessors and the shapes never enumerate.
# Before: ("RVOL", "spread", "trajectory"), ("RVOL", "spread", "aggregate").
EXPANSION_DEAD_ENDS: set = set()


def test_expansion_loses_only_the_measured_dead_ends():
    """Every structural shape survives expansion EXCEPT the measured dead ends above.

    Held with no exceptions on the 86-metric August roster. If this set grows, a new
    metric has been given a transform whose only operands cannot carry it - which is
    worth knowing rather than papering over.
    """
    plain = {(s.metric, s.transform, s.chained) for s in enumerate_shapes()}
    wide = {(s.metric, s.transform, s.chained)
            for s in enumerate_shapes(expand_operands=True)}
    assert plain - wide == EXPANSION_DEAD_ENDS
    assert wide - plain == set()


def test_shape_converts_to_a_validatable_column():
    shape = ColumnShape(metric="EMA5", transform="spread",
                        chained="trajectory", operand="EMA13", ordering=None)
    col = shape.to_column()
    assert col.metric == "EMA5"
    assert col.transformId == "spread"
    assert col.chainedTransformId == "trajectory"
    assert col.inputs is not None and col.inputs[0].metric == "EMA13"
    assert col.timeframe.rel == "anchor"


# --- querying the space -----------------------------------------------------

def test_only_trajectory_fans_out():
    """composition_rules.fanOut: every other transform emits exactly one header."""
    plain = ColumnShape(metric="RSI14", transform="value")
    traj = ColumnShape(metric="RSI14", transform="trajectory")
    assert header_cost(plain) == 1
    assert header_cost(traj, window=4) == 5      # 4 slots + _trend
    assert header_cost(traj, window=8) == 9


def test_platform_used_pairs_come_from_the_shipped_templates():
    used = platform_used()
    assert used, "platform templates must yield at least one (metric, transform) pair"
    assert all(isinstance(p, tuple) and len(p) == 2 for p in used)


def test_query_filters_by_family():
    want = {m for m, mm in load().metrics.items() if mm.family == "volumeFlow"}
    got = query(family="volumeFlow")
    assert got
    assert {s.metric for s in got} == want


def test_query_by_max_headers_excludes_fan_out():
    cheap = query(max_headers=1)
    assert cheap
    assert all("trajectory" not in (s.transform, s.chained) for s in cheap)


def test_query_can_isolate_what_the_platform_never_uses():
    """The 'what haven't I thought of' question, answered against shipped templates."""
    unused = query(platform_uses=False)
    used = query(platform_uses=True)
    assert unused and used
    assert not ({(s.metric, s.transform) for s in used}
                & {(s.metric, s.transform) for s in unused})
    # 2026-11-11, contract 168.3.0 (extraction 20261111): the structural space of test_structural_shape_count_is_1018
    # 2026-11-12, contract 169.4.0: 27244 (the chained spread's 660 joined it)
    assert len(unused) + len(used) == 27436   # 27424 at 180.4.0 - 187.0.0; 27244 at 169.4.0 - 171.0.0; 25915 at 161.0.0 (2026-11-09); 9884 at 149.1.0; 6122 at 146.0.1; 5845 at 144.0.0; 2604 at 135.2.0


def test_query_with_no_filters_is_the_whole_space():
    # 2026-11-11, contract 168.3.0 (extraction 20261111): 26584 structural / 346691 expanded, the two counts derived above
    # 2026-11-12, contract 169.4.0: 27244 / 508207 (the chained spread modelled)
    # 2026-11-19, contract 180.4.0: 27424 / 515961
    # 2026-11-20, contract 182.3.2: 27424 / 515965
    assert len(query()) == 27436                      # 27244 at 169.4.0 - 171.0.0; 25915 at 161.0.0 (2026-11-09); 9884 at 149.1.0; 6122 at 146.0.1; 5845 at 144.0.0; 2604 at 135.2.0, 899 at 108.4.0, 947 at 110.2.0, 981 at 110.8.0
    assert len(query(expand_operands=True)) == 516153  # 515965 at 182.3.2 - 187.0.0; 515961 at 180.4.0; 508207 at 169.4.0 - 171.0.0; 306357 at 161.0.0 (2026-11-09); 270913 at 149.1.0; 115035 at 146.0.1; 113934 at 144.0.0; 30761 at 135.2.0; 8575 at 108.4.0, 9103 at 110.2.0, 10257 at 110.8.0
