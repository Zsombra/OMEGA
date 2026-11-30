"""A spread chained into a series-building transform needs a candle-backed operand.

The contract does NOT publish this rule. It was found by rendering: batch 5 of the spread
sweep was refused at ATR x spread(SPOT_CVD) -> aggregate, after 544 pairs had already
passed clean.

    [column-grammar] transform 'spread' cannot be chained into 'aggregate': 'spotCVD'
    resolves from the bundle and has no per-bar value, so the relation is a single scalar
    with no series to build

Probed on both axes before being encoded - three different timeless operands (a flow
metric, a price read, a published change) against one chain, then one operand across all
three chains, each render carrying a candle-operand control that passed. See
data/audit/spread_chain_operand.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from omega import contract as C
from omega.space import enumerate_shapes
from omega.types import Column
from omega.validate import SERIES_CHAINS, validate_column

AUDIT = Path(__file__).resolve().parents[1] / "data/audit/spread_chain_operand.json"


@pytest.fixture(scope="module")
def contract():
    return C.load()


def _errors(base, operand, chained, contract):
    col = Column.model_validate({
        "metric": base, "transformId": "spread", "timeframe": {"rel": "anchor"},
        "chainedTransformId": chained, "inputs": [{"metric": operand}]})
    return [f.code for f in validate_column(col, path="s",
                                            contract=contract) if f.severity == "error"]


@pytest.mark.parametrize("base,operand", [
    ("CLOSE", "LAST"),        # a timeless operand; ATR x spread(SPOT_CVD) surfaced the rule, but SPOT_CVD reads per bar since v136.1 (candle at 144.0.0, 2026-10-30)
    ("CLOSE", "MARK"),          # price read - proves it is not about CVD
    ("ATR_PCT", "CHG_24H"),     # published change - a third kind
])
@pytest.mark.parametrize("chained", sorted(SERIES_CHAINS))
def test_timeless_operand_cannot_feed_a_series_chain(base, operand, chained, contract):
    assert contract.metric(operand).is_timeless
    assert "REPORT_COLUMN_CHAIN_UNSUPPORTED" in _errors(base, operand, chained, contract)


@pytest.mark.parametrize("chained", ["aggregate", "trajectory"])
def test_candle_operand_still_feeds_a_series_chain(chained, contract):
    """The control that passed in every probe. Without it the rule could be 'spread
    never chains', which is false and would delete 770 legal shapes. Since the re-extraction at 108.4.0, 2026-10-13
    `spread` chains into [trajectory, aggregate] only - efficiency left every distance/spread chain - so the control is
    those two."""
    assert not contract.metric("RSI14").is_timeless
    assert _errors("ADX", "RSI14", chained, contract) == []


def test_rank_is_not_caught_by_this_rule(contract):
    """rank reduces to an ordinal rather than building a series, and is restricted by
    the contract's own rankableSpreadOperands instead. EMA13 is candle-backed and is the
    single rankable operand for EMA5 x spread."""
    assert _errors("EMA5", "EMA13", "rank", contract) == []


def test_the_enumerator_no_longer_produces_them(contract):
    offenders = [s for s in enumerate_shapes(expand_operands=True, contract=contract)
                 if s.transform == "spread" and s.chained in SERIES_CHAINS
                 and s.operand and contract.metric(s.operand).is_timeless]
    assert not offenders, f"{len(offenders)} refused shapes still enumerated"


def test_the_audit_record_still_describes_what_it_measured(contract):
    """The record is a dated measurement of the 2026-08-26 fix against the 86-metric
    corpus. It is history and is NOT re-derived here: 357 refused shapes and the
    2136 -> 1779 shrink are what that corpus produced. The live-space assertions moved
    to the test below when the corpus was refreshed to 144 metrics on 2026-09-09."""
    rec = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert rec["scope"]["enumeratedShapesRefused"] == 357
    assert rec["scope"]["expandedSpace"] == {"before": 2136, "after": 1779}


def test_the_rule_still_holds_on_the_current_corpus(contract):
    """What must stay true regardless of roster size: no timeless-operand spread chain is
    enumerated (asserted above), and the structural space is untouched by the rule because
    a structural spread shape carries no operand. Counts recomputed 2026-09-21 against the
    156-metric corpus (contract 61.2.0): 982 / 8429. They were 1018 / 8999 on the
    144-metric corpus (54.1.0), 488 / 1779 on the 86-metric one.

    The structural count (982) fell even though THIS rule never touches unexpanded
    shapes (a structural spread carries no operand to be timeless or not) - that drop is
    the metric/transform roster change covered in
    tests/test_space.py::test_structural_shape_count_is_1018. The expanded count (8429)
    additionally reflects this rule biting harder than before: PDH, PDL, the seven
    pivots and the twelve metrics added at 61.2.0 are all timeless, so any OTHER metric's
    spread chained into a series now refuses whenever one of those 21 names is the
    operand - on top of the nine no longer offering that chain themselves."""
    # 899 / 8575 since the re-extraction at 108.4.0, 2026-10-13 (171 metrics; efficiency off the spread/distance chains and
    # the oscillators; levelInteraction on 43 levels); 920 / 8367 on 2026-10-12 (bandTouch retired)
    # 947 / 9103 since the re-extraction at 110.2.0, 2026-10-14 (177 metrics, data/contract/metrics/_moves_110.json).
    # 981 / 10257 since the re-extraction at 110.8.0, 2026-10-15 (data/contract/metrics/_moves_110_8.json).
    # 2604 / 30761 since the re-extraction at 135.2.0, 2026-10-26 (data/contract/metrics/_moves_135.json).
    # 5845 / 113934 since the re-extraction at 144.0.0, 2026-10-30 (data/contract/metrics/_moves_144.json).
    # 6122 / 115035 since the re-extraction at 146.0.1, 2026-11-02 (data/contract/metrics/_moves_146.json).
    # 9884 / 270913 since the refresh at 149.1.0, 2026-11-07 (data/contract/metrics/_moves_149.json).
    # 26584 / 346691 since the re-extraction at 168.3.0, 2026-11-11 (extraction 20261111, data/contract/metrics/_moves_168.json):
    # 581 metrics, recounted from the corpus as in tests/test_space.py (structural 4735 atoms + 21849 chained; expanded
    # 171232 unchained spread pairs + 151660 chained + 23799 of other transforms). This rule still drops every timeless
    # operand of a series chain (asserted above), the 30 timeless among the 47 added metrics included; the chained `spread`
    # 168 serves after an average is a different chain (spread as the OUTER), recorded unmeasured and in neither count.
    # 27244 / 508207 since 2026-11-12 at 169.4.0 (OMEGA v0.13.1): the chained `spread` (spread as the OUTER, after an
    # average) measured and modelled - 660 structural and 161516 operand-expanded shapes; this rule is untouched by them
    # 27424 / 515961 since the re-extraction at 180.4.0, 2026-11-19 (OMEGA v0.15.0, _moves_180_4.json: five keys in, ATH
    # in every price operand list); the announced v181 rule leaves out every reference price as the plain operand of a
    # spread whose base is not one (519029 without it)
    assert len(enumerate_shapes(contract=contract)) == 27436   # 27424 at 180.4.0 - 187.0.0 (2026-11-30, 187.1.0: the two pool ages); 27244 at 169.4.0 - 171.0.0; 26584 at 168.3.0; 25915 at 161.0.0 (2026-11-09); 9884 at 149.1.0
    # 27424 / 515965 since the re-extraction at 182.3.2, 2026-11-20 (OMEGA v0.16.0, _moves_182.json): v181 is served,
    # the hints themselves list no reference price for a base that is not one, and CLOSE's own averages keep LAST
    # (CLOSE x aggregate | ema | rma | wma -> spread(LAST): four shapes v0.15.0 left out)
    assert len(enumerate_shapes(expand_operands=True, contract=contract)) == 516153  # 515961 at 180.4.0; 508207 at 169.4.0 - 171.0.0;  # 346691 at 168.3.0   # 306357 at 161.0.0 (2026-11-09); 270913 at 149.1.0
