"""scripts/compare_vocabulary.py: a stored surface whose enums equal the extraction compares identical; one that
adds, drops or omits an enum is caught. The surfaces here are built from the repo's own extraction, so the test
needs no fixture of the platform's schema.

Contract 108 (2026-10-11): the SIGNAL_RULES axis is gone, so the `signals` kind is retired - two enums are compared,
metrics and sectionKeys."""
from __future__ import annotations

import json

import pytest

from scripts.compare_vocabulary import compare, first_enum, live_enums, main, stored_enums


def _surface(metrics, sections, *, drop_tool: str | None = None, envelope: bool = False) -> dict:
    """At contract 108 the sectionKey enum lives on stage_strategy_draft's REPORT axis; there is no SIGNAL_RULES
    axis (README "Contract history - v108"). Since v111 (110.13.0) `axes` is a top-level argument; `envelope` builds
    the pre-v111 shape, `{request: {axes}}`."""
    axes = {
        "REPORT": {"type": "object", "properties": {"sections": {"type": "array", "items": {"anyOf": [
            {"type": "object", "properties": {"kind": {"const": "platform"},
                                              "sectionKey": {"type": "string", "enum": sorted(sections)}}}]}}}},
    }
    tools = [
        {"name": "get_metric_construction_hints",
         "inputSchema": {"type": "object", "properties": {"metric": {"type": "string", "enum": sorted(metrics)}}}},
        {"name": "stage_strategy_draft",
         "inputSchema": {"type": "object", "properties": {"axes": {"type": "object", "properties": axes}}}},
    ]
    if envelope:
        tools[1]["inputSchema"] = {"type": "object", "properties": {"request": tools[1]["inputSchema"]}}
    return {"contractVersion": "0.0.0", "buildSha": "test", "observedAt": "2026-10-11T00:00:00Z",
            "tools": [t for t in tools if t["name"] != drop_tool]}


def test_first_enum_finds_a_nested_property_and_ignores_enumless_ones():
    schema = {"properties": {"a": {"properties": {"sectionKey": {"type": "string"}}},
                             "b": {"items": [{"properties": {"sectionKey": {"enum": ["X", "Y"]}}}]}}}
    assert first_enum(schema, "sectionKey") == ["X", "Y"]
    assert first_enum(schema, "absent") is None


def test_the_extraction_against_itself_is_identical_and_not_empty():
    stored = stored_enums()
    assert set(stored) == {"metrics", "sectionKeys"}          # `signals` retired at contract 108
    assert all(stored[k] for k in stored), "an empty stored enum would make every comparison vacuous"
    results = compare(live_enums(_surface(stored["metrics"], stored["sectionKeys"])), stored)
    assert set(results) == {"metrics", "sectionKeys"}
    for name, r in results.items():
        assert r["live"] == r["stored"] > 0, name
        assert r["liveNotStored"] == [] and r["storedNotLive"] == [], name


def test_a_pre_v111_surface_with_the_request_envelope_still_compares():
    """A surface stored before 110.13.0 wraps the stage's arguments in `request`; it reads the same enums."""
    stored = stored_enums()
    flat = live_enums(_surface(stored["metrics"], stored["sectionKeys"]))
    assert live_enums(_surface(stored["metrics"], stored["sectionKeys"], envelope=True)) == flat


def test_an_added_and_a_dropped_value_are_named_on_the_right_side():
    stored = stored_enums()
    dropped = sorted(stored["metrics"])[0]
    metrics = (stored["metrics"] - {dropped}) | {"NOT_A_REAL_METRIC"}
    results = compare(live_enums(_surface(metrics, stored["sectionKeys"])), stored)
    assert results["metrics"]["liveNotStored"] == ["NOT_A_REAL_METRIC"]
    assert results["metrics"]["storedNotLive"] == [dropped]
    assert results["sectionKeys"]["liveNotStored"] == results["sectionKeys"]["storedNotLive"] == []


def test_a_missing_tool_or_enum_refuses_rather_than_reporting_everything_removed():
    stored = stored_enums()
    with pytest.raises(KeyError, match="stage_strategy_draft"):
        live_enums(_surface(stored["metrics"], stored["sectionKeys"], drop_tool="stage_strategy_draft"))
    with pytest.raises(ValueError, match="sectionKeys"):
        live_enums(_surface(stored["metrics"], set()))


def test_main_exits_0_when_identical_and_1_when_an_enum_moved(tmp_path, capsys):
    stored = stored_enums()
    same, moved = tmp_path / "same.json", tmp_path / "moved.json"
    same.write_text(json.dumps(_surface(stored["metrics"], stored["sectionKeys"])), encoding="utf-8")
    moved.write_text(json.dumps(_surface(stored["metrics"], stored["sectionKeys"] | {"newSection"})),
                     encoding="utf-8")
    assert main([str(same)]) == 0
    assert json.loads(capsys.readouterr().out)["results"]["sectionKeys"]["liveNotStored"] == []
    assert main([str(moved)]) == 1
    printed = json.loads(capsys.readouterr().out)
    assert printed["results"]["sectionKeys"]["liveNotStored"] == ["newSection"]
    # 171.0.0 (2026-11-12, schema_20261112T093211Z); 169.4.0 was schema_20261112T070510Z, 168.3.0 schema_20261111T213257Z,
    # 161.0.0 schema_20261109T162100Z,
    # 149.1.0 schema_20261105T181932Z
    # 180.4.0 since 2026-11-19 (schema_20261119T202415Z); 182.3.2 since 2026-11-20 (schema_20261120T142253Z);
    # 184.3.2 since 2026-11-22; 185.2.0 since 2026-11-27 (schema_20261127T002954Z); 185.6.0 since 2026-11-29
    # (schema_20261129T053712Z); 186.0.0 since 2026-11-30 (schema_20261130T035112Z); 187.0.0 since 2026-11-30 (06:34Z); 187.1.0 since 2026-11-30 (14:56Z)
    assert printed["storedStageCapture"] == "data/contract/stage_strategy_draft/schema_20261130T145603Z.json"


def test_the_stored_enums_are_read_off_the_saved_108_stage_schema():
    """25 platform sections on the REPORT axis of the saved 108.0.0 capture, as on the 91.0.0 one; 24 on the 135.2.0
    and 144.0.0 captures (v134 retired includeMtfConfluence); 22 on the 146.0.0 capture (the newest): contract 146.0.0
    retired includeMarketBreadth and includeReferencePairs (2026-11-01, undocumented in the README)."""
    from omega.contract import stage_schema
    from omega.preflight import resolve_axes
    stored = stored_enums()
    axes, _ = resolve_axes(stage_schema())
    assert len(stored["sectionKeys"]) == 22 and not {"includeMtfConfluence", "includeMarketBreadth",
                                                   "includeReferencePairs"} & stored["sectionKeys"]
    assert stored["sectionKeys"] == set(first_enum(axes["REPORT"], "sectionKey"))
    assert "SIGNAL_RULES" not in axes


def test_the_saved_108_surface_compares_identical_on_the_stage_enum():
    """The stage tool entry exactly as saved, in a surface: no hand-built schema."""
    from omega.contract import stage_schema
    stored = stored_enums()
    surface = _surface(stored["metrics"], stored["sectionKeys"])
    surface["tools"][1] = {"name": "stage_strategy_draft", **stage_schema()["stage_strategy_draft"]}
    results = compare(live_enums(surface), stored)
    assert results["sectionKeys"]["liveNotStored"] == results["sectionKeys"]["storedNotLive"] == []


def test_a_91_surface_still_compares_its_two_enums():
    """A stage tool that still carries SIGNAL_RULES (a pre-108 surface) is read the same way: the axis is ignored."""
    import json as _json
    from pathlib import Path
    old = _json.loads((Path(__file__).resolve().parents[1] / "data/contract/stage_strategy_draft/"
                       "schema_20261005T194629Z.json").read_text(encoding="utf-8"))
    stored = stored_enums()
    surface = _surface(stored["metrics"], stored["sectionKeys"])
    surface["tools"][1] = {"name": "stage_strategy_draft", **old["stage_strategy_draft"]}
    assert set(compare(live_enums(surface), stored)) == {"metrics", "sectionKeys"}


def _surface_137_2(metrics, sections) -> dict:
    """The hints tool as served since contract v137.2, read off the battlegrid-manager watch's stored 144.2.0 surface
    (build 2012d43d, observed 2026-10-30T15:28:39Z): `properties.metric` is `{"$ref": "#/$defs/metricKey"}` with the
    description "Canonical metric key returned by list_strategy_vocabulary.", and the enum sits once under
    `$defs.metricKey` (302 there). Until v137.1 the enum was inline on the property (`_surface`)."""
    surface = _surface(metrics, sections)
    surface["tools"][0]["inputSchema"] = {
        "type": "object",
        "properties": {"metric": {"description": "Canonical metric key returned by list_strategy_vocabulary.",
                                  "$ref": "#/$defs/metricKey"}},
        "required": ["metric"], "additionalProperties": False,
        "$defs": {"metricKey": {"type": "string", "enum": sorted(metrics)}}}
    return surface


def test_a_137_2_surface_names_the_metric_enum_once_under_defs_and_is_read_through_the_ref():
    """Before this read the 144.2.0 surface was `SURFACE_UNREAD` to the manager ("no enum found on the surface for:
    metrics", `manager strategy status` on 2026-10-30): the pointer is followed where the property is looked up."""
    stored = stored_enums()
    surface = _surface_137_2(stored["metrics"], stored["sectionKeys"])
    assert first_enum(surface["tools"][0]["inputSchema"], "metric") == sorted(stored["metrics"])
    results = compare(live_enums(surface), stored)
    assert results["metrics"]["liveNotStored"] == results["metrics"]["storedNotLive"] == []
    assert results["sectionKeys"]["liveNotStored"] == results["sectionKeys"]["storedNotLive"] == []


def test_a_pointer_that_resolves_to_nothing_leaves_the_enum_unread():
    """A `$ref` the schema does not define is not an empty enum: the surface stays unreadable (`live_enums` raises),
    never "every stored metric removed"."""
    stored = stored_enums()
    surface = _surface_137_2(stored["metrics"], stored["sectionKeys"])
    surface["tools"][0]["inputSchema"]["properties"]["metric"]["$ref"] = "#/$defs/metricKeys"
    assert first_enum(surface["tools"][0]["inputSchema"], "metric") is None
    with pytest.raises(ValueError, match="metrics"):
        live_enums(surface)


def test_the_saved_144_stage_schema_reads_through_its_recursive_defs_without_looping():
    """The 144.0.0 stage capture carries `$defs` with `metricKey` and `conditionNode`, which refers to itself. The
    pointer is resolved only at the property looked up, never while walking, so the self-reference cannot recurse;
    the REPORT axis's column `metric` reads the 302-key enum through it when the schema it came from is the root."""
    from omega.contract import stage_schema
    stage = stage_schema()["stage_strategy_draft"]
    assert {"metricKey", "conditionNode"} <= set(stage["inputSchema"]["$defs"])
    stored = stored_enums()
    surface = _surface_137_2(stored["metrics"], stored["sectionKeys"])
    surface["tools"][1] = {"name": "stage_strategy_draft", **stage}
    live = live_enums(surface)
    assert live["sectionKeys"] == stored["sectionKeys"] and live["metrics"] == stored["metrics"]
    from omega.preflight import resolve_axes
    axes, _ = resolve_axes(stage)
    assert first_enum(axes["REPORT"], "metric") is None                       # the axis alone holds no `$defs`
    # 2026-11-11, contract 168.3.0: the pinned capture's `$defs/metricKey` is a pattern, so the pointer resolves to a
    # node with no enum and the read is None (to 161 it read the whole roster through the ref). The same walk over
    # the 161.0.0 capture, which the manifest keeps as history, still reads its 534 keys.
    assert first_enum(axes["REPORT"], "metric", root=stage["inputSchema"]) is None
    assert "enum" not in stage["inputSchema"]["$defs"]["metricKey"]
    from omega.contract import ROOT
    old = json.loads((ROOT / "data/contract/stage_strategy_draft/schema_20261109T162100Z.json")
                     .read_text(encoding="utf-8"))["stage_strategy_draft"]
    old_axes, _ = resolve_axes(old)
    assert len(first_enum(old_axes["REPORT"], "metric", root=old["inputSchema"])) == 534


# --- contract 168 (2026-11-11): the roster left the input schemas ---------------------------------------------------

# get_metric_construction_hints' inputSchema as the battlegrid-manager watch stored it at 168.3.0 (build af8b2c96),
# verbatim: the metric is a pattern, no enum
HINT_INPUT_168 = {"type": "object", "properties": {"metric": {"$ref": "#/$defs/metricKey"}}, "required": ["metric"],
                  "additionalProperties": False,
                  "$defs": {"metricKey": {"type": "string", "minLength": 1, "maxLength": 64,
                                          "pattern": "^[A-Z][A-Z0-9_]*$",
                                          "description": "A metric key list_strategy_vocabulary serves; search it with "
                                                         "`query`."}}}


def _surface_168(*, with_read_schema: bool) -> dict:
    """The pinned 168.3.0 capture as a surface: its stage and get_strategy tools, plus the hint tool's stored input.
    `with_read_schema` False drops the output schemas - what the manager's `surface_tools` row holds."""
    from omega.contract import stage_schema
    doc = stage_schema()
    tools = [{"name": "get_metric_construction_hints", "inputSchema": HINT_INPUT_168}]
    for name in ("stage_strategy_draft", "get_strategy"):
        tool = {"name": name, "inputSchema": doc[name]["inputSchema"]}
        if with_read_schema:
            tool["outputSchema"] = doc[name]["outputSchema"]
        tools.append(tool)
    return {"contractVersion": doc["contractVersion"], "buildSha": doc["buildSha"], "observedAt": doc["observedAt"],
            "tools": tools}


def test_a_168_surface_reads_the_roster_from_the_read_schema_and_compares_identical():
    from scripts.compare_vocabulary import read_roster, stored_unmeasured
    surface = _surface_168(with_read_schema=True)
    assert first_enum(HINT_INPUT_168, "metric") is None          # the input names a pattern: no enum to read
    roster = read_roster({t["name"]: t for t in surface["tools"]})
    assert len(roster) == 588      # 581 until the 180.4.0 capture (2026-11-19); 586 until 185.2.0 (2026-11-27)
    results = compare(live_enums(surface), stored_enums(), stored_unmeasured())
    # 185.2.0: the two keys 185 added are stored by name (_unmeasured_108.json), so they are not missing
    assert results["metrics"] == {"live": 588, "stored": 588, "liveNotStored": [], "storedNotLive": [],
                                  "storedUnmeasured": []}    # 2026-11-30, 187.1.0: the two are corpus records
    assert results["sectionKeys"]["liveNotStored"] == [] and results["sectionKeys"]["storedNotLive"] == []
    assert results["sectionKeys"]["live"] == results["sectionKeys"]["stored"] == 22


def test_a_168_surface_without_the_read_schema_is_unreadable_not_empty():
    # the manager's `surface_tools` row: inputs only. Comparing an absent roster would report all 581 as removed.
    with pytest.raises(ValueError, match="metrics.*get_strategy's outputSchema"):
        live_enums(_surface_168(with_read_schema=False))
