"""Contract 186.0.0 (OMEGA v0.20.0): the activation policy is live.

One sentence of `stage_strategy_draft`'s description moved against the 185.6.0 capture and nothing else in the six
draft tools or the ten other authoring tools: a committed activation policy is no longer stored only - "Radar
deployments and Trade Arena matches follow the policy; Market Grid deployments still carry their own regime and time
rules". No schema moved, so OMEGA stages and judges as at 185.6.0 (tests/test_contract_185_6.py); what moved in OMEGA
is the pin and the wording. No draft was staged and no probe run for this contract.

2026-11-30, contract 187.0.0 (OMEGA v0.21.0): the pinned capture is the 187.0.0 one (tests/test_contract_187.py); this
file stays the record of 186.0.0 and reads its own capture by path."""
import json
from dataclasses import replace
from pathlib import Path

from omega.activation import ACTIVATION_PROBES_185_6 as ACTIVATION_PROBES, PLATFORM_ACTIVATION, served
from omega.contract import stage_schema
from omega.generate import AXES, PRESETS, plan
from tests.manifest_chain import surface, versions

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data/contract/stage_strategy_draft"
TOOLS = ("stage_strategy_draft", "get_strategy_draft", "commit_strategy_draft", "list_strategy_drafts",
         "preview_strategy_report", "get_strategy")
OLD_SENTENCE = ("The policy is stored and not yet read by a deployment: deployments carry their own regime and time "
                "rules until their game type is switched over")
NEW_SENTENCE = ("Radar deployments and Trade Arena matches follow the policy; Market Grid deployments still carry "
                "their own regime and time rules")


def _j(name: str) -> dict:
    return json.loads((DIR / name).read_text(encoding="utf-8"))


S185_6 = _j("schema_20261129T053712Z.json")
S186 = _j("schema_20261130T035112Z.json")


def test_the_pinned_capture_is_186_0_0():
    # pinned until contract 187.0.0 the same day; 187 moved no schema, so the pinned stage schemas equal this one's
    doc = S186
    for part in ("inputSchema", "outputSchema"):
        assert stage_schema()["stage_strategy_draft"][part] == doc["stage_strategy_draft"][part]
    assert (doc["contractVersion"], doc["buildSha"]) == ("186.0.0", "05dfa0aa98a3e766ce46bd18bba1a5511e929604")
    assert doc["surfaceHash"] == "53880539155adab42f602123f6f423bb8f0754f62ace57a081973a07c1434cce"
    assert doc["observedAt"] == "2026-11-30T03:03:18Z" and doc["_absent"] == []
    assert served()
    axes = doc["stage_strategy_draft"]["inputSchema"]["properties"]["axes"]
    assert set(axes["properties"]) == set(AXES) and len(AXES) == 9 and "required" not in axes


def test_one_sentence_of_the_stage_description_is_all_that_moved_against_185_6_0():
    for tool in TOOLS:
        for part in ("inputSchema", "outputSchema"):
            assert S186[tool][part] == S185_6[tool][part], f"{tool}.{part} moved"
    assert [t for t in TOOLS if S186[t]["description"] != S185_6[t]["description"]] == ["stage_strategy_draft"]
    old, new = S185_6["stage_strategy_draft"]["description"], S186["stage_strategy_draft"]["description"]
    assert OLD_SENTENCE in old and NEW_SENTENCE not in old
    assert NEW_SENTENCE in new and OLD_SENTENCE not in new and "not yet read by a deployment" not in new
    assert old.replace(OLD_SENTENCE, NEW_SENTENCE) == new                         # that sentence and nothing else
    assert "both off means always on" in new


def test_the_ten_other_authoring_tools_did_not_move():
    old, new = _j("authoring_tools_20261129T053712Z.json"), _j("authoring_tools_20261130T035112Z.json")
    assert (new["contractVersion"], new["buildSha"]) == (S186["contractVersion"], S186["buildSha"])
    assert new["beside"] == "schema_20261130T035112Z.json" and new["_absent"] == []
    assert len(new["tools"]) == 10 and set(new["tools"]) == set(old["tools"])
    assert new["tools"] == old["tools"]


def test_the_manager_row_agrees_on_all_six_tools():
    agrees = S186["managerRowAgrees"]
    assert set(agrees) == set(TOOLS)
    for tool in TOOLS:
        assert agrees[tool] == {"description": True, "inputSchema": True, "outputSchema": True}


def test_the_manifest_names_186_0_0_over_185_6_0_and_the_extraction_stays_184_3_2():
    manifest = json.loads((ROOT / "data/contract/_manifest.json").read_text(encoding="utf-8"))
    ws = manifest["writeSurface"]
    assert versions(ws)[:5] == ["187.1.0", "187.0.0", "186.0.0", "185.6.0", "185.2.0"]
    ws = surface("186.0.0", manifest)                                             # one level down since 187.0.0, two since 187.1.0
    assert (ws["servedContractVersion"], ws["buildSha"], ws["notedAt"]) == (
        "186.0.0", "05dfa0aa98a3e766ce46bd18bba1a5511e929604", "2026-11-30")
    assert ws["schema"] == "data/contract/stage_strategy_draft/schema_20261130T035112Z.json"
    assert ws["authoringTools"]["schema"] == "data/contract/stage_strategy_draft/authoring_tools_20261130T035112Z.json"
    assert (ROOT / ws["plan"]).is_file() and NEW_SENTENCE in ws["_what"]
    below = ws["supersedes"]
    assert below is surface("185.6.0", manifest) and below["buildSha"].startswith("105cd991")
    assert below["schema"] == "data/contract/stage_strategy_draft/schema_20261129T053712Z.json"
    # no metric re-extraction in that pass: the extraction stayed 184.3.2 until the 187.1.0 one (2026-11-30)
    from tests.manifest_chain import versions as _versions
    assert _versions(manifest)[:2] == ["187.1.0", "184.3.2"]
    # 0.20.0 until contract 187.0.0 the same day (0.21.0, tests/test_contract_187.py)


def test_the_activation_note_names_who_follows_the_policy():
    p = plan(replace(PRESETS["trend-continuation"], activation=PLATFORM_ACTIVATION))
    assert p.axes()["ACTIVATION"] == {"activation": PLATFORM_ACTIVATION}          # staged as at 185.6.0
    notes = [line for line in p.critique() if line.startswith("activation: the thesis's own policy")]
    assert len(notes) == 1
    note = notes[0]
    # the 186.0.0 note ("Radar deployments and Trade Arena matches follow it ...; Market Grid deployments carry their
    # own rules") was replaced at 187.0.0: every deployment kind follows the policy (tests/test_contract_187.py)
    assert "Radar deployments, Trade Arena matches and Market Grid deployments all follow it once committed" in note
    assert "stored" not in note and "no deployment reads it" not in note
    # a thesis naming no policy stages no axis and says nothing of it - unchanged
    bare = plan(PRESETS["trend-continuation"])
    assert "ACTIVATION" not in bare.axes() and not any(line.startswith("activation") for line in bare.critique())


def test_the_activation_rules_are_the_185_6_0_measurement_not_re_measured():
    record = json.loads((ROOT / ACTIVATION_PROBES).read_text(encoding="utf-8"))
    assert ACTIVATION_PROBES == "data/audit/activation_185_6_2026-11-29.json"
    assert (record["contractVersion"], record["buildSha"]) == (S185_6["contractVersion"], S185_6["buildSha"])
    # what makes carrying them forward sound: the axis the rules were measured on is served unchanged
    for doc in (S185_6, S186):
        assert "ACTIVATION" in doc["stage_strategy_draft"]["inputSchema"]["properties"]["axes"]["properties"]
    assert (S186["stage_strategy_draft"]["inputSchema"] == S185_6["stage_strategy_draft"]["inputSchema"])
