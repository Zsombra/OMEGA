"""Contract 187.1.0 (OMEGA v0.22.0): the corpus re-extracted, and what the stage holds beyond its schema measured.

The six draft tools equal the 187.0.0 capture's. This pass re-read every metric hint (588: the two liquidity-pool ages
contract 185 added are records now), the vocabulary and the section templates, pinned the two schedule tools
(preview_strategy_close_coverage, get_strategy_market_hours) and probed the stage on ONE create draft, discarded
(data/audit/probes_187_1_2026-11-30.json). Every rule below is replayed from that record:

  * the 185.6.0 activation rules hold; a negative hour or weekday is refused; a schedule listing every hour of every
    weekday is refused while its gate is on;
  * a schedule that lets the strategy's timeframe decide no bar close is accepted by the stage and refused by omega,
    which counts what preview_strategy_close_coverage counts;
  * name / tagline / description at 50 / 80 / 500 characters; the axes of one stage at 256,000 UTF-8 bytes;
  * minRiskRewardRatio 0.5 .. 5; nine authorable main candles.
"""
import copy
import json
import re
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import get_args

import pytest

import omega.activation as A
import omega.preflight as P
from omega.authoring import validate_thesis, vocabulary
from omega.contract import load, stage_schema
from omega.execution import CATALOG_BOUNDS, validate_execution
from omega.generate import (AUTHORABLE_ANCHORS, CADENCE_FOR_ANCHOR, MODELLED_ANCHORS, PRESETS, REFUSED_ANCHORS,
                            REGIME_TF_FOR_ANCHOR, plan)
from omega.types import ANCHOR_TIMEFRAMES, Column
from omega.validate import validate_column
from tests.manifest_chain import extraction, surface, versions

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data/contract/stage_strategy_draft"
TOOLS = ("stage_strategy_draft", "get_strategy_draft", "commit_strategy_draft", "list_strategy_drafts",
         "preview_strategy_report", "get_strategy")
BUILD = "c265c2b1a179a35a2060c762c12ab505fcd863c2"
AGES = {"LIQUIDITY_POOL_ABOVE_AGE", "LIQUIDITY_POOL_BELOW_AGE"}
NINE = ["5m", "15m", "30m", "1h", "2h", "4h", "8h", "12h", "1d"]


def _j(path) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


RECORD = _j(A.ACTIVATION_PROBES)
RECORD_185_6 = _j(A.ACTIVATION_PROBES_185_6)
MANIFEST = _j("data/contract/_manifest.json")
S187 = _j("data/contract/stage_strategy_draft/schema_20261130T063410Z.json")
S187_1 = _j("data/contract/stage_strategy_draft/schema_20261130T145603Z.json")
SIDE = _j("data/contract/stage_strategy_draft/authoring_tools_20261130T145603Z.json")
SIDE_187 = _j("data/contract/stage_strategy_draft/authoring_tools_20261130T063410Z.json")
BASE = PRESETS["trend-continuation"]
ANCHOR = {"rel": "anchor"}


def _codes(findings) -> list[str]:
    return [f.code for f in findings]


def _policy(schedule=None, **regime) -> dict:
    p = copy.deepcopy(A.PLATFORM_ACTIVATION)
    p["regime"].update(regime)
    if schedule is not None:
        p["schedule"] = schedule
    return p


def _window(hours, days) -> dict:
    return {"enabled": True, "windows": [{"hours": hours, "days": days}]}


# --- the capture ------------------------------------------------------------------------------------------------------
def test_the_pinned_capture_is_187_1_0_and_its_six_tools_equal_187_0_0():
    doc = stage_schema()
    assert doc == S187_1
    assert (doc["contractVersion"], doc["buildSha"]) == ("187.1.0", BUILD)
    assert doc["_absent"] == [] and doc["managerRowAgrees"] is None and doc["surfaceHash"] is None
    assert "no battlegrid-manager row was given" in doc["readFrom"] and "168 tools" in doc["readFrom"]
    for tool in TOOLS:
        assert doc[tool] == S187[tool], tool                # description, inputSchema, outputSchema, annotations
    assert A.served()


def test_the_sidecar_holds_twelve_tools_and_the_ten_older_ones_did_not_move():
    import scripts.capture_write_surface as cws
    assert (SIDE["contractVersion"], SIDE["buildSha"], SIDE["_absent"]) == ("187.1.0", BUILD, [])
    assert SIDE["liveListSha256"] == S187_1["liveListSha256"] and SIDE["beside"] == "schema_20261130T145603Z.json"
    assert set(SIDE["tools"]) == set(cws.AUTHORING_TOOLS) and len(cws.AUTHORING_TOOLS) == 12
    assert cws.AUTHORING_TOOLS[-2:] == (A.COVERAGE_TOOL, A.MARKET_HOURS_TOOL)
    assert set(SIDE_187["tools"]) == set(cws.AUTHORING_TOOLS[:10])
    for name, tool in SIDE_187["tools"].items():
        assert SIDE["tools"][name] == tool, name
    for name in (A.COVERAGE_TOOL, A.MARKET_HOURS_TOOL):
        tool = SIDE["tools"][name]                  # the mcporter list carries no annotations: none is asserted here
        assert tool["description"] and tool["inputSchema"]["type"] == "object" and tool["annotations"] is None
        assert tool["outputSchema"]["type"] == "object"


def test_every_sentence_omega_quotes_is_in_the_pinned_tools():
    coverage, hours = SIDE["tools"][A.COVERAGE_TOOL], SIDE["tools"][A.MARKET_HOURS_TOOL]
    assert A.COVERAGE_SENTENCE in coverage["description"]
    assert "over the next 168 hours" in coverage["description"] and A.COVERAGE_HOURS == 168
    assert "every close counts when the schedule gate is off" in coverage["description"]
    schedule = coverage["inputSchema"]["properties"]["schedule"]["description"]
    assert "UTC weekdays 0 (Sunday)" in schedule and A.SUNDAY == 0
    assert "0 (Sunday) and 6 (Saturday)" in hours["outputSchema"]["properties"]["weekends"]["properties"]["days"][
        "description"]
    presets = hours["outputSchema"]["properties"]["presets"]["items"]["properties"]
    assert A.KEEPS_ITS_HOURS_SENTENCE in presets["nextShift"]["description"]
    assert tuple(presets["preset"]["enum"]) == A.MARKET_HOURS_PRESETS
    assert list(A.TIMEFRAME_MINUTES) == coverage["inputSchema"]["$defs"]["timeframe"]["enum"]
    stage = S187_1["stage_strategy_draft"]["description"]
    assert "at most 256,000 UTF-8 bytes; a larger stage is refused with VALIDATION_ERROR on axes" in stage
    assert P.STAGE_AXES_MAX_BYTES == 256_000
    strategy = S187_1["get_strategy"]["outputSchema"]["properties"]["strategy"]["properties"]
    assert {k: strategy[k]["maxLength"] for k in ("name", "tagline", "description")} == {
        k: limit for k, (limit, _) in P.IDENTITY_LIMITS.items()} == {"name": 50, "tagline": 80, "description": 500}
    # the stage's own IDENTITY schema declares none of them: the walk cannot see the limit
    identity = S187_1["stage_strategy_draft"]["inputSchema"]["properties"]["axes"]["properties"]["IDENTITY"]
    assert all("maxLength" not in identity["properties"][k] for k in ("name", "tagline", "description"))
    # the served schemas are looser than the stage on minRiskRewardRatio (0.5 .. 5 measured, below)
    assert strategy["minRiskRewardRatio"] == {"type": "number", "exclusiveMinimum": 0}


# --- the manifest and the corpus --------------------------------------------------------------------------------------
def test_the_manifest_names_187_1_0_for_the_extraction_and_the_write_surface():
    assert versions(MANIFEST)[:2] == ["187.1.0", "184.3.2"]
    ws = MANIFEST["writeSurface"]
    assert versions(ws)[:2] == ["187.1.0", "187.0.0"]
    assert (ws["servedContractVersion"], ws["buildSha"], ws["notedAt"]) == ("187.1.0", BUILD, "2026-11-30")
    assert ws["schema"] == "data/contract/stage_strategy_draft/schema_20261130T145603Z.json"
    assert ws["authoringTools"]["schema"] == "data/contract/stage_strategy_draft/authoring_tools_20261130T145603Z.json"
    assert (ROOT / ws["plan"]).is_file() and ws["supersedes"] is surface("187.0.0", MANIFEST)
    assert MANIFEST["extractedOn"] == "2026-11-30" and BUILD in MANIFEST["contractVersionSource"]
    assert {A.COVERAGE_TOOL, A.MARKET_HOURS_TOOL} <= set(MANIFEST["toolsUsed"]) and MANIFEST["writeToolsUsed"] == []
    index = _j("data/contract/metrics/_index.json")
    assert (index["contractVersion"], index["buildSha"], index["metricCount"]) == ("187.1.0", BUILD, 588)
    assert 'version = "0.22.0"' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")


def test_the_manifest_counts_are_the_corpus():
    from omega.space import enumerate_shapes
    c, counts = load(), MANIFEST["counts"]
    legal = sum(len(m.transforms) for m in c.metrics.values())
    assert (counts["metrics"], counts["families"], counts["authorableTransforms"]) == (len(c.metrics), 14, 30) == (
        588, 14, 30)
    assert (counts["composabilityCells"], counts["composabilityLegal"], counts["structuralAtoms"]) == (
        588 * 30, legal, legal) == (17640, 4779, 4779)
    assert counts["structuralShapes"] == len(enumerate_shapes()) == 27436
    assert counts["operandExpandedShapes"] == len(enumerate_shapes(expand_operands=True)) == 516153
    assert (counts["platformSectionTemplates"], counts["customSectionTemplates"]) == (len(c.platform_templates), 4)
    before = extraction("184.3.2", MANIFEST)["counts"]
    assert (before["metrics"], before["customSectionTemplates"], before["structuralShapes"]) == (586, 3, 27424)


def test_the_two_pool_ages_are_measured_records():
    c = load()
    assert AGES <= set(c.metrics) and c.unmeasured_metrics == {}
    assert _j("data/contract/metrics/_unmeasured_108.json")["metrics"] == {}
    served = set(S187_1["get_strategy"]["outputSchema"]["$defs"]["metricKey"]["enum"])
    assert set(c.metrics) == served and len(served) == 588
    for name, code in (("LIQUIDITY_POOL_ABOVE_AGE", "poolAboveAge"), ("LIQUIDITY_POOL_BELOW_AGE", "poolBelowAge")):
        m = c.metrics[name]
        raw = _j(f"data/contract/metrics/{name}.json")
        assert (m.code, m.family, raw["timeframeMode"]) == (code, "structure", "candle")
        assert raw["nativeOutput"] == {"kind": "numeric", "unit": "count", "precision": 0}
        assert [t["id"] for t in raw["transforms"]] == ["value", "trajectory", "spread", "efficiency"]
        assert set(raw["parameters"]) == {"equalBars", "equalThreshold"}
        assert raw["parameters"]["equalBars"]["defaultValue"] == 3
        assert raw["parameters"]["equalThreshold"]["defaultValue"] == 0.1
        # a column over it is no longer METRIC_UNMEASURED (it was from v0.18.0 to v0.21.0)
        assert validate_column(Column(metric=name, transformId="value", timeframe=ANCHOR)) == []
    families = _j("data/contract/categories.json")["categories"]
    assert {f["category"]: f["metricCount"] for f in families}["structure"] == 40
    assert sum(f["metricCount"] for f in families) == 588


def test_the_moves_record_is_the_corpus_against_184_3_2():
    moves = _j("data/contract/metrics/_moves_187_1.json")
    assert (moves["contractVersion"], moves["buildSha"]) == ("187.1.0", BUILD)
    assert moves["metrics"] == {"at184_3_2": 586, "at187_1_0": 588}
    assert set(moves["added"]) == AGES and moves["retired"] == []
    assert (moves["recordsMoved"], moves["recordsEqual"]) == (12, 574)
    gained = moves["operandListsThatGainedTheTwo"]
    assert set(gained) == {"BUY_TRADES", "SELL_TRADES", "TRADES", "DAY_OF_WEEK", "UTC_HOUR", "REGIME_MOM_BEAR_VOTES",
                           "REGIME_MOM_BULL_VOTES", "REGIME_RUN_BARS", "SWING_FRACTAL_HIGH_BARS_AGO",
                           "SWING_FRACTAL_LOW_BARS_AGO", "LIQUIDITY_POOL_ABOVE_TOUCHES",
                           "LIQUIDITY_POOL_BELOW_TOUCHES"}
    archived = {r["metric"]: r for p in sorted((ROOT / "data/contract/metrics/archive_20261122_extraction")
                                              .glob("_batch*.json")) for r in _j(p.relative_to(ROOT))}
    now = {r["metric"]: r for p in sorted((ROOT / "data/contract/metrics").glob("_batch*.json"))
           for r in _j(p.relative_to(ROOT))}
    assert set(now) - set(archived) == AGES and set(archived) <= set(now) and len(archived) == 586
    assert {m for m in archived if archived[m] != now[m]} == set(gained)
    for metric in gained:                                   # the two ids added to operand lists, nothing removed
        assert set(now[metric]["spreadOperands"]) - set(archived[metric]["spreadOperands"]) == AGES
        assert not set(archived[metric]["spreadOperands"]) - set(now[metric]["spreadOperands"])
    assert set(moves["glosses"]) == {"LIQUIDITY_POOL_ABOVE_TOUCHES", "LIQUIDITY_POOL_BELOW_TOUCHES"}
    for metric, gloss in moves["glosses"].items():
        assert "so the count is in practice the wick sweeps the pool has survived" in gloss["at187_1_0"]
        assert now[metric]["gloss"] == gloss["at187_1_0"] != gloss["at184_3_2"] == archived[metric]["gloss"]


def test_the_section_templates_were_re_read_and_hold_the_fourth_custom_one():
    from scripts.refresh_section_templates import refresh
    stored = _j("data/contract/templates/platform/_all.json")
    assert len(stored["templates"]) == 22
    assert [t["templateKey"] for t in stored["customTemplateSummaries"]] == [
        "momentum-composite", "volatility-trend", "venue-dislocation", "liquidity-pools"]
    assert stored["customTemplateSummaries"][-1]["columnCount"] == 8
    refreshed = stored["_refreshed"]
    assert (refreshed["contractVersion"], refreshed["at"]) == ("187.1.0", "2026-11-30T14:56Z")
    assert refreshed["moved"] == ["custom template added: liquidity-pools (8 columns)"]
    assert refreshed["previous"]["contractVersion"] == "168.3.0"
    served = _j("data/contract/vocabulary/20261130T1456Z/price.json")["templates"]
    again = refresh(stored, served, at="x", contract="x", how="x")
    assert again["templates"] == stored["templates"]
    assert again["customTemplateSummaries"] == stored["customTemplateSummaries"]
    assert again["_refreshed"]["moved"][0].startswith("nothing: the 22 platform templates and the 4 custom")
    # a platform template that moved is named and replaced
    moved = json.loads(json.dumps(served))
    moved[0]["columns"] = moved[0]["columns"][:1]
    changed = refresh(stored, moved, at="x", contract="x", how="x")
    assert changed["_refreshed"]["moved"] == [f"platform template changed: {moved[0]['sectionKey']}"]
    assert changed["templates"][0]["columns"] == moved[0]["columns"]
    levels = _j("data/contract/vocabulary/20261130T1456Z/levels.json")
    assert levels["code"] == "RESULT_TOO_LARGE" and levels["details"]["maximum"] == 150000


def test_the_shapes_the_two_metrics_opened_were_rendered_live():
    from omega.fanout import outputs_for
    sweep = _j("data/audit/coverage_sweep_2026-11-30.json")
    assert (sweep["contractVersion"], sweep["contractMoved"], sweep["complete"]) == ("187.1.0", False, True)
    # the build moved under the same contract between the capture (c265c2b1) and this sweep
    assert sweep["buildSha"] == sweep["buildShaAtEnd"] == "f46db585b70306888380c9686a2bc606900e376b" != BUILD
    assert (sweep["scope"], sweep["shapesTargeted"], sweep["shapesRequested"], sweep["headersMinted"]) == (
        "structural", 6, 6, 14)
    assert sweep["refusalCount"] == 0 and sweep["predictedButNotRenderedCount"] == 0
    minted = set(_j("data/contract/columns/_coverage_sweep_2026-11-30.json")["headers"])
    predicted = {o.header for name in AGES for tid in ("value", "trajectory", "efficiency")
                 for o in outputs_for(Column(metric=name, transformId=tid, timeframe=ANCHOR))}
    assert minted == predicted and {"poolAboveAge", "poolBelowAge_er", "poolAboveAge_t3"} <= minted
    # a knob off its default was not rendered, and is refused rather than spelled by analogy
    off = validate_column(Column(metric="LIQUIDITY_POOL_ABOVE_AGE", transformId="value", timeframe=ANCHOR, equalBars=4))
    assert [f.code for f in off] == ["KNOB_SPELLING_UNMEASURED"]


# --- the probe record -------------------------------------------------------------------------------------------------
def test_the_record_is_of_the_pinned_contract_and_the_draft_was_discarded():
    assert (RECORD["contractVersion"], RECORD["buildSha"]) == ("187.1.0", BUILD)
    assert len(RECORD["versionReads"]) == 5
    assert RECORD["calls"] == {"discard_strategy_draft": 1, "get_strategy_draft": 8, "get_strategy_market_hours": 1,
                               "list_strategy_drafts": 2, "preview_strategy_close_coverage": 59,
                               "preview_strategy_trade_levels": 13, "stage_strategy_draft": 131, "list_strategies": 1}
    discard = RECORD["discard"]
    assert discard["answer"] == {"discarded": True} and discard["readAfter"] == {"draft": None, "draftVersion": 0}
    assert discard["draftsAfter"] == discard["draftsBefore"] and discard["sameIdsAsBefore"] is True
    assert discard["oursListed"] is False and discard["draft8"] not in {d["id8"] for d in discard["draftsAfter"]}
    assert RECORD["readBack"]["committedRevision"] is None
    raw = (ROOT / A.ACTIVATION_PROBES).read_text(encoding="utf-8")
    assert not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", raw)     # no whole id
    assert "correlationId" not in raw and "@" not in raw
    script = (ROOT / "scripts/probe_stage_187.py").read_text(encoding="utf-8")
    allowed = set(re.findall(r'"([a-z_]+)"', script[script.index("ALLOWED = {"):script.index("AUTH = ")]))
    assert allowed == set(RECORD["calls"])
    assert not any(word in tool for tool in allowed for word in ("commit", "deploy", "agent", "archive", "fork"))


# --- activation: the 185.6.0 rules hold, and three more ---------------------------------------------------------------
def test_every_answer_of_the_185_6_0_record_is_the_same_at_187_1_0():
    assert RECORD["platformDefault"] == RECORD_185_6["platformDefault"] == A.PLATFORM_ACTIVATION
    assert RECORD["convictionEmitted"] == RECORD_185_6["convictionEmitted"]
    assert [h["case"] for h in RECORD["hand"]] == [h["case"] for h in RECORD_185_6["hand"]]
    for now, then in zip(RECORD["hand"], RECORD_185_6["hand"]):
        assert now["sent"] == then["sent"]
        errors = now["answer"]["errors"]
        said = errors[0]["message"] if errors else "no error (warnings: NO_ENTRY_CONDITION alone)"
        assert said == then["answer"], now["case"]
        assert len(errors) <= 1 and all(e["field"] == "activation" and e["details"] is None for e in errors)
    assert RECORD["matrix"] == RECORD_185_6["matrix"]
    for now, then in zip(RECORD["unions"], RECORD_185_6["unions"]):
        assert [e["message"] for e in now["answer"]["errors"]] == [e["message"] for e in then["answer"]["errors"]]
    for now, then in zip(RECORD["others"], RECORD_185_6["others"]):
        assert now["sent"] == then["sent"] and now["answer"]["errors"] == then["answer"]["errors"]
    assert A.conviction_emitted() == {tuple(k.split("|")): tuple(v) for k, v in RECORD["convictionEmitted"].items()}


STAGED = [(group, case) for group in ("hand", "negative", "everything", "others") for case in RECORD[group]]


@pytest.mark.parametrize("group,probe", STAGED, ids=lambda v: v if isinstance(v, str) else v["case"])
def test_every_staged_policy_replays(group, probe):
    findings = A.validate_activation(probe["sent"])
    said = [e["message"] for e in probe["answer"]["errors"]]
    if not said:
        assert findings == [], [str(f) for f in findings]
    else:
        assert any(said[0] in f.message for f in findings), [str(f) for f in findings]
        assert all(f.severity == "error" for f in findings)


def test_a_negative_hour_or_weekday_is_refused_gate_on_or_off():
    by = {p["case"]: p for p in RECORD["negative"]}
    assert by["n1 hour -1"]["answer"]["errors"][0]["message"] == "Window 1: an hour is a whole UTC hour from 0 to 23"
    assert by["n2 weekday -1"]["answer"]["errors"][0]["message"] == "Window 1: a weekday is a UTC weekday from 0 to 6"
    assert by["n3 hour -1 gate off"]["sent"]["schedule"]["enabled"] is False
    assert by["n3 hour -1 gate off"]["answer"]["errors"][0]["message"].startswith("Window 1: an hour")
    assert _codes(A.validate_activation(by["n1 hour -1"]["sent"])) == ["ACTIVATION_WINDOW_HOUR_RANGE"]
    assert _codes(A.validate_activation(by["n2 weekday -1"]["sent"])) == ["ACTIVATION_WINDOW_WEEKDAY_RANGE"]
    off = A.validate_activation(by["n3 hour -1 gate off"]["sent"])
    assert _codes(off) == ["ACTIVATION_WINDOW_HOUR_RANGE"] and "gate off" in off[0].message


def test_a_schedule_listing_every_hour_of_every_weekday_is_refused_while_its_gate_is_on():
    by = {p["case"].split()[0]: p for p in RECORD["everything"]}
    assert [e["message"] for e in by["e1"]["answer"]["errors"]] == [A.EVERYTHING_SENTENCE]
    assert [e["message"] for e in by["e3"]["answer"]["errors"]] == [A.EVERYTHING_SENTENCE]          # the union of two
    assert by["e2"]["answer"]["errors"] == [] and by["e4"]["answer"]["errors"] == []
    assert _codes(A.validate_activation(by["e1"]["sent"])) == ["ACTIVATION_SCHEDULE_LISTS_EVERYTHING"]
    assert _codes(A.validate_activation(by["e3"]["sent"])) == ["ACTIVATION_SCHEDULE_LISTS_EVERYTHING"]
    assert A.validate_activation(by["e2"]["sent"]) == [] and A.validate_activation(by["e4"]["sent"]) == []
    assert A.lists_everything(by["e3"]["sent"]["schedule"]) and not A.lists_everything(by["e4"]["sent"]["schedule"])
    # with an anchor too: it is the platform's refusal that is named, not the coverage rule
    assert _codes(A.validate_activation(by["e1"]["sent"], anchor="4h")) == ["ACTIVATION_SCHEDULE_LISTS_EVERYTHING"]


# --- which closes a schedule lets an agent decide ---------------------------------------------------------------------
COUNTED = [c for c in RECORD["coverage"] if "decidableCloses" in c["answer"]]
REFUSED = [c for c in RECORD["coverage"] if "refused" in c["answer"]]


@pytest.mark.parametrize("read", COUNTED, ids=lambda c: c["case"])
def test_decidable_closes_is_what_the_coverage_tool_answered(read):
    """Every measured answer, replayed for a read at the instant the tool counted from (windowEndAt less 168 hours)."""
    end = datetime.fromisoformat(read["answer"]["windowEndAt"].replace("Z", "+00:00"))
    got = A.decidable_closes(read["schedule"], read["strategyTimeframe"], end - timedelta(hours=168))
    assert got.decidable == read["answer"]["decidableCloses"], str(got)
    if read["strategyTimeframe"] != "3d":
        # a week is a whole cycle for every bar but 3d: the count without an instant is the tool's own
        assert A.decidable_closes(read["schedule"], read["strategyTimeframe"]).decidable == got.decidable


def test_the_coverage_reads_cover_what_the_description_leaves_open():
    assert len(COUNTED) == 50 and len(REFUSED) == 9
    by = {c["case"]: c["answer"].get("decidableCloses") for c in COUNTED}
    assert by["z 4h h13 d1"] == 0 and by["off 4h"] == 42 and by["gate off with a window"] == 42
    assert (by["4h h0,4 all days"], by["4h h4 all days"]) == (7, 0)          # a close needs the close before it
    assert (by["4h h20,0 d1"], by["4h h20,0 d0,1"]) == (0, 1)                 # the instant's own weekday
    assert by["4h two windows h0 d1 + h4 d1"] == 1                           # windows are a union
    assert (by["15m h13"], by["5m h13"], by["30m h13"], by["1h h13"]) == (21, 77, 7, 0)
    assert (by["2h h1,3 all days"], by["8h h4,12 all days"], by["1d h1-23 all days"]) == (0, 0, 0)   # from 00:00 UTC
    assert [by[f"1w all hours d{d}"] for d in range(7)] == [0, 1, 0, 0, 0, 0, 0]   # the weekly close: weekday 1
    assert (by["1w h0 all days"], by["1w h1-23 all days"]) == (1, 0)
    assert (by["weekends 1h"], by["weekends 4h"]) == (47, 11)                # "Its last close is Sunday 23:00"
    assert by["4h h13,14 d1,2 (a0)"] == 0                                    # the 185.6.0 record's own a0, on 4h
    said = {c["case"]: c["answer"]["refused"]["message"] for c in REFUSED}
    assert said["refusal hour 24"] == said["refusal hour -1"] == "Window 1: an hour is a whole UTC hour from 0 to 23"
    assert said["refusal weekday -1"] == "Window 1: a weekday is a UTC weekday from 0 to 6"
    assert said["refusal no window"] == "The schedule gate is on and holds no window"
    assert {said[k] for k in said if k.endswith(" all") or "halves" in k} == {A.EVERYTHING_SENTENCE}


@pytest.mark.parametrize("read", REFUSED, ids=lambda c: c["case"])
def test_what_the_coverage_tool_refuses_omega_refuses_with_the_same_sentence(read):
    findings = A.validate_activation(_policy(schedule=read["schedule"]), anchor=read["strategyTimeframe"])
    assert any(read["answer"]["refused"]["message"] in f.message for f in findings), [str(f) for f in findings]


def test_closes_fall_where_the_reads_put_them():
    monday = datetime.fromisoformat("2026-11-30T14:57:00+00:00")             # the read's day: a Monday
    assert monday.weekday() == 0
    four = A.closes_between("4h", monday, 24)
    assert [t.hour for t in four] == [16, 20, 0, 4, 8, 12] and len(A.closes_between("4h", monday)) == 42
    assert [t.isoformat()[:13] for t in A.closes_between("1w", monday)] == ["2026-12-07T00"]        # a Monday
    assert [t.isoformat()[:10] for t in A.closes_between("3d", monday)] == ["2026-12-03", "2026-12-06"]
    assert [len(A.closes_between(tf, monday)) for tf in ("1m", "1h", "1d")] == [10080, 168, 7]
    whole = {tf: A.decidable_closes({"enabled": False, "windows": []}, tf) for tf in A.TIMEFRAME_MINUTES}
    assert {tf: (c.closes, c.hours) for tf, c in whole.items()}["3d"] == (7, 504)       # every weekday once
    assert all(c.decidable == c.closes for c in whole.values()) and whole["1w"].closes == 1
    with pytest.raises(ValueError):
        A.decidable_closes({"enabled": True, "windows": []}, "6h")


def test_the_stage_accepts_a_schedule_that_decides_no_close_and_omega_refuses_it():
    zero = RECORD["zero"]
    assert zero["strategyTimeframe"] == "4h" and zero["schedule"] == _window([13], [1])
    assert zero["answer"]["errors"] == [] and zero["answer"]["warnings"] == ["NO_ENTRY_CONDITION"]    # staged clean
    assert zero["readBack"]["ACTIVATION"]["activation"]["schedule"]["windows"] == [{"days": [1], "hours": [13]}]
    assert zero["readBack"]["diagnostics"]["errors"] == []
    policy = _policy(schedule=zero["schedule"])
    assert A.validate_activation(policy) == []                               # no anchor: the stage's own verdict
    [finding] = A.validate_activation(policy, anchor="4h")
    assert (finding.severity, finding.code, finding.path) == (
        "error", "ACTIVATION_SCHEDULE_DECIDES_NOTHING", "activation.schedule.windows")
    assert A.COVERAGE_SENTENCE in finding.message and "0 of 42 4h closes in 168 hours" in finding.message
    assert "The stage accepts this schedule" in finding.message and A.ACTIVATION_PROBES in finding.message
    # the same windows decide closes of a shorter bar, and nothing is said while the gate is off
    assert A.validate_activation(policy, anchor="15m") == []
    assert A.decidable_closes(zero["schedule"], "15m").decidable == 3
    off = _policy(schedule={**zero["schedule"], "enabled": False})
    assert A.validate_activation(off, anchor="4h") == []
    # the 185.6.0 record's a0 (hours 13 and 14, weekdays 1 and 2): no error at the stage, nothing decided on 4h
    a0 = RECORD["hand"][0]["sent"]
    assert _codes(A.validate_activation(a0, anchor="4h")) == ["ACTIVATION_SCHEDULE_DECIDES_NOTHING"]
    assert A.validate_activation(a0, anchor="1h") == [] and A.decidable_closes(a0["schedule"], "1h").decidable == 2
    # an anchor the coverage tool does not count, or a schedule with its own error, draws no coverage finding
    assert A.validate_activation(policy, anchor="6h") == []
    broken = _policy(schedule=_window([13, 24], [1]))
    assert _codes(A.validate_activation(broken, anchor="4h")) == ["ACTIVATION_WINDOW_HOUR_RANGE"]


@pytest.mark.parametrize("anchor,hours,days,decided", [
    ("4h", [0, 4], [1], 1), ("4h", [20, 0], [1], 0), ("4h", [13], [0, 1, 2, 3, 4, 5, 6], 0),
    ("1h", [13], [1], 0), ("1h", [13, 14], [1], 1), ("15m", [13], [1], 3), ("1d", [0], [1], 0), ("1d", [0], [1, 2], 1),
    ("12h", [0], [0, 1, 2, 3, 4, 5, 6], 0), ("12h", [0, 12], [3], 1), ("8h", [16, 0], [5, 6], 1)])
def test_the_plan_judges_its_schedule_for_its_own_main_candle(anchor, hours, days, decided):
    policy = _policy(schedule=_window(hours, days))
    p = plan(replace(BASE, anchor=anchor, activation=policy))
    assert A.schedule_coverage(policy, anchor).decidable == decided
    codes = _codes(p.activation_findings())
    assert codes == ([] if decided else ["ACTIVATION_SCHEDULE_DECIDES_NOTHING"])
    assert p.axes()["ACTIVATION"] == {"activation": policy}                  # staged as written, never repaired
    note = [line for line in p.critique() if line.startswith("activation schedule:")]
    assert len(note) == 1 and f"decide {decided} of " in note[0] and A.KEEPS_ITS_HOURS_SENTENCE in note[0]
    assert any(line.startswith("activation error:") for line in p.critique()) == (not decided)


def test_a_plan_without_a_schedule_says_nothing_of_one():
    assert not any("schedule" in line for line in plan(BASE).critique())
    gate_off = plan(replace(BASE, activation=copy.deepcopy(A.PLATFORM_ACTIVATION)))
    assert gate_off.activation_findings() == []
    assert not any(line.startswith("activation schedule:") for line in gate_off.critique())
    assert A.schedule_coverage({"regime": {}}, "4h") is None and A.schedule_coverage(_policy(), "6h") is None


def test_the_market_hours_are_recorded_as_served_and_not_typed_into_omega():
    served = RECORD["marketHours"]["answer"]
    assert tuple(p["preset"] for p in served["presets"]) == A.MARKET_HOURS_PRESETS
    assert served["weekends"] == {"hours": list(range(24)), "days": [0, 6]}
    new_york = served["presets"][0]
    assert new_york["hours"] == list(range(14, 22)) and new_york["nextShift"]["hours"] == list(range(13, 21))
    assert new_york["nextShift"]["at"].startswith("2027-03-14")              # the window does not follow this
    source = (ROOT / "omega/activation.py").read_text(encoding="utf-8")
    assert "[14, 15, 16" not in source and "nextShift" in source            # names and the sentence, never the hours


# --- IDENTITY's lengths -----------------------------------------------------------------------------------------------
def test_the_stage_holds_identity_to_50_80_and_500_characters():
    by = {p["case"]: p["answer"] for p in RECORD["identity"]}
    assert by["name 50 tagline 80 description 500"]["errors"] == []
    assert by["name padded to 54 with spaces (50 trimmed)"]["errors"] == []
    for case, field in (("name 51", "name"), ("tagline 81", "tagline"), ("description 501", "description")):
        [error] = by[case]["errors"]
        assert (error["field"], error["details"]) == (field, None)
        assert error["message"] == P.IDENTITY_LIMITS[field][1], case         # the sentence omega quotes, exactly
        assert "draftVersion" in by[case]                                    # written: a draft error, not a refusal
    assert "–" in P.IDENTITY_LIMITS["name"][1]


def test_the_limits_are_judged_as_the_stage_judged_them():
    ok = {"name": "N" * 50, "tagline": "T" * 80, "description": "D" * 500}
    assert P.identity_limit_problems(ok) == []
    assert P.identity_limit_problems({**ok, "name": "  " + "N" * 50 + "  "}) == []         # counted trimmed
    assert [(f, n, limit) for f, n, limit, _ in P.identity_limit_problems(
        {"name": "N" * 51, "tagline": "T" * 81, "description": "D" * 501})] == [
        ("name", 51, 50), ("tagline", 81, 80), ("description", 501, 500)]
    assert [(f, n) for f, n, _, _ in P.identity_limit_problems({**ok, "name": "   "})] == [("name", 0)]
    assert P.identity_limit_problems({"name": 5}) == []                      # not a string: the schema walk's finding
    assert _codes(validate_thesis(BASE)) == []
    assert _codes(validate_thesis(replace(BASE, name="N" * 50, tagline="T" * 80, description="D" * 500))) == []
    long = validate_thesis(replace(BASE, name="N" * 51, tagline="T" * 81, description="D" * 501))
    assert [(f.severity, f.code, f.path) for f in long] == [
        ("error", "THESIS_NAME_TOO_LONG", "name"), ("error", "THESIS_TAGLINE_TOO_LONG", "tagline"),
        ("error", "THESIS_DESCRIPTION_TOO_LONG", "description")]
    for finding, field in zip(long, ("name", "tagline", "description")):
        assert P.IDENTITY_LIMITS[field][1] in finding.message and P.STAGE_LIMIT_PROBES in finding.message
    assert _codes(validate_thesis(replace(BASE, name="  "))) == ["THESIS_NAME_EMPTY"]
    walked = P.stage_limit_findings({"IDENTITY": {"name": "N" * 51, "tagline": "", "description": "D" * 501}})
    assert [(f.cls, f.path, f.verdict) for f in walked] == [
        ("BOUNDS", "axes.IDENTITY.name", "FAIL"), ("BOUNDS", "axes.IDENTITY.description", "FAIL")]
    assert P.stage_limit_findings(plan(BASE).axes()) == []
    assert P.stage_limit_findings({"REPORT": {"sections": []}}) == []        # no IDENTITY staged: nothing to judge


# --- the 256,000 bytes ------------------------------------------------------------------------------------------------
def _identity_of(description: str) -> dict:
    return {"IDENTITY": {"name": "OMEGA-TEST 187.1 probe", "description": description, "tagline": "probe"}}


def test_the_byte_limit_is_the_compact_utf8_json_of_the_axes_and_is_inclusive():
    at, over, wide, _ = RECORD["bytes"]
    assert at["sent"] == {"compactUtf8Bytes": 256000, "descriptionCharacters": 255919}
    assert "draftVersion" in at["answer"] and at["answer"]["errors"][0]["field"] == "description"     # written
    for case, size in ((over, 256001), (wide, 256201)):
        assert case["sent"]["compactUtf8Bytes"] == size
        assert case["answer"] == {"notWritten": {"code": "VALIDATION_ERROR", "message": P.STAGE_AXES_SENTENCE,
                                                 "details": {"field": "axes", "nextAct": "stage"}}}
    assert wide["sent"]["descriptionCharacters"] < 256000                    # bytes, not characters
    # the same bodies, rebuilt: omega counts what the stage counted
    assert P.axes_bytes(_identity_of("a" * 255919)) == 256000
    assert P.axes_bytes(_identity_of("a" * 255920)) == 256001
    assert P.axes_bytes(_identity_of("é" * 128060)) == 256201
    assert [f.path for f in P.stage_limit_findings(_identity_of("a" * 255919))] == ["axes.IDENTITY.description"]
    over_findings = P.stage_limit_findings(_identity_of("a" * 255920))
    assert [f.path for f in over_findings] == ["axes", "axes.IDENTITY.description"]
    assert P.STAGE_AXES_SENTENCE in over_findings[0].detail and "256001 UTF-8 bytes" in over_findings[0].detail
    assert [f.path for f in P.stage_limit_findings(_identity_of("é" * 128060))][0] == "axes"


def test_a_thesis_whose_axes_would_not_fit_one_stage_is_an_error(monkeypatch):
    import omega.authoring as authoring
    size = P.axes_bytes(plan(BASE).axes())
    assert size < 256_000 and "THESIS_STAGE_TOO_LARGE" not in _codes(validate_thesis(BASE))
    monkeypatch.setattr(authoring, "STAGE_AXES_MAX_BYTES", size - 1)
    [finding] = [f for f in validate_thesis(BASE) if f.code == "THESIS_STAGE_TOO_LARGE"]
    assert finding.severity == "error" and f"{size} UTF-8 bytes" in finding.message
    assert P.STAGE_AXES_SENTENCE in finding.message
    monkeypatch.setattr(authoring, "STAGE_AXES_MAX_BYTES", size)             # inclusive
    assert "THESIS_STAGE_TOO_LARGE" not in _codes(validate_thesis(BASE))
    # a thesis that cannot be planned is reported by its own findings, not by this one
    assert authoring.stage_size_findings(replace(BASE, exits=("NOPE",))) == []


def test_the_preflight_run_fails_a_body_over_a_limit(tmp_path, capsys):
    import scripts.preflight as cli
    capture = tmp_path / "capture.json"
    capture.write_text(json.dumps({"capturedAt": "2026-11-30T14:56:03Z", "how": "test", "request": None,
                                   "response": S187_1}), encoding="utf-8")

    def run(axes, name):
        body = tmp_path / f"{name}.json"
        body.write_text(json.dumps({"draftVersion": 0, "axes": axes}), encoding="utf-8")
        return cli.main(["run", str(body), "--schema", str(capture), "--out", str(tmp_path / f"{name}.receipt.json"),
                         "--now", "2026-11-30T15:00:00Z"])

    axes = plan(BASE).axes()
    assert run(axes, "ok") == 0
    capsys.readouterr()
    long = copy.deepcopy(axes)
    long["IDENTITY"]["name"] = "N" * 51
    assert run(long, "long") == 1
    out = capsys.readouterr().out
    assert "BOUNDS" in out and "axes.IDENTITY.name" in out and "PREFLIGHT FAIL" in out


# --- minRiskRewardRatio -----------------------------------------------------------------------------------------------
def test_the_risk_reward_band_is_half_to_five_as_the_stage_answered():
    assert CATALOG_BOUNDS["minRiskRewardRatio"] == (0.5, 5)
    seen = {}
    for probe in RECORD["riskReward"]:
        value, errors = probe["minRiskRewardRatio"], probe["answer"]["errors"]
        seen[value] = [e["message"] for e in errors]
        mine = [f for f in validate_execution({"minRiskRewardRatio": value})
                if f.code == "EXECUTION_OUTSIDE_CATALOG_BOUND"]
        assert bool(mine) == bool(errors), value
        if errors:
            assert (errors[0]["field"], errors[0]["details"]) == ("minRiskRewardRatio", None)
            assert mine[0].severity == "error" and errors[0]["message"] in mine[0].message, value
    assert {v for v, said in seen.items() if not said} == {0.5, 1.5, 3, 3.25, 5}
    assert seen[0.25] == ["minRiskRewardRatio (0.25) must be >= 0.5"]
    assert seen[10] == ["minRiskRewardRatio (10) must be <= 5"]
    assert seen[0] == ["minRiskRewardRatio (0) must be >= 0.5"] and seen[-0.25][0].endswith("must be >= 0.5")
    # 3.25 was an error until v0.22.0 (the 2026-08-28 edge of 3, measured on the retired compile tool)
    assert _codes(validate_thesis(replace(BASE, execution={"minRiskRewardRatio": 3.25}))) == []
    assert "EXECUTION_OUTSIDE_CATALOG_BOUND" in _codes(validate_thesis(replace(BASE, execution={
        "minRiskRewardRatio": 5.25})))
    assert vocabulary()["execution"]["catalogBounds"]["minRiskRewardRatio"] == (0.5, 5)


# --- the main candles -------------------------------------------------------------------------------------------------
def test_the_stage_authors_nine_main_candles_and_refuses_four():
    staged = {a["timeframe"]: a for a in RECORD["anchors"]}
    assert set(staged) == set(A.TIMEFRAME_MINUTES)                           # all thirteen of the schema's enum
    accepted = [tf for tf in A.TIMEFRAME_MINUTES if not staged[tf]["answer"]["errors"]]
    assert accepted == NINE == list(AUTHORABLE_ANCHORS) == list(get_args(ANCHOR_TIMEFRAMES))
    assert {tf for tf in staged if tf not in accepted} == set(REFUSED_ANCHORS) == {"1m", "3m", "3d", "1w"}
    for tf in REFUSED_ANCHORS:
        [error] = staged[tf]["answer"]["errors"]
        assert error["message"] == f"Timeframe '{tf}' is not authorable as a main candle."
        assert error["details"]["authoringCode"] == "REPORT_TIMEFRAME_NOT_AUTHORABLE"
        assert error["details"]["allowedDomain"] == {"kind": "enum", "values": NINE}
    shared = _j("data/contract/vocabulary/_shared.json")
    assert shared["timeframes"] == NINE
    schema = S187_1["stage_strategy_draft"]["inputSchema"]["properties"]["axes"]["properties"]["TIMEFRAME_PROFILE"]
    assert schema["properties"]["timeframe"]["enum"] == list(A.TIMEFRAME_MINUTES)       # thirteen: it overstates


def test_the_rungs_are_the_measured_and_the_served_ones():
    staged = {a["timeframe"]: a for a in RECORD["anchors"]}
    for tf in NINE:
        preview = staged[tf]["tradeLevelPreview"]
        assert preview["timeframe"] == [tf] and preview["regimeTimeframe"] == [REGIME_TF_FOR_ANCHOR[tf]], tf
        assert preview["stage"] == ["OK"]
    assert REGIME_TF_FOR_ANCHOR == {"5m": "15m", "15m": "1h", "30m": "2h", "1h": "4h", "2h": "8h", "4h": "12h",
                                    "8h": "1d", "12h": "1w", "1d": "1w"}
    shared = _j("data/contract/vocabulary/_shared.json")
    refs = {r["rel"]: r["resolvedByAnchor"] for r in shared["timeframeRefs"]}
    rules = _j("data/derived/composition_rules.json")["timeframeResolution"]
    assert rules["anchors"] == NINE and rules["rel"] == refs               # copied from the served block
    c = load()
    assert [c.resolve_timeframe("lower", a) for a in NINE] == ["1m", "5m", "15m", "30m", "1h", "2h", "4h", "8h", "12h"]
    assert (rules["_refreshed"]["previous"]["lower"]["1h"], rules["_refreshed"]["previous"]["lower"]["4h"]) == (
        "15m", "1h")                                                         # the stale rungs this pass replaced
    # the catalogue read: cadence and both rungs for the two candles a listed strategy has
    rows = {(r["timeframe"], r["cadence"], r["regimeTimeframe"], r["lowerTimeframe"]) for r in RECORD["catalogue"]}
    assert rows == {("1h", "INTRADAY", "4h", "30m"), ("4h", "SWING", "12h", "2h")}
    for tf, cadence, regime, lower in rows:
        assert (CADENCE_FOR_ANCHOR[tf], REGIME_TF_FOR_ANCHOR[tf], c.resolve_timeframe("lower", tf)) == (
            cadence, regime, lower)
    assert set(CADENCE_FOR_ANCHOR) == set(MODELLED_ANCHORS) == {"5m", "15m", "1h", "4h"}


@pytest.mark.parametrize("anchor", NINE)
def test_a_thesis_plans_on_every_authorable_main_candle(anchor):
    thesis = replace(BASE, anchor=anchor)
    p = plan(thesis)
    axes = p.axes()
    assert axes["TIMEFRAME_PROFILE"] == {"timeframe": anchor}
    assert [f for f in p.condition_findings() if f.severity == "error"] == [] and p.validation().errors == []
    doc = stage_schema()
    schemas, root = P.resolve_axes(doc)
    assert [f for f in P.diff_axes(axes, schemas, root, roster=P.read_roster(doc)) if f.verdict == "FAIL"] == []
    findings = validate_thesis(thesis)
    if anchor in MODELLED_ANCHORS:
        assert findings == []
    else:
        assert [(f.severity, f.code) for f in findings] == [("warning", "THESIS_ANCHOR_MODEL_UNMEASURED")]
        assert vocabulary()["anchors"][anchor] == {"cadence": None, "regimeTimeframe": REGIME_TF_FOR_ANCHOR[anchor],
                                                   "modelled": False}


@pytest.mark.parametrize("anchor", ["1m", "3m", "3d", "1w", "6h"])
def test_a_main_candle_the_stage_refuses_is_an_error(anchor):
    [finding] = [f for f in validate_thesis(replace(BASE, anchor=anchor)) if f.path == "anchor"]
    assert (finding.severity, finding.code) == ("error", "THESIS_UNMEASURED_ANCHOR")
    if anchor in REFUSED_ANCHORS:
        assert f"Timeframe '{anchor}' is not authorable as a main candle." in finding.message
    else:
        assert "not a timeframe the stage schema lists" in finding.message


# --- the words --------------------------------------------------------------------------------------------------------
def test_no_text_tells_a_session_to_call_a_tool_the_platform_does_not_serve():
    retired = ("upsert_radar_deployment", "rebind_intelligence_agent")
    listed = set(S187_1) | set(SIDE["tools"])
    assert not listed & set(retired)
    registry = (ROOT / "omega/registry.py").read_text(encoding="utf-8")
    for name in retired:
        assert f"`{name}`, which this list" in registry                     # named as retired, not as the step
    assert "stage_radar_deployment_draft" in registry and "STRATEGY_BINDING" in registry
    doc = (ROOT / "docs/20-the-authoring-procedure.md").read_text(encoding="utf-8")
    assert "Section 5's three live steps are HISTORY" in doc and "> **HISTORY (marked 2026-11-30).**" in doc
    assert doc.index("> **HISTORY (marked 2026-11-30).**") < doc.index("- **Compile dry-run**")
    assert "One of the nine main candles the platform authors" in doc
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "## Where it stands (2026-11-30, contract 187.1.0, OMEGA v0.22.0)" in readme
    assert "## Where it stood (2026-10-12, contract 108)" in readme
    assert "588 metrics across 14 families" in (ROOT / "docs/01-metric-layer.md").read_text(encoding="utf-8")
    assert "contract 187.1.0" in (ROOT / "docs/02-transform-layer.md").read_text(encoding="utf-8")


def test_the_plan_record_exists_and_has_an_open_section():
    text = (ROOT / MANIFEST["writeSurface"]["plan"]).read_text(encoding="utf-8")
    assert text.startswith("# OMEGA v0.22.0 at contract 187.1.0") and "\n## Open\n" in text
    assert "probes_187_1_2026-11-30.json" in text and "c265c2b1" in text
