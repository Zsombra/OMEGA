"""Contract 185.6.0 (OMEGA v0.19.0): the ACTIVATION axis.

`stage_strategy_draft` takes one more axis, ACTIVATION = {activation: {regime, schedule}}, optional, between
CONDITIONS and ENTRY. OMEGA stages it only when the thesis names a policy; omega/activation.py judges it offline by
the write schema and by the rules the live stage answered on 2026-11-29 (data/audit/activation_185_6_2026-11-29.json:
one create draft, 89 versions, discarded, never committed). Every rule here is replayed from that record."""
import copy
import json
from dataclasses import replace
from pathlib import Path

import pytest

from omega.activation import (ACTIVATION_PROBES_185_6 as ACTIVATION_PROBES, PLATFORM_ACTIVATION, conviction_emitted, served,
                              validate_activation)
from omega.contract import stage_schema
from omega.generate import AXES, PRESETS, plan

ROOT = Path(__file__).resolve().parents[1]
RECORD = json.loads((ROOT / ACTIVATION_PROBES).read_text(encoding="utf-8"))
SCHEMA_185_2 = json.loads((ROOT / "data/contract/stage_strategy_draft/schema_20261127T002954Z.json")
                          .read_text(encoding="utf-8"))
# 2026-11-30, contract 187.0.0 (OMEGA v0.21.0): the pinned capture is the 187.0.0 one (tests/test_contract_187.py);
# 2026-11-30, contract 186.0.0 (OMEGA v0.20.0): the pinned capture is the 186.0.0 one (tests/test_contract_186.py); this
# file stays the record of 185.6.0 and reads its own capture by path
SCHEMA_185_6 = json.loads((ROOT / "data/contract/stage_strategy_draft/schema_20261129T053712Z.json")
                          .read_text(encoding="utf-8"))
OK = "no error"


def _thesis(**kw):
    return replace(PRESETS["trend-continuation"], **kw)


def _policy(**regime):
    p = copy.deepcopy(PLATFORM_ACTIVATION)
    p["regime"].update(regime)
    return p


def _agrees(findings, errors) -> bool:
    """The platform names one error at a time; OMEGA names every one. They agree when OMEGA is clean exactly where
    the platform is, and otherwise quotes the platform's sentence."""
    if not errors:
        return not findings
    return any(errors[0]["message"] in f.message for f in findings)


# --- the write surface ------------------------------------------------------------------------------------------
def test_the_pinned_write_schema_is_185_6_0_and_serves_the_axis():
    # 2026-11-30: pinned until then; 186.0.0 moved no schema, so the pinned capture's stage schemas equal this one's
    doc = SCHEMA_185_6
    assert (doc["contractVersion"], doc["buildSha"][:8]) == ("185.6.0", "105cd991")
    for part in ("inputSchema", "outputSchema"):
        assert stage_schema()["stage_strategy_draft"][part] == doc["stage_strategy_draft"][part]
    assert served() and not served(SCHEMA_185_2)
    axes = doc["stage_strategy_draft"]["inputSchema"]["properties"]["axes"]
    assert tuple(a for a in AXES) == ("IDENTITY", "TIMEFRAME_PROFILE", "REPORT", "MARKET_READ", "CONDITIONS",
                                      "ACTIVATION", "ENTRY", "TRADE_LEVEL_POLICY", "POSITION_MANAGEMENT")
    assert set(axes["properties"]) == set(AXES) and "required" not in axes      # every axis optional on a stage
    out = doc["stage_strategy_draft"]["outputSchema"]["properties"]["stagedAxes"]["items"]["enum"]
    assert [a for a in out if a != "ORIGIN"] == list(AXES)                        # the published order


def test_the_axis_is_the_only_thing_that_moved_in_the_six_draft_tools_against_185_2_0():
    new = SCHEMA_185_6          # 2026-11-30: its own capture (the pinned one is 186.0.0's, whose sentence differs)
    moved = set()

    def walk(a, b, path):
        if isinstance(a, dict) and isinstance(b, dict):
            for k in set(a) | set(b):
                if k not in a or k not in b:
                    moved.add(f"{path}/{k}")
                else:
                    walk(a[k], b[k], f"{path}/{k}")
        elif a != b:
            moved.add(path)

    for tool in ("stage_strategy_draft", "get_strategy_draft", "commit_strategy_draft", "list_strategy_drafts",
                 "preview_strategy_report", "get_strategy"):
        for part in ("description", "inputSchema", "outputSchema"):
            walk(SCHEMA_185_2[tool][part], new[tool][part], f"{tool}/{part}")
    assert moved == {
        "stage_strategy_draft/description",
        "stage_strategy_draft/inputSchema/properties/axes/properties/ACTIVATION",
        "stage_strategy_draft/outputSchema/properties/axesMeta/properties/ACTIVATION",
        "stage_strategy_draft/outputSchema/properties/stagedAxes/items/enum",
        "get_strategy_draft/outputSchema/properties/diff/items/properties/axis/enum",
        "get_strategy_draft/outputSchema/properties/draft/anyOf",      # a list: axesMeta.ACTIVATION, content.ACTIVATION
        "list_strategy_drafts/outputSchema/properties/drafts/items/properties/axes/items/enum",
        "commit_strategy_draft/outputSchema/properties/strategy/properties/activation",
        "commit_strategy_draft/outputSchema/properties/strategy/required",
        "get_strategy/outputSchema/properties/strategy/properties/activation",
        "get_strategy/outputSchema/properties/strategy/required",
    }
    held = new["get_strategy_draft"]["outputSchema"]["properties"]["draft"]["anyOf"][0]["properties"]
    was = SCHEMA_185_2["get_strategy_draft"]["outputSchema"]["properties"]["draft"]["anyOf"][0]["properties"]
    for part in ("axesMeta", "content"):
        assert set(held[part]["properties"]) - set(was[part]["properties"]) == {"ACTIVATION"}
    desc = new["stage_strategy_draft"]["description"]
    assert "both off means always on" in desc and "stored and not yet read by a deployment" in desc


# --- what a plan stages -----------------------------------------------------------------------------------------
def test_a_thesis_naming_no_policy_stages_no_activation_axis():
    p = plan(PRESETS["trend-continuation"])
    assert PRESETS["trend-continuation"].activation is None
    assert "ACTIVATION" not in p.axes() and tuple(p.axes()) == tuple(a for a in AXES if a != "ACTIVATION")
    assert p.activation_findings() == []
    assert not any(line.startswith("activation") for line in p.critique())
    assert "ACTIVATION" not in p.axes_update({})


def test_a_named_policy_is_staged_whole_as_written_on_create_and_on_update():
    policy = _policy(enabled=True, regimes=["bull_trend", "bull_range"], minConviction="high")
    policy["schedule"] = {"enabled": True, "windows": [{"hours": [13, 14, 15], "days": [1, 2, 3, 4, 5]}]}
    thesis = _thesis(activation=policy)
    p = plan(thesis)
    axes = p.axes()
    assert tuple(axes) == AXES and axes["ACTIVATION"] == {"activation": policy}
    assert axes["ACTIVATION"]["activation"] is not thesis.activation              # a copy
    assert p.activation_findings() == []
    update = p.axes_update({})
    assert update["ACTIVATION"] == {"activation": policy}
    assert tuple(update) == ("IDENTITY", "TIMEFRAME_PROFILE", "REPORT", "MARKET_READ", "CONDITIONS", "ACTIVATION")
    assert any(line.startswith("activation: the thesis's own policy") for line in p.critique())


def test_a_refused_policy_is_named_in_the_critique_and_never_repaired():
    policy = _policy(regimes=["fallback"])
    p = plan(_thesis(activation=policy))
    assert p.axes()["ACTIVATION"] == {"activation": policy}                       # staged as written
    assert [f.code for f in p.activation_findings()] == ["ACTIVATION_REGIME_FALLBACK"]
    assert any(line.startswith("activation error:") and "fallback" in line for line in p.critique())


# --- the rules, replayed from the record ------------------------------------------------------------------------
def test_the_record_is_of_the_pinned_contract_and_was_discarded():
    # 2026-11-30, contract 186.0.0 (OMEGA v0.20.0): the record is of 185.6.0, the pinned contract until then; the
    # rules were not re-measured at 186.0.0 (its schemas equal 185.6.0's, tests/test_contract_186.py)
    doc = SCHEMA_185_6
    assert (RECORD["contractVersion"], RECORD["buildSha"]) == (doc["contractVersion"], doc["buildSha"])
    assert "discarded at draftVersion 89 and read back null" in RECORD["_what"]
    assert RECORD["readBack"]["committedRevision"] is None


def test_the_platforms_own_policy_is_what_the_record_read_and_it_stages_clean():
    assert PLATFORM_ACTIVATION == RECORD["platformDefault"] == RECORD["readBack"]["ACTIVATION"]["activation"]
    assert validate_activation(PLATFORM_ACTIVATION) == []


@pytest.mark.parametrize("probe", RECORD["hand"], ids=lambda p: p["case"])
def test_every_hand_probe_replays(probe):
    findings = validate_activation(probe["sent"])
    if probe["answer"].startswith(OK):
        assert findings == []
    else:
        assert any(probe["answer"] in f.message for f in findings), [str(f) for f in findings]
        assert all(f.severity == "error" for f in findings)


def test_the_conviction_matrix_replays_cell_by_cell():
    cells = 0
    for key, row in RECORD["matrix"].items():
        regime, volatility = key.split("|")
        for floor, errors in row.items():
            findings = validate_activation(_policy(enabled=True, regimes=[regime], volatilities=[volatility],
                                                   minConviction=floor))
            assert _agrees(findings, errors), (key, floor, [str(f) for f in findings])
            cells += 1
    assert cells == 60 and len(conviction_emitted()) == 12
    assert all("uncertain" not in levels for levels in conviction_emitted().values())


def test_a_floor_is_judged_against_the_union_of_the_listed_pairs():
    for probe in RECORD["unions"]:
        findings = validate_activation(_policy(enabled=True, regimes=probe["regimes"],
                                               volatilities=probe["volatilities"],
                                               minConviction=probe["minConviction"]))
        assert _agrees(findings, probe["answer"]["errors"]), probe
    # low is emitted by a contracting trend alone, maximum by an expanding trend alone: listing both accepts both
    both = dict(enabled=True, regimes=["bull_trend"], volatilities=["contracting", "expanding"])
    assert validate_activation(_policy(**both, minConviction="low")) == []
    assert validate_activation(_policy(**both, minConviction="maximum")) == []
    alone = validate_activation(_policy(enabled=True, regimes=["bull_range"], volatilities=["normal"],
                                        minConviction="low"))
    assert [f.code for f in alone] == ["ACTIVATION_CONVICTION_NEVER_EMITTED"]
    assert "they emit medium, high" in alone[0].message


def test_the_other_probes_replay():
    for probe in RECORD["others"]:
        assert _agrees(validate_activation(probe["sent"]), probe["answer"]["errors"]), probe["case"]


def test_a_gates_rules_hold_while_the_gate_is_off_except_the_no_window_rule():
    assert [f.code for f in validate_activation(_policy(enabled=False, regimes=[]))] == ["ACTIVATION_REGIMES_EMPTY"]
    off = copy.deepcopy(PLATFORM_ACTIVATION)
    off["schedule"] = {"enabled": False, "windows": [{"hours": [24], "days": [1]}]}
    assert [f.code for f in validate_activation(off)] == ["ACTIVATION_WINDOW_HOUR_RANGE"]
    assert validate_activation(PLATFORM_ACTIVATION) == []                  # schedule off with no window: accepted
    on = copy.deepcopy(PLATFORM_ACTIVATION)
    on["schedule"]["enabled"] = True
    assert [f.code for f in validate_activation(on)] == ["ACTIVATION_SCHEDULE_NO_WINDOW"]


def test_omega_names_every_error_where_the_platform_names_the_first():
    bad = {"regime": {"enabled": True, "regimes": [], "minConviction": None, "volatilities": ["normal", "normal"],
                      "duringWarnings": "run"},
           "schedule": {"enabled": True, "windows": [{"hours": [5, 5, 30], "days": []}]}}
    assert [f.code for f in validate_activation(bad)] == [
        "ACTIVATION_REGIMES_EMPTY", "ACTIVATION_VOLATILITIES_REPEATED", "ACTIVATION_WINDOW_HOUR_RANGE",
        "ACTIVATION_WINDOW_HOUR_REPEATED", "ACTIVATION_WINDOW_NO_WEEKDAY"]
    assert all(f.path.startswith("activation.") for f in validate_activation(bad))


def test_a_malformed_policy_is_a_shape_error_by_the_schema_and_the_rules_are_not_reached():
    for broken in ({"regime": {"enabled": True}}, {**PLATFORM_ACTIVATION, "extra": 1},
                   _policy(duringWarnings="stop"), _policy(minConviction="extreme"), _policy(regimes=["sideways"])):
        findings = validate_activation(broken)
        assert findings and {f.code for f in findings} == {"ACTIVATION_SHAPE"}, broken


def test_a_policy_against_a_capture_before_185_6_0_is_refused_as_not_served():
    findings = validate_activation(PLATFORM_ACTIVATION, SCHEMA_185_2)
    assert [f.code for f in findings] == ["ACTIVATION_NOT_SERVED"] and "185.2.0" in findings[0].message
