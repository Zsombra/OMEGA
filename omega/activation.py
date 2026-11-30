"""The ACTIVATION axis of stage_strategy_draft (contract 185.6.0, OMEGA v0.19.0).

Contract 185.6.0 added one axis, between CONDITIONS and ENTRY: `ACTIVATION` = {activation}, "the whole policy":

    {regime:   {enabled, regimes, minConviction, volatilities, duringWarnings},
     schedule: {enabled, windows: [{hours, days}]}}          # each window in UTC

"Each gate has its own switch and both off means always on. The policy is stored and not yet read by a deployment:
deployments carry their own regime and time rules until their game type is switched over" (the stage tool's
description at 185.6.0). get_strategy and commit_strategy_draft serve it as `strategy.activation` (required).

2026-11-30, contract 186.0.0 (OMEGA v0.20.0): the policy is LIVE. The description's sentence now reads "Radar
deployments and Trade Arena matches follow the policy; Market Grid deployments still carry their own regime and time
rules": once committed, a policy decides when the agent runs on Radar and in the Arena - it is no longer stored only.
No input or output schema moved (still nine axes).

2026-11-30, contract 187.0.0 (OMEGA v0.21.0): every deployment kind follows the policy. The sentence now reads "Radar
deployments, Trade Arena matches and Market Grid deployments follow the policy; Market Grid judges it at each
session's start" - at 187.0.0 a Market Grid deployment lost its own slot rules. Again no input or output schema moved
in the tools OMEGA pins.

2026-11-30, contract 187.1.0 (OMEGA v0.22.0): the rules were RE-MEASURED (ACTIVATION_PROBES, one create draft,
discarded, never committed) and two were added.

  * Every answer of the 185.6.0 record (ACTIVATION_PROBES_185_6: 18 hand cases, the 12 x 5 conviction matrix, 6
    unions, 5 others) is the same at 187.1.0, sentence for sentence.
  * A negative hour or weekday is refused with the range sentences (n1, n2), gate on or off (n3).
  * NEW at the platform: a schedule whose windows together list every hour of every weekday is refused while its gate
    is on - "The schedule lists every hour of every weekday, so it restricts nothing; switch the schedule gate off"
    (e1, e3); with the gate off the same windows stage clean (e2).
  * NEW in OMEGA, stricter than the stage: a schedule that lets the strategy's own timeframe decide NO bar close. The
    stage accepts it (probe `zero`: 4h, one window {hours: [13], days: [1]}, errors []). The platform states the rule
    in preview_strategy_close_coverage's description: "A close counts when the schedule holds at it and at the close
    before it: an agent joining duty decides nothing on the close it joins on", and that tool answers decidableCloses
    0 for the same schedule. OMEGA counts the same thing offline (decidable_closes) and makes zero an error, as it
    makes a strategy with no entry condition an error where the platform warns.

The axis is optional on a stage and OMEGA stages it only when the thesis names a policy (Thesis.activation): a new
strategy without it holds PLATFORM_ACTIVATION, the policy get_strategy serves on a strategy that never staged one.

Every rule below quotes the platform's own sentence. The platform reports one error at a time (the regime gate's
first); validate_activation reports every one it finds. Two things read differently from what the schema and the
switches suggest, and both are measured:

  * a gate's rules hold while the gate is OFF (probes c1, c2, c3, n3) - only "the schedule gate is on and holds no
    window" and "lists every hour of every weekday" read a switch;
  * the schema's `regimes` enum serves `fallback`, and the stage refuses it (b2).

Weekday 0 is Sunday: "UTC hours 0-23 and UTC weekdays 0 (Sunday)-6" (preview_strategy_close_coverage, the `schedule`
argument's description; get_strategy_market_hours: "The UTC weekdays 0 (Sunday) and 6 (Saturday)"). Stated, and every
measured count fits it.

A window keeps its hours: "A schedule window keeps the hours it was given: it does not follow the shift"
(get_strategy_market_hours, `nextShift`). OMEGA holds no table of market sessions: a thesis names UTC hours, and the
hours of a market session are read from that tool when the window is written (MARKET_HOURS_PRESETS names them).

NOT measured, so not judged: an upper bound on the number of windows, and an hour or weekday that is not an integer
(the schema declares integers; the walk refuses anything else before a rule is reached).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from . import preflight as P
from .contract import ROOT, stage_schema
from .validate import Finding

STAGE = "stage_strategy_draft"
AXIS = "ACTIVATION"
ACTIVATION_PROBES = "data/audit/probes_187_1_2026-11-30.json"           # contract 187.1.0: the record the rules cite
ACTIVATION_PROBES_185_6 = "data/audit/activation_185_6_2026-11-29.json"  # the first measurement; equal where both ask
COVERAGE_TOOL = "preview_strategy_close_coverage"
MARKET_HOURS_TOOL = "get_strategy_market_hours"
# The policy a strategy holds when none was ever staged: get_strategy on VWAP Reject 4h (revision 4, 2026-11-29) and
# the record's `platformDefault`, which stages clean (`others`: platform default as get_strategy serves it).
PLATFORM_ACTIVATION = {
    "regime": {"enabled": False, "regimes": ["bull_trend", "bear_trend", "bull_range", "bear_range"],
               "minConviction": None, "volatilities": ["contracting", "normal", "expanding"], "duringWarnings": "run"},
    "schedule": {"enabled": False, "windows": []},
}
REFUSED_REGIME = "fallback"             # served by the enum, refused by the stage (b2)
HOURS = (0, 23)                         # inclusive: 0 and 23 accepted (b9), 24 refused (b10), -1 refused (n1)
WEEKDAYS = (0, 6)                       # inclusive: 0 and 6 accepted (b9), 7 refused (b11), -1 refused (n2)
SUNDAY = 0                              # "UTC weekdays 0 (Sunday)-6" (the coverage tool's schedule description)
# The platform's sentences the coverage rule quotes (contract 187.1.0, the sidecar authoring_tools_20261130T145603Z).
COVERAGE_SENTENCE = ("A close counts when the schedule holds at it and at the close before it: an agent joining duty "
                     "decides nothing on the close it joins on")
EVERYTHING_SENTENCE = ("The schedule lists every hour of every weekday, so it restricts nothing; switch the schedule "
                       "gate off")
KEEPS_ITS_HOURS_SENTENCE = "A schedule window keeps the hours it was given: it does not follow the shift"
# The presets get_strategy_market_hours serves (its output schema's enum). Names only: their UTC hours move with each
# zone's clock, so they are read from the tool, never stored here.
MARKET_HOURS_PRESETS = ("NEW_YORK_CASH", "NEW_YORK_OPEN", "LONDON_CASH", "LONDON_OPEN", "LONDON_NEW_YORK_OVERLAP",
                        "TOKYO_CASH", "TOKYO_OPEN", "ASIA_SESSION")
# The thirteen timeframes the coverage tool counts closes for (its `strategyTimeframe` enum), in minutes.
TIMEFRAME_MINUTES = {"1m": 1, "3m": 3, "5m": 5, "15m": 15, "30m": 30, "1h": 60, "2h": 120, "4h": 240, "8h": 480,
                     "12h": 720, "1d": 1440, "3d": 4320, "1w": 10080}
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
# Where a bar closes, measured through the coverage tool (the record's `coverage`): a bar of 3d or less on multiples
# of its length from 1970-01-01T00:00Z (2h h1,3 -> 0; 8h h4,12 -> 0; 1d h1-23 -> 0; the seven 3d pair reads); a 1w
# bar at hour 0 of weekday 1, Monday (the seven 'd<N>' reads) - four days after the epoch's Thursday.
_WEEK_ORIGIN = _EPOCH + timedelta(days=4)
COVERAGE_HOURS = 168                    # "over the next 168 hours"
_CYCLE_HOURS = {"3d": 504}              # a 3d close visits every weekday once in three weeks; every other bar in one


@lru_cache(maxsize=1)
def conviction_emitted() -> dict[tuple[str, str], tuple[str, ...]]:
    """(market structure, volatility level) -> the conviction levels that pair emits, as measured: a floor is accepted
    exactly when the listed pairs' union holds it (the record's `matrix`, 12 pairs x 5 floors, and `unions`)."""
    record = json.loads((ROOT / ACTIVATION_PROBES).read_text(encoding="utf-8"))
    return {tuple(key.split("|")): tuple(levels) for key, levels in record["convictionEmitted"].items()}


def served(schema: dict | None = None) -> bool:
    """Whether the stage schema judged against serves the axis (185.6.0 on; a capture before it has no such key)."""
    doc = stage_schema() if schema is None else schema
    return AXIS in doc[STAGE]["inputSchema"]["properties"]["axes"]["properties"]


def _dupes(values: list) -> list:
    seen, out = [], []
    for v in values:
        if v in seen and v not in out:
            out.append(v)
        seen.append(v)
    return out


# --- which closes a schedule lets an agent decide -------------------------------------------------------------------
@dataclass(frozen=True)
class CloseCoverage:
    """`decidable` of the `closes` bar closes of `timeframe` in `hours` hours are ones the schedule lets a deployed
    agent decide (all of them when the gate is off)."""
    timeframe: str
    closes: int
    decidable: int
    hours: int

    def __str__(self) -> str:
        return f"{self.decidable} of {self.closes} {self.timeframe} closes in {self.hours} hours"


def _holds(schedule: dict, at: datetime) -> bool:
    """Whether the schedule holds at the instant `at`: its UTC hour and weekday (0 = Sunday) are in one window."""
    weekday = (at.weekday() + 1) % 7                    # datetime: Monday 0; the platform: Sunday 0
    return any(at.hour in w["hours"] and weekday in w["days"] for w in schedule["windows"])


def closes_between(timeframe: str, start: datetime, hours: int = COVERAGE_HOURS) -> list[datetime]:
    """The instants a `timeframe` bar closes in (start, start + hours], UTC."""
    step = timedelta(minutes=TIMEFRAME_MINUTES[timeframe])
    origin = _WEEK_ORIGIN if timeframe == "1w" else _EPOCH
    first = origin + step * ((start - origin) // step + 1)
    end = start + timedelta(hours=hours)
    out = []
    while first <= end:
        out.append(first)
        first += step
    return out


def decidable_closes(schedule: dict, timeframe: str, start: datetime | None = None,
                     hours: int | None = None) -> CloseCoverage:
    """What preview_strategy_close_coverage counts, offline: of the closes of `timeframe` after `start`, those "at
    which the schedule holds at the close and at the close before it"; every close when the gate is off. `schedule` is
    a well-formed gate ({enabled, windows: [{hours, days}]}).

    With no `start` the count is over one whole cycle of the schedule against the bar (a week; three weeks for 3d),
    which no instant changes: zero there means the agent never decides. With a `start` and 168 hours it is the tool's
    own number for a read at that instant (tests/test_contract_187_1.py replays every measured answer)."""
    if timeframe not in TIMEFRAME_MINUTES:
        raise ValueError(f"{timeframe!r} is not one of the timeframes the coverage tool counts {list(TIMEFRAME_MINUTES)}")
    span = hours if hours is not None else (COVERAGE_HOURS if start is not None else _CYCLE_HOURS.get(timeframe, 168))
    closes = closes_between(timeframe, _WEEK_ORIGIN if start is None else start, span)
    if not schedule["enabled"]:
        return CloseCoverage(timeframe, len(closes), len(closes), span)
    step = timedelta(minutes=TIMEFRAME_MINUTES[timeframe])
    decided = sum(1 for at in closes if _holds(schedule, at) and _holds(schedule, at - step))
    return CloseCoverage(timeframe, len(closes), decided, span)


def lists_everything(schedule: dict) -> bool:
    """Whether the windows together list every hour of every weekday (the union, as the stage judges it: e3)."""
    cells = {(h, d) for w in schedule["windows"] for h in w["hours"] for d in w["days"]}
    return all((h, d) in cells for h in range(24) for d in range(7))


def schedule_coverage(activation, anchor: str) -> CloseCoverage | None:
    """The coverage of a policy's schedule gate for a strategy of main candle `anchor`; None when the policy is not a
    well-formed one or `anchor` is not a timeframe the coverage tool counts."""
    try:
        return decidable_closes(activation["schedule"], anchor)
    except (KeyError, TypeError, ValueError):
        return None


def validate_activation(activation, schema: dict | None = None, *, anchor: str | None = None) -> list[Finding]:
    """What the stage would say of `activation` (the value of ACTIVATION.activation), offline: the shape against the
    write schema, then every measured rule. Errors only - the stage raised no warning on any probe.

    `anchor` (the strategy's main candle): when given, a schedule gate that is on and lets that timeframe decide no
    bar close is an error too (ACTIVATION_SCHEDULE_DECIDES_NOTHING). The stage ACCEPTS such a schedule; the rule is the
    platform's sentence in preview_strategy_close_coverage, counted offline."""
    doc = stage_schema() if schema is None else schema
    root = "activation"
    if not served(doc):
        return [Finding("error", "ACTIVATION_NOT_SERVED", root,
                        f"the write schema of {doc['contractVersion']} serves no ACTIVATION axis (contract 185.6.0 "
                        f"added it): the stage would refuse the axis itself")]
    node = doc[STAGE]["inputSchema"]["properties"]["axes"]["properties"][AXIS]["properties"]["activation"]
    shape = []
    for f in P.diff_schema(activation, node, doc[STAGE]["inputSchema"]):
        if f.verdict != "FAIL":
            continue
        path = root + (f.path if f.path.startswith("[") or not f.path else "." + f.path)
        shape.append(Finding("error", "ACTIVATION_SHAPE", path,
                             f"{f.detail} [{f.cls}: the write schema of {doc['contractVersion']}]"))
    if shape:
        return shape                    # a malformed policy refuses the stage itself; the rules read a well-formed one
    out: list[Finding] = []

    def err(code: str, path: str, sentence: str, probe: str, extra: str = "") -> None:
        out.append(Finding("error", code, f"{root}.{path}",
                           f"the stage refuses it: \"{sentence}\"{extra} (measured, {ACTIVATION_PROBES} {probe})"))

    regime, schedule = activation["regime"], activation["schedule"]
    off = "" if regime["enabled"] else "; the rule holds with the gate off (c1, c2)"
    regimes, vols = regime["regimes"], regime["volatilities"]
    if not regimes:
        err("ACTIVATION_REGIMES_EMPTY", "regime.regimes", "The regime gate lists at least one market structure",
            "b1", off)
    if REFUSED_REGIME in regimes:
        err("ACTIVATION_REGIME_FALLBACK", "regime.regimes", "The regime gate cannot list the fallback structure",
            "b2", off)
    if _dupes(regimes):
        err("ACTIVATION_REGIMES_REPEATED", "regime.regimes", "The regime gate lists each market structure once",
            "b3", f": {_dupes(regimes)}{off}")
    if not vols:
        err("ACTIVATION_VOLATILITIES_EMPTY", "regime.volatilities",
            "The regime gate lists at least one volatility level", "b4", off)
    if _dupes(vols):
        err("ACTIVATION_VOLATILITIES_REPEATED", "regime.volatilities",
            "The regime gate lists each volatility level once", "b5", f": {_dupes(vols)}{off}")
    floor = regime["minConviction"]
    if floor is not None and regimes and vols and REFUSED_REGIME not in regimes:
        table = conviction_emitted()
        pairs = [(r, v) for r in dict.fromkeys(regimes) for v in dict.fromkeys(vols)]
        unmeasured = [p for p in pairs if p not in table]
        emitted = [lv for lv in ("low", "medium", "high", "maximum")
                   if any(lv in table.get(p, ()) for p in pairs)]
        if unmeasured:
            out.append(Finding("error", "ACTIVATION_CONVICTION_UNMEASURED", f"{root}.regime.minConviction",
                               f"no probe measured what {unmeasured} emit, so omega cannot say whether the floor "
                               f"{floor!r} is one the stage accepts ({ACTIVATION_PROBES} matrix)"))
        elif floor not in emitted:
            err("ACTIVATION_CONVICTION_NEVER_EMITTED", "regime.minConviction",
                f"The conviction floor {floor} is never emitted for the listed structures and volatility levels; "
                f"they emit {', '.join(emitted)}", "matrix, unions", off)
    windows = schedule["windows"]
    schedule_errors = len(out)
    if schedule["enabled"] and not windows:
        err("ACTIVATION_SCHEDULE_NO_WINDOW", "schedule.windows", "The schedule gate is on and holds no window", "b6")
    soff = "" if schedule["enabled"] else "; the rule holds with the gate off (c3, n3)"
    for i, window in enumerate(windows):
        n = i + 1                                                    # the platform counts windows from 1
        for key, noun, (lo, hi), probes, sentences in (
                ("hours", "hour", HOURS, ("b7", "b10, n1", "b12"),
                 ("choose at least one hour", "an hour is a whole UTC hour from 0 to 23", "each hour is listed once")),
                ("days", "weekday", WEEKDAYS, ("b8", "b11, n2", "b13"),
                 ("choose at least one weekday", "a weekday is a UTC weekday from 0 to 6",
                  "each weekday is listed once"))):
            values = window[key]
            path = f"schedule.windows[{i}].{key}"
            if not values:
                err(f"ACTIVATION_WINDOW_NO_{noun.upper()}", path, f"Window {n}: {sentences[0]}", probes[0], soff)
            if [v for v in values if not lo <= v <= hi]:
                err(f"ACTIVATION_WINDOW_{noun.upper()}_RANGE", path, f"Window {n}: {sentences[1]}", probes[1],
                    f": {[v for v in values if not lo <= v <= hi]}{soff}")
            if _dupes(values):
                err(f"ACTIVATION_WINDOW_{noun.upper()}_REPEATED", path, f"Window {n}: {sentences[2]}", probes[2],
                    f": {_dupes(values)}{soff}")
    if schedule["enabled"] and windows and len(out) == schedule_errors:
        # two rules over the schedule as a whole; each reads the switch and a well-formed set of windows
        if lists_everything(schedule):
            err("ACTIVATION_SCHEDULE_LISTS_EVERYTHING", "schedule.windows", EVERYTHING_SENTENCE, "e1, e3",
                "; with the gate off the same windows stage clean (e2)")
        elif anchor in TIMEFRAME_MINUTES:
            coverage = decidable_closes(schedule, anchor)
            if coverage.decidable == 0:
                out.append(Finding(
                    "error", "ACTIVATION_SCHEDULE_DECIDES_NOTHING", f"{root}.schedule.windows",
                    f"the schedule lets a {anchor} agent decide {coverage}: \"{COVERAGE_SENTENCE}\" ({COVERAGE_TOOL}, "
                    f"contract 187.1.0), and no two consecutive {anchor} closes fall inside the windows. The stage "
                    f"accepts this schedule and the deployed agent would never decide: omega refuses it (measured, "
                    f"{ACTIVATION_PROBES} zero: 4h with hours [13] on weekday [1] staged with no error while the tool "
                    f"answered decidableCloses 0; `coverage`: {COVERAGE_TOOL} answers what decidable_closes counts)"))
    return out
