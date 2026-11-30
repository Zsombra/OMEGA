"""Contract 187.0.0 (OMEGA v0.21.0): every deployment kind follows the activation policy.

One sentence of `stage_strategy_draft`'s description moved against the 186.0.0 capture and nothing else in the six
draft tools or the ten other authoring tools: "Radar deployments, Trade Arena matches and Market Grid deployments
follow the policy; Market Grid judges it at each session's start" (at 186.0.0 Market Grid deployments still carried
their own regime and time rules; 187.0.0 retired those rules on the deployment side). No schema moved, so OMEGA
stages and judges as at 185.6.0 (tests/test_contract_185_6.py); what moved in OMEGA is the pin and the wording. No
draft was staged and no probe run for this contract."""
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
OLD_SENTENCE = ("Radar deployments and Trade Arena matches follow the policy; Market Grid deployments still carry "
                "their own regime and time rules")
NEW_SENTENCE = ("Radar deployments, Trade Arena matches and Market Grid deployments follow the policy; Market Grid "
                "judges it at each session's start")


def _j(name: str) -> dict:
    return json.loads((DIR / name).read_text(encoding="utf-8"))


S186 = _j("schema_20261130T035112Z.json")
S187 = _j("schema_20261130T063410Z.json")


def test_the_pinned_capture_is_187_0_0():
    # 2026-11-30, contract 187.1.0 (OMEGA v0.22.0): the pinned capture is the 187.1.0 one
    # (tests/test_contract_187_1.py); its six draft tools equal this capture's, which is read here by path
    pinned = stage_schema()
    assert pinned["contractVersion"] == "187.1.0"
    for tool in TOOLS:
        assert pinned[tool] == S187[tool], tool
    doc = S187
    assert (doc["contractVersion"], doc["buildSha"]) == ("187.0.0", "abf9936540b8cee0004b0a1f5ed3442da2bbdfad")
    assert doc["surfaceHash"] == "d6eb0c432d462aec0b0ee9628e95e33f788f835bf1d5c6e3dccb0b2dae3bc570"
    assert doc["observedAt"] == "2026-11-30T05:05:54Z" and doc["_absent"] == []
    assert served()
    axes = doc["stage_strategy_draft"]["inputSchema"]["properties"]["axes"]
    assert set(axes["properties"]) == set(AXES) and len(AXES) == 9 and "required" not in axes


def test_one_sentence_of_the_stage_description_is_all_that_moved_against_186_0_0():
    for tool in TOOLS:
        for part in ("inputSchema", "outputSchema"):
            assert S187[tool][part] == S186[tool][part], f"{tool}.{part} moved"
    assert [t for t in TOOLS if S187[t]["description"] != S186[t]["description"]] == ["stage_strategy_draft"]
    old, new = S186["stage_strategy_draft"]["description"], S187["stage_strategy_draft"]["description"]
    assert OLD_SENTENCE in old and NEW_SENTENCE not in old
    assert NEW_SENTENCE in new and OLD_SENTENCE not in new and "still carry their own" not in new
    assert old.replace(OLD_SENTENCE, NEW_SENTENCE) == new                         # that sentence and nothing else
    assert "both off means always on" in new


def test_the_ten_other_authoring_tools_did_not_move():
    old, new = _j("authoring_tools_20261130T035112Z.json"), _j("authoring_tools_20261130T063410Z.json")
    assert (new["contractVersion"], new["buildSha"]) == (S187["contractVersion"], S187["buildSha"])
    assert new["beside"] == "schema_20261130T063410Z.json" and new["_absent"] == []
    assert len(new["tools"]) == 10 and set(new["tools"]) == set(old["tools"])
    assert new["tools"] == old["tools"]


def test_the_manager_row_agrees_on_all_six_tools():
    agrees = S187["managerRowAgrees"]
    assert set(agrees) == set(TOOLS)
    for tool in TOOLS:
        assert agrees[tool] == {"description": True, "inputSchema": True, "outputSchema": True}


def test_the_manifest_names_187_0_0_over_186_0_0_and_the_extraction_stays_184_3_2():
    manifest = json.loads((ROOT / "data/contract/_manifest.json").read_text(encoding="utf-8"))
    ws = manifest["writeSurface"]
    assert versions(ws)[:4] == ["187.1.0", "187.0.0", "186.0.0", "185.6.0"]; ws = surface("187.0.0", manifest)   # one level down since 187.1.0
    assert (ws["servedContractVersion"], ws["buildSha"], ws["notedAt"]) == (
        "187.0.0", "abf9936540b8cee0004b0a1f5ed3442da2bbdfad", "2026-11-30")
    assert ws["schema"] == "data/contract/stage_strategy_draft/schema_20261130T063410Z.json"
    assert ws["authoringTools"]["schema"] == "data/contract/stage_strategy_draft/authoring_tools_20261130T063410Z.json"
    assert (ROOT / ws["plan"]).is_file() and NEW_SENTENCE in ws["_what"]
    below = ws["supersedes"]
    assert below is surface("186.0.0", manifest) and below["buildSha"].startswith("05dfa0aa")
    assert below["schema"] == "data/contract/stage_strategy_draft/schema_20261130T035112Z.json"
    # no metric re-extraction in that pass: the extraction stayed 184.3.2 until the 187.1.0 one (2026-11-30)
    from tests.manifest_chain import versions as _versions
    assert _versions(manifest)[:2] == ["187.1.0", "184.3.2"]
    assert 'version = "0.22.0"' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")


def test_the_activation_note_says_every_deployment_kind_follows_the_policy():
    p = plan(replace(PRESETS["trend-continuation"], activation=PLATFORM_ACTIVATION))
    assert p.axes()["ACTIVATION"] == {"activation": PLATFORM_ACTIVATION}          # staged as at 185.6.0
    notes = [line for line in p.critique() if line.startswith("activation: the thesis's own policy")]
    assert len(notes) == 1
    note = notes[0]
    assert ("since contract 187.0.0 Radar deployments, Trade Arena matches and Market Grid deployments all follow it "
            "once committed") in note
    assert "Market Grid judges it at each session's start" in note
    assert "carry their own rules" not in note and "stored" not in note
    # a thesis naming no policy stages no axis and says nothing of it - unchanged
    bare = plan(PRESETS["trend-continuation"])
    assert "ACTIVATION" not in bare.axes() and not any(line.startswith("activation") for line in bare.critique())


def test_the_activation_rules_are_the_185_6_0_measurement_not_re_measured():
    record = json.loads((ROOT / ACTIVATION_PROBES).read_text(encoding="utf-8"))
    assert ACTIVATION_PROBES == "data/audit/activation_185_6_2026-11-29.json"
    assert record["contractVersion"] == "185.6.0"
    # what makes carrying them forward sound: the axis the rules were measured on is served unchanged
    for doc in (S186, S187):
        assert "ACTIVATION" in doc["stage_strategy_draft"]["inputSchema"]["properties"]["axes"]["properties"]
    assert S187["stage_strategy_draft"]["inputSchema"] == S186["stage_strategy_draft"]["inputSchema"]
