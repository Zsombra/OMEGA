"""The stage probes of 2026-11-30 (contract 187.1.0, OMEGA v0.22.0): ONE new create draft, staged, read, DISCARDED.

What data/audit/probes_187_1_2026-11-30.json was measured with. It WRITES: `stage_strategy_draft` with no strategyId
opens a NEW create draft (never an existing strategy's, never another draft), every later stage names that draft, and
the `finally` discards it and lists the drafts again. Nothing is committed; no agent, deployment or funding tool is
called (ALLOWED below is the whole list). The read-only part runs first: get_strategy_market_hours, the
preview_strategy_close_coverage reads and one list_strategies (aggregated to timeframe / cadence tuples; no name or id
is kept).

    EXTRACTION_TRANSPORT=runtime MCPORTER_DIST=<.../node_modules/mcporter> EXTRACTION_SCRATCH=<dir> \
        python -m scripts.probe_stage_187 readonly | all | record

  readonly  the read tools only (the default)
  all       readonly, then the draft: the 89 activation cases of data/audit/activation_185_6_2026-11-29.json, hour -1
            and weekday -1, a schedule listing every hour of every weekday, the schedule that decides no 4h close,
            IDENTITY at and over 50 / 80 / 500 characters, the 256,000-byte limit, minRiskRewardRatio -0.25 .. 10, the
            thirteen timeframes with a trade-level preview each
  record    build the audit record from <EXTRACTION_SCRATCH>/probe_raw.jsonl (no call)

A sign-in prompt or an auth refusal stops the run (AuthStop): the credential is the user's. One request in flight,
at least one second apart.
"""
import copy
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
sys.path.insert(0, ROOT)
from scripts.mcporter_transport import RUNTIME  # noqa: E402

SP = os.environ.get("EXTRACTION_SCRATCH") or sys.exit("set EXTRACTION_SCRATCH (the dir the raw answers go to)")
RAW = os.path.join(SP, "probe_raw.jsonl")
RECORD = os.path.join(ROOT, "data", "audit", "probes_187_1_2026-11-30.json")
ALLOWED = {"stage_strategy_draft", "get_strategy_draft", "discard_strategy_draft", "list_strategy_drafts",
           "preview_strategy_close_coverage", "get_strategy_market_hours", "preview_strategy_trade_levels",
           "list_strategies"}
AUTH = ("/authorize", "If the browser did not open", "OAuth", "Unauthorized", "401")
USER_DRAFT = "c1fd5d4c"                 # the user's own draft: never named by any call here
PHASE = sys.argv[1] if len(sys.argv) > 1 else "readonly"


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def version():
    with urllib.request.urlopen("https://mcp.battlegrid.trade/mcp/version", timeout=30) as r:
        v = json.loads(r.read().decode())
    return {"contractVersion": v["contractVersion"], "buildSha": v["buildSha"], "at": now()}


class AuthStop(Exception):
    pass


def call(tool, args, case, group, note=None, timeout=120):
    assert tool in ALLOWED, tool
    time.sleep(1.0)
    at = now()
    try:
        out, err = RUNTIME.send(tool, args, timeout)
    except TimeoutError as exc:
        out, err = "", f"TIMEOUT {exc}"
    answer = json.loads(out) if out.strip() else None
    row = {"group": group, "case": case, "at": at, "tool": tool,
           "args": args if note is None else {"_note": note}, "answer": answer, "err": err or None}
    with open(RAW, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    if answer is None and any(m in err for m in AUTH):
        raise AuthStop(err[:300])
    return answer, err


def log(obj):
    with open(RAW, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def drafts(case):
    out, cursor = [], None
    while True:
        a, err = call("list_strategy_drafts", {"cursor": cursor} if cursor else {}, case, "drafts")
        if a is None or "drafts" not in a:
            raise SystemExit(f"list_strategy_drafts failed: {err or a}")
        out += a["drafts"]
        cursor = a.get("nextCursor")
        if not cursor:
            return out


DEFAULT = {"regime": {"enabled": False, "regimes": ["bull_trend", "bear_trend", "bull_range", "bear_range"],
                      "minConviction": None, "volatilities": ["contracting", "normal", "expanding"],
                      "duringWarnings": "run"},
           "schedule": {"enabled": False, "windows": []}}
IDENT = {"name": "OMEGA-TEST 187.1 probe", "description": "OMEGA stage-and-discard probe. Never committed.",
         "tagline": "probe"}
BRACKET = lambda r: {d: {"stop": {"kind": "ATR", "atrMultiple": 1.5},                    # noqa: E731
                         "exitPlan": {"targets": [{"method": {"kind": "R_MULTIPLE", "multiple": r}, "closePct": 100}]}}
                     for d in ("LONG", "SHORT")}
TLP = lambda rr, r=3: {"minAtrPct": 0.5, "minStopLossAtrMultiple": 1, "maxStopLossAtrMultiple": 2,   # noqa: E731
                       "minRiskRewardRatio": rr, "tradeBracket": BRACKET(r)}


class Draft:
    def __init__(self):
        self.sid = None
        self.version = 0

    def stage(self, axes, case, group, note=None):
        args = {"axes": axes, "draftVersion": self.version}
        if self.sid:
            args["strategyId"] = self.sid
        a, err = call("stage_strategy_draft", args, case, group, note=note)
        if isinstance(a, dict) and isinstance(a.get("version"), int) and a.get("strategyId"):
            if self.sid is None:
                self.sid = a["strategyId"]
                assert not self.sid.startswith(USER_DRAFT)
                print("draft", self.sid[:8], flush=True)
            assert a["strategyId"] == self.sid
            self.version = a["version"]
            d = a.get("diagnostics") or {}
            print(f"  {case}: v{self.version} errors={[e.get('message') for e in d.get('errors', [])][:2]} "
                  f"warnings={[w.get('code') for w in d.get('warnings', [])]}", flush=True)
        else:
            print(f"  {case}: NOT WRITTEN {json.dumps(a)[:300] if a is not None else err[:300]}", flush=True)
            self.reread(case + ":reread")
        return a

    def reread(self, case):
        if not self.sid:
            return None
        a, _ = call("get_strategy_draft", {"strategyId": self.sid}, case, "reread")
        if isinstance(a, dict) and isinstance(a.get("draftVersion"), int):
            self.version = a["draftVersion"]
        return a


def act(regime=None, schedule=None):
    a = copy.deepcopy(DEFAULT)
    if regime:
        a["regime"].update(regime)
    if schedule is not None:
        a["schedule"] = schedule
    return a


def activation_cases():
    old = json.load(open(os.path.join(ROOT, "data", "audit", "activation_185_6_2026-11-29.json"), encoding="utf-8"))
    cases = [("hand", h["case"], h["sent"]) for h in old["hand"]]
    on = {"enabled": True, "regimes": ["bull_trend"], "minConviction": None, "volatilities": ["normal"],
          "duringWarnings": "run"}
    cases += [("negative", "n1 hour -1", {"regime": on, "schedule": {"enabled": True, "windows": [{"hours": [-1], "days": [1]}]}}),
              ("negative", "n2 weekday -1", {"regime": on, "schedule": {"enabled": True, "windows": [{"hours": [5], "days": [-1]}]}}),
              ("negative", "n3 hour -1 gate off", {"regime": DEFAULT["regime"], "schedule": {"enabled": False, "windows": [{"hours": [-1], "days": [1]}]}})]
    full = [{"hours": list(range(24)), "days": list(range(7))}]
    halves = [{"hours": list(range(12)), "days": list(range(7))}, {"hours": list(range(12, 24)), "days": list(range(7))}]
    cases += [("everything", "e1 every hour of every weekday, gate on", {"regime": DEFAULT["regime"], "schedule": {"enabled": True, "windows": full}}),
              ("everything", "e2 every hour of every weekday, gate off", {"regime": DEFAULT["regime"], "schedule": {"enabled": False, "windows": full}}),
              ("everything", "e3 two windows that together list everything, gate on", {"regime": DEFAULT["regime"], "schedule": {"enabled": True, "windows": halves}}),
              ("everything", "e4 every hour, six weekdays, gate on", {"regime": DEFAULT["regime"], "schedule": {"enabled": True, "windows": [{"hours": list(range(24)), "days": [0, 1, 2, 3, 4, 5]}]}})]
    for pair in old["matrix"]:
        r, v = pair.split("|")
        for floor in ("maximum", "high", "medium", "low", "uncertain"):
            cases.append(("matrix", f"{pair}|{floor}",
                          act({"enabled": True, "regimes": [r], "volatilities": [v], "minConviction": floor})))
    for i, u in enumerate(old["unions"]):
        cases.append(("unions", f"u{i}", act({"enabled": True, "regimes": u["regimes"], "volatilities": u["volatilities"],
                                               "minConviction": u["minConviction"]})))
    for o in old["others"]:
        cases.append(("others", o["case"], o["sent"]))
    return cases


ZERO = {"enabled": True, "windows": [{"hours": [13], "days": [1]}]}
ALLH, ALLD = list(range(24)), list(range(7))


def coverage_cases():
    w = lambda h, d: {"enabled": True, "windows": [{"hours": h, "days": d}]}      # noqa: E731
    out = [("z 4h h13 d1", ZERO, "4h"), ("off 4h", {"enabled": False, "windows": []}, "4h"),
           ("4h all", w(ALLH, ALLD), "4h"), ("4h h0,4 all days", w([0, 4], ALLD), "4h"),
           ("4h h20,0 all days", w([20, 0], ALLD), "4h"), ("4h h0,4 d1", w([0, 4], [1]), "4h"),
           ("4h h20,0 d1", w([20, 0], [1]), "4h"), ("4h h20,0 d0,1", w([20, 0], [0, 1]), "4h"),
           ("4h h4 all days", w([4], ALLD), "4h"), ("4h h13,14 d1,2 (a0)", w([13, 14], [1, 2]), "4h"),
           ("4h two windows h0 d1 + h4 d1", {"enabled": True, "windows": [{"hours": [0], "days": [1]}, {"hours": [4], "days": [1]}]}, "4h"),
           ("1h h13", w([13], ALLD), "1h"), ("1h h13,14", w([13, 14], ALLD), "1h"), ("1h all", w(ALLH, ALLD), "1h"),
           ("15m h13", w([13], ALLD), "15m"), ("5m h13", w([13], ALLD), "5m"), ("30m h13", w([13], ALLD), "30m"),
           ("1m h13 d1", w([13], [1]), "1m"), ("3m h13 d1", w([13], [1]), "3m"),
           ("2h h0,2 all days", w([0, 2], ALLD), "2h"), ("2h h1,3 all days", w([1, 3], ALLD), "2h"),
           ("8h h0,8 all days", w([0, 8], ALLD), "8h"), ("8h h4,12 all days", w([4, 12], ALLD), "8h"),
           ("12h h0,12 all days", w([0, 12], ALLD), "12h"), ("12h h0 all days", w([0], ALLD), "12h"),
           ("1d h0 all days", w([0], ALLD), "1d"), ("1d h1-23 all days", w(list(range(1, 24)), ALLD), "1d"),
           ("1d h0 d1,2", w([0], [1, 2]), "1d"), ("1d h0 d1", w([0], [1]), "1d"),
           ("3d all", w(ALLH, ALLD), "3d"), ("3d h0 all days", w([0], ALLD), "3d"),
           ("3d h1-23 all days", w(list(range(1, 24)), ALLD), "3d"),
           ("1w all", w(ALLH, ALLD), "1w"), ("1w h0 all days", w([0], ALLD), "1w"),
           ("1w h1-23 all days", w(list(range(1, 24)), ALLD), "1w"),
           ("weekends 1h", w(ALLH, [0, 6]), "1h"), ("weekends 4h", w(ALLH, [0, 6]), "4h"),
           ("refusal hour 24", w([24], [1]), "4h"), ("refusal no window", {"enabled": True, "windows": []}, "4h")]
    out += [("4h two halves listing everything", {"enabled": True, "windows": [{"hours": list(range(12)), "days": ALLD}, {"hours": list(range(12, 24)), "days": ALLD}]}, "4h"),
            ("4h every hour, six weekdays", w(ALLH, [0, 1, 2, 3, 4, 5]), "4h"),
            ("1h every hour, six weekdays", w(ALLH, [0, 1, 2, 3, 4, 5]), "1h"),
            ("refusal hour -1", w([-1], [1]), "4h"), ("refusal weekday -1", w([5], [-1]), "4h"),
            ("gate off with a window", {"enabled": False, "windows": [{"hours": [13], "days": [1]}]}, "4h")]
    out += [(f"1w all hours d{d}", w(ALLH, [d]), "1w") for d in range(7)]
    out += [(f"3d h0 d{d},{(d + 3) % 7}", w([0], sorted({d, (d + 3) % 7})), "3d") for d in range(7)]
    return out


def size(axes):
    return len(json.dumps(axes, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def ident_of_size(target, ch="a"):
    """IDENTITY whose compact JSON `{"IDENTITY":{...}}` is exactly `target` UTF-8 bytes (ASCII filler) or, with a
    2-byte filler, the nearest size at or above it."""
    base = {"IDENTITY": {"name": IDENT["name"], "description": "", "tagline": "probe"}}
    need = target - size(base)
    per = len(ch.encode("utf-8"))
    n = -(-need // per)
    base["IDENTITY"]["description"] = ch * n
    return base


def _clean(o):
    """An answer without correlation ids (a per-call token that says nothing about the platform)."""
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items() if k != "correlationId"}
    return [_clean(v) for v in o] if isinstance(o, list) else o


def _diag(row):
    """What a stage answered: {draftVersion, errors, warnings (codes)} when the draft was written, else {notWritten}."""
    a = row["answer"]
    if isinstance(a, dict) and "diagnostics" in a:
        return {"draftVersion": a["version"], "errors": a["diagnostics"]["errors"],
                "warnings": [w["code"] for w in a["diagnostics"]["warnings"]]}
    return {"notWritten": _clean(a) if a is not None else row["err"]}


OBSERVATIONS = [
    "ACTIVATION (replay of data/audit/activation_185_6_2026-11-29.json): all 18 hand cases, the 12 x 5 conviction "
    "matrix, the 6 unions and the 5 others answer as at 185.6.0, sentence for sentence; one error at a time, code "
    "VALIDATION_ERROR, field 'activation', details null",
    "a NEGATIVE hour or weekday is refused with the range sentences (n1 hour -1: 'Window 1: an hour is a whole UTC hour "
    "from 0 to 23'; n2 weekday -1: 'Window 1: a weekday is a UTC weekday from 0 to 6'), with the gate off too (n3)",
    "NEW since 185.6.0: a schedule whose windows together list every hour of every weekday is refused while the gate "
    "is ON - 'The schedule lists every hour of every weekday, so it restricts nothing; switch the schedule gate off' "
    "(e1; e3: two windows that together list everything); the same windows stage clean with the gate OFF (e2), and "
    "every hour on six weekdays stages clean (e4). Besides 'holds no window' it is the one schedule rule that reads "
    "the switch",
    "a schedule that lets the strategy's timeframe decide NO close is accepted by the stage: 4h with one window "
    "{hours: [13], days: [1]} staged with errors [] and the NO_ENTRY_CONDITION warning alone (`zero`), while "
    "preview_strategy_close_coverage answers decidableCloses 0 for the same schedule and timeframe (`coverage`, case "
    "'z 4h h13 d1'). The stage does not judge coverage",
    "preview_strategy_close_coverage counts as its description says ('A close counts when the schedule holds at it and "
    "at the close before it'): every answer under `coverage` equals omega.activation.decidable_closes. The answers fix "
    "what the description leaves open: a bar of 1d or less closes on multiples of its length from 00:00 UTC (2h h1,3 "
    "-> 0; 8h h4,12 -> 0; 1d h1-23 -> 0); the hour and weekday tested are those of the close's own instant (4h h20,0 "
    "d1 -> 0, d0,1 -> 1); windows are a union (two windows h0 d1 + h4 d1 -> 1); a 1w bar closes at hour 0 of weekday "
    "1 (the seven 'd<N>' reads; with the description's 0 = Sunday, Monday 00:00 UTC); a 3d bar closes at 00:00 UTC on "
    "days counted in threes from 1970-01-01 (closes on 2026-12-03 and 12-06 fit the seven pair reads)",
    "the coverage tool refuses what the stage refuses, with the same sentences and a path: hour 24, hour -1, weekday "
    "-1, no window, every hour of every weekday; with the gate off every close counts (4h: 42)",
    "IDENTITY: name 50 / tagline 80 / description 500 characters stage clean; 51 / 81 / 501 are written and refused "
    "in diagnostics.errors (field name / tagline / description, details null), each with its own sentence (the name's "
    "dash is U+2013 as served); a 50-character name between two leading and two trailing spaces stages clean",
    "the 256,000-byte limit is on the COMPACT UTF-8 JSON of the `axes` object and is inclusive: axes of exactly 256,000 "
    "bytes were written (and judged: the description inside is refused by its own 500-character rule), 256,001 bytes "
    "were refused before anything was written - 'Draft content exceeds 256000 UTF-8 bytes.', details.field 'axes' - "
    "and so were 128,060 two-byte characters (256,201 bytes, far fewer than 256,000 characters; the case label says 128100): it counts bytes",
    "minRiskRewardRatio: 0.5, 1.5, 3, 3.25 and 5 stage clean; 0.25, 0 and -0.25 are refused 'minRiskRewardRatio (X) "
    "must be >= 0.5' and 10 'minRiskRewardRatio (10) must be <= 5' (field minRiskRewardRatio, details null - no "
    "allowedDomain is served). The band is 0.5 .. 5 inclusive; 5.25 .. 9.75 were not sent",
    "main candles: 5m, 15m, 30m, 1h, 2h, 4h, 8h, 12h and 1d stage clean; 1m, 3m, 3d and 1w are refused 'Timeframe 'X' "
    "is not authorable as a main candle.' (authoringCode REPORT_TIMEFRAME_NOT_AUTHORABLE, allowedDomain the nine). "
    "The trade-level preview on BTC states regimeTimeframe 15m / 1h / 2h / 4h / 8h / 12h / 1d / 1w / 1w for the nine, "
    "as measured at 182.3.2",
    "cadence was read for 1h (INTRADAY) and 4h (SWING) only: list_strategies serves strategies at those two timeframes "
    "and no draft tool states a cadence",
    "NOT measured: an upper bound on the number of windows; a window whose hours or days are not integers; "
    "minRiskRewardRatio between 5 and 10; a name of only spaces; the limit on a stage carrying more than one axis or "
    "on an UPDATE; cadence at 5m, 15m, 30m, 2h, 8h, 12h and 1d",
]


def record():
    """probe_raw.jsonl -> data/audit/probes_187_1_2026-11-30.json. No call."""
    rows = [json.loads(line) for line in open(RAW, encoding="utf-8")]
    by = {}
    for r in rows:
        by.setdefault(r["group"], []).append(r)
    versions = by["version"]
    assert len({(v["contractVersion"], v["buildSha"]) for v in versions}) == 1, "the contract moved during the run"
    stages = [r for r in rows if r.get("tool") == "stage_strategy_draft"]
    before = next(r for r in by["drafts"] if r["case"] == "before-summary")
    after = next(r for r in by["drafts"] if r["case"] == "after-summary")
    discard = {r["case"]: r for r in by["discard"]}
    matrix, emitted = {}, {}
    for r in by["matrix"]:
        pair, floor = r["case"].rsplit("|", 1)
        matrix.setdefault(pair, {})[floor] = _diag(r)["errors"]
    for pair, floors in matrix.items():
        emitted[pair] = [lv for lv in ("low", "medium", "high", "maximum") if floors[lv] == []]

    def sent(r):
        return r["args"]["axes"]["ACTIVATION"]["activation"]

    def named(text):                                    # a long filler is named, not stored
        core = text.strip()
        if len(text) <= 60:
            return text
        return f"{core[0]!r} x {len(core)}" + (" between 2 + 2 spaces" if text != core else "")

    previews = {r["case"].split()[1]: r for r in by["anchor_preview"]}
    anchors = []
    for r in by["anchor"]:
        tf = r["case"].split()[1]
        p = previews[tf]["answer"]
        row = {"timeframe": tf, "at": r["at"], "answer": _diag(r)}
        if isinstance(p, dict) and p.get("previews"):
            row["tradeLevelPreview"] = {"coinTicker": "BTC", "at": previews[tf]["at"],
                                        "timeframe": sorted({x["timeframe"] for x in p["previews"]}),
                                        "regimeTimeframe": sorted({x["regimeTimeframe"] for x in p["previews"]}),
                                        "stage": sorted({x["result"]["stage"] for x in p["previews"]})}
        else:
            row["tradeLevelPreview"] = {"coinTicker": "BTC", "at": previews[tf]["at"], "refused": _clean(p)}
        anchors.append(row)
    zero = {r["case"]: r for r in by["zero"]}
    zero_read = next(r for r in by["reread"] if r["case"] == "zero read-back")["answer"]
    final = next(r for r in by["reread"] if r["case"] == "final read-back")["answer"]

    def codes(d):
        return {"errors": d["errors"], "warnings": [w["code"] for w in d["warnings"]]}

    coverage = [{"case": r["case"], "at": r["at"], "strategyTimeframe": r["args"]["strategyTimeframe"],
                 "schedule": r["args"]["schedule"],
                 "answer": ({"decidableCloses": r["answer"]["decidableCloses"], "windowEndAt": r["answer"]["windowEndAt"]}
                            if isinstance(r["answer"], dict) and "decidableCloses" in r["answer"]
                            else {"refused": _clean(r["answer"]) if r["answer"] is not None else r["err"]})}
                for r in by["coverage"]]
    tools = sorted({r["tool"] for r in rows if r.get("tool")})
    doc = {
        "_what": "The stage probes of 2026-11-30 at contract 187.1.0 (OMEGA v0.22.0; epic E6 'Not measured' 3 - 7): "
                 f"one NEW create draft ({after['ours8']}, IDENTITY 'OMEGA-TEST 187.1 probe', TIMEFRAME_PROFILE 4h), "
                 f"staged {len(stages)} times ({sum(1 for r in stages if 'notWritten' in _diag(r))} of them refused "
                 f"before anything was written), read back, DISCARDED at draftVersion {final['draftVersion']} and read "
                 "back null; never committed. Before it, read-only: get_strategy_market_hours, "
                 "preview_strategy_close_coverage and one list_strategies. Made by scripts/probe_stage_187.py over one "
                 "mcporter runtime, one request in flight. Every time is the host's clock read just before the call. "
                 "Strategy ids are cut to 8 characters; correlation ids, account state (quota) and names are not kept.",
        "contractVersion": versions[0]["contractVersion"], "buildSha": versions[0]["buildSha"],
        "versionReads": [{"at": v["at"], "when": v["case"]} for v in versions],
        "measuredAt": {"from": min(r["at"] for r in rows if "at" in r), "to": max(r["at"] for r in rows if "at" in r)},
        "calls": {**{tool: sum(1 for r in rows if r.get("tool") == tool) for tool in tools}, "list_strategies": 1},
        "observations": OBSERVATIONS,
        "platformDefault": DEFAULT,
        "convictionEmitted": emitted,
        "hand": [{"case": r["case"], "at": r["at"], "sent": sent(r), "answer": _diag(r)} for r in by["hand"]],
        "negative": [{"case": r["case"], "at": r["at"], "sent": sent(r), "answer": _diag(r)} for r in by["negative"]],
        "everything": [{"case": r["case"], "at": r["at"], "sent": sent(r), "answer": _diag(r)}
                       for r in by["everything"]],
        "matrix": matrix,
        "unions": [{"regimes": sent(r)["regime"]["regimes"], "volatilities": sent(r)["regime"]["volatilities"],
                    "minConviction": sent(r)["regime"]["minConviction"], "answer": _diag(r)} for r in by["unions"]],
        "others": [{"case": r["case"], "sent": sent(r), "answer": _diag(r)} for r in by["others"]],
        "zero": {"strategyTimeframe": "4h", "schedule": ZERO, "at": zero["zero 4h h13 d1"]["at"],
                 "answer": _diag(zero["zero 4h h13 d1"]),
                 "readBack": {"draftVersion": zero_read["draftVersion"],
                              "ACTIVATION": zero_read["draft"]["content"]["ACTIVATION"],
                              "diagnostics": codes(zero_read["diagnostics"])}},
        "coverage": coverage,
        "marketHours": {"at": by["market_hours"][0]["at"], "answer": by["market_hours"][0]["answer"]},
        "identity": [{"case": r["case"], "at": r["at"],
                      "sent": {k: named(v) for k, v in r["args"]["axes"]["IDENTITY"].items()}, "answer": _diag(r)}
                     for r in by["identity"]],
        "bytes": [{"case": r["case"], "at": r["at"], "sent": r["args"].get("_note") or r["args"]["axes"], "answer": _diag(r)}
                  for r in by["bytes"]],
        "riskReward": [{"case": r["case"], "at": r["at"],
                        "minRiskRewardRatio": r["args"]["axes"]["TRADE_LEVEL_POLICY"]["minRiskRewardRatio"],
                        "targetR": r["args"]["axes"]["TRADE_LEVEL_POLICY"]["tradeBracket"]["LONG"]["exitPlan"]
                        ["targets"][0]["method"]["multiple"],
                        "answer": _diag(r)} for r in by["rr"]],
        "anchors": anchors,
        "catalogue": by["catalogue"][0]["rows"],
        "readBack": {"draftVersion": final["draftVersion"], "committedRevision": final["committedRevision"],
                     "content": final["draft"]["content"], "diagnostics": codes(final["diagnostics"])},
        "discard": {"at": discard["discard"]["at"], "draft8": after["ours8"],
                    "answer": {"discarded": discard["discard"]["answer"]["discarded"]},
                    "readAfter": {"draft": discard["after discard"]["answer"]["draft"],
                                  "draftVersion": discard["after discard"]["answer"]["draftVersion"]},
                    "draftsBefore": [{"id8": d["id8"], "version": d["version"], "updatedAt": d["updatedAt"]}
                                     for d in before["rows"]],
                    "draftsAfter": after["rows"], "sameIdsAsBefore": after["sameIdsAsBefore"],
                    "oursListed": after["oursListed"]},
    }
    with open(RECORD, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {os.path.relpath(RECORD, ROOT)}: {len(stages)} stages, {len(coverage)} coverage reads")


def main():
    if PHASE == "record":
        return record()
    v0 = version()
    log({"group": "version", "case": "start", **v0})
    print("contract", v0, flush=True)
    before = drafts("before")
    before_ids = sorted(d["strategyId"] for d in before)
    log({"group": "drafts", "case": "before-summary", "count": len(before),
         "rows": [{"id8": d["strategyId"][:8], "version": d["version"], "updatedAt": d["updatedAt"],
                   "strategyExists": d["strategyExists"], "axes": d["axes"]} for d in before]})
    print("drafts before:", [(d["strategyId"][:8], d["version"]) for d in before], flush=True)

    # read-only first: the two schedule tools
    call("get_strategy_market_hours", {}, "market hours", "market_hours")
    for case, sched, tf in coverage_cases():
        a, err = call("preview_strategy_close_coverage", {"schedule": sched, "strategyTimeframe": tf}, case, "coverage")
        print(f"  cov {case}: {a.get('decidableCloses') if isinstance(a, dict) and 'decidableCloses' in a else (a or err)}", flush=True)
    # the catalogue's (timeframe, cadence, regime, lower) tuples and minimum R:R values: aggregates only, no name or id
    time.sleep(1.0)
    out, err = RUNTIME.send("list_strategies", {}, 120)
    cat = json.loads(out) if out.strip() else None
    if isinstance(cat, dict) and isinstance(cat.get("strategies"), list):
        tuples = {}
        for st in cat["strategies"]:
            key = (st.get("scope"), st.get("timeframe"), st.get("cadence"), st.get("regimeTimeframe"), st.get("lowerTimeframe"))
            tuples.setdefault(key, []).append(st.get("minRiskRewardRatio"))
        log({"group": "catalogue", "case": "list_strategies tuples", "at": now(), "count": len(cat["strategies"]),
             "rows": [{"scope": k[0], "timeframe": k[1], "cadence": k[2], "regimeTimeframe": k[3], "lowerTimeframe": k[4],
                       "strategies": len(v), "minRiskRewardRatios": sorted({x for x in v if x is not None})}
                      for k, v in sorted(tuples.items(), key=str)]})
        print("catalogue:", sorted({(k[1], k[2], k[3], k[4]) for k in tuples}, key=str), flush=True)
    else:
        log({"group": "catalogue", "case": "list_strategies tuples", "at": now(), "error": (err or str(cat))[:300]})
        print("catalogue: no list", (err or str(cat))[:200], flush=True)
    log({"group": "version", "case": "after-coverage", **version()})
    if PHASE == "readonly":
        return

    d = Draft()
    try:
        # A. activation replay
        cases = activation_cases()
        first = cases[0]
        d.stage({"IDENTITY": IDENT, "TIMEFRAME_PROFILE": {"timeframe": "4h"}, "ACTIVATION": {"activation": first[2]}},
                first[1], "hand")
        if d.sid is None:
            raise SystemExit("the create draft was not opened")
        assert d.sid not in before_ids
        for group, case, sent in cases[1:]:
            d.stage({"ACTIVATION": {"activation": sent}}, case, group)
        log({"group": "version", "case": "after-activation", **version()})
        # B. the schedule that decides no 4h close
        d.stage({"ACTIVATION": {"activation": act(schedule=ZERO)}}, "zero 4h h13 d1", "zero")
        d.reread("zero read-back")
        d.stage({"ACTIVATION": {"activation": copy.deepcopy(DEFAULT)}}, "default restored", "zero")
        # C. IDENTITY lengths
        for case, ident in (("name 50 tagline 80 description 500", {"name": "N" * 50, "tagline": "T" * 80, "description": "D" * 500}),
                            ("name 51", {**IDENT, "name": "N" * 51}),
                            ("tagline 81", {**IDENT, "tagline": "T" * 81}),
                            ("description 501", {**IDENT, "description": "D" * 501}),
                            ("name padded to 54 with spaces (50 trimmed)", {**IDENT, "name": "  " + "N" * 50 + "  "}),
                            ("identity restored", IDENT)):
            d.stage({"IDENTITY": ident}, case, "identity")
        d.reread("identity read-back")
        # D. the 256,000-byte limit
        for case, axes in (("axes 256000 bytes compact (ascii)", ident_of_size(256000)),
                           ("axes 256001 bytes compact (ascii)", ident_of_size(256001)),
                           ("axes 128100 two-byte characters (256k+ bytes, <256k characters)", ident_of_size(256200, "é"))):
            d.stage(axes, case, "bytes", note={"compactUtf8Bytes": size(axes),
                                               "descriptionCharacters": len(axes["IDENTITY"]["description"])})
        d.stage({"IDENTITY": IDENT}, "identity restored", "bytes")
        d.reread("bytes read-back")
        log({"group": "version", "case": "after-bytes", **version()})
        # F. minRiskRewardRatio
        for case, rr, r in (("rr 1.5 (default)", 1.5, 3), ("rr 3.25", 3.25, 4), ("rr 0.25", 0.25, 3), ("rr 5", 5, 6),
                            ("rr 10", 10, 10), ("rr 0", 0, 3), ("rr -0.25", -0.25, 3), ("rr 3", 3, 3),
                            ("rr 0.5", 0.5, 3), ("rr 1.5 restored", 1.5, 3)):
            d.stage({"TRADE_LEVEL_POLICY": TLP(rr, r)}, case, "rr")
        # E. anchors
        for tf in ("1d", "2h", "30m", "1m", "3m", "5m", "15m", "1h", "8h", "12h", "3d", "1w", "4h"):
            d.stage({"TIMEFRAME_PROFILE": {"timeframe": tf}}, f"anchor {tf}", "anchor")
            a, err = call("preview_strategy_trade_levels",
                          {"coinTicker": "BTC", "source": {"kind": "DRAFT", "strategyId": d.sid, "draftVersion": d.version}},
                          f"anchor {tf} preview", "anchor_preview")
            if isinstance(a, dict) and a.get("previews"):
                print("    preview:", [(p.get("direction"), p.get("timeframe"), p.get("regimeTimeframe"),
                                        (p.get("result") or {}).get("kind") or (p.get("result") or {}).get("status"))
                                       for p in a["previews"]], flush=True)
            else:
                print("    preview:", json.dumps(a)[:300] if a is not None else err[:300], flush=True)
        final = d.reread("final read-back")
        log({"group": "final", "case": "version-at-discard", "draftVersion": d.version,
             "committedRevision": (final or {}).get("committedRevision")})
    finally:
        if d.sid:
            d.reread("pre-discard read")
            a, err = call("discard_strategy_draft", {"strategyId": d.sid, "draftVersion": d.version}, "discard", "discard")
            print("discard:", json.dumps(a)[:300] if a is not None else err, flush=True)
            a, err = call("get_strategy_draft", {"strategyId": d.sid}, "after discard", "discard")
            print("after discard: draft =", (a or {}).get("draft") if isinstance(a, dict) else (a or err),
                  "draftVersion =", (a or {}).get("draftVersion") if isinstance(a, dict) else None, flush=True)
            after = drafts("after")
            after_ids = sorted(x["strategyId"] for x in after)
            log({"group": "drafts", "case": "after-summary", "count": len(after), "sameIdsAsBefore": after_ids == before_ids,
                 "ours8": d.sid[:8], "oursListed": d.sid in after_ids,
                 "rows": [{"id8": x["strategyId"][:8], "version": x["version"], "updatedAt": x["updatedAt"]} for x in after]})
            print("drafts after:", [(x["strategyId"][:8], x["version"]) for x in after],
                  "same as before:", after_ids == before_ids, flush=True)
        log({"group": "version", "case": "end", **version()})


if __name__ == "__main__":
    try:
        main()
    except AuthStop as exc:
        print("AUTH STOP:", exc)
        sys.exit(3)
