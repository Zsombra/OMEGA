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
No input or output schema moved (still nine axes), so this module judges and stages exactly as at 185.6.0; the rules
below were measured at 185.6.0 and not re-measured at 186.0.0.

2026-11-30, contract 187.0.0 (OMEGA v0.21.0): every deployment kind follows the policy. The sentence now reads "Radar
deployments, Trade Arena matches and Market Grid deployments follow the policy; Market Grid judges it at each
session's start" - at 187.0.0 a Market Grid deployment lost its own slot rules. Again no input or output schema moved
in the tools OMEGA pins, and the rules below were not re-measured at 187.0.0.

The axis is optional on a stage and OMEGA stages it only when the thesis names a policy (Thesis.activation): a new
strategy without it holds PLATFORM_ACTIVATION, the policy get_strategy serves on a strategy that never staged one.

What the stage refuses was measured live on 2026-11-29 (ACTIVATION_PROBES, one create draft, discarded, never
committed). Every rule below quotes the platform's own sentence. The platform reports one error at a time (the regime
gate's first); validate_activation reports every one it finds. Two things read differently from what the schema and
the switches suggest, and both are measured:

  * a gate's rules hold while the gate is OFF (probes c1, c2, c3) - only "the schedule gate is on and holds no
    window" reads a switch;
  * the schema's `regimes` enum serves `fallback`, and the stage refuses it (b2).

NOT measured, so not judged: a negative hour or weekday beyond what the 0 - 23 / 0 - 6 sentences state, an upper bound
on the number of windows, and which weekday 0 is.
"""
from __future__ import annotations

import json
from functools import lru_cache

from . import preflight as P
from .contract import ROOT, stage_schema
from .validate import Finding

STAGE = "stage_strategy_draft"
AXIS = "ACTIVATION"
ACTIVATION_PROBES = "data/audit/activation_185_6_2026-11-29.json"
# The policy a strategy holds when none was ever staged: get_strategy on VWAP Reject 4h (revision 4, 2026-11-29) and
# the record's `platformDefault`, which stages clean (`others`: platform default as get_strategy serves it).
PLATFORM_ACTIVATION = {
    "regime": {"enabled": False, "regimes": ["bull_trend", "bear_trend", "bull_range", "bear_range"],
               "minConviction": None, "volatilities": ["contracting", "normal", "expanding"], "duringWarnings": "run"},
    "schedule": {"enabled": False, "windows": []},
}
REFUSED_REGIME = "fallback"             # served by the enum, refused by the stage (b2)
HOURS = (0, 23)                         # inclusive: 0 and 23 accepted (b9), 24 refused (b10)
WEEKDAYS = (0, 6)                       # inclusive: 0 and 6 accepted (b9), 7 refused (b11)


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


def validate_activation(activation, schema: dict | None = None) -> list[Finding]:
    """What the stage would say of `activation` (the value of ACTIVATION.activation), offline: the shape against the
    write schema, then every measured rule. Errors only - the stage raised no warning on any probe."""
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
    if schedule["enabled"] and not windows:
        err("ACTIVATION_SCHEDULE_NO_WINDOW", "schedule.windows", "The schedule gate is on and holds no window", "b6")
    soff = "" if schedule["enabled"] else "; the rule holds with the gate off (c3)"
    for i, window in enumerate(windows):
        n = i + 1                                                    # the platform counts windows from 1
        for key, noun, (lo, hi), probes, sentences in (
                ("hours", "hour", HOURS, ("b7", "b10", "b12"),
                 ("choose at least one hour", "an hour is a whole UTC hour from 0 to 23", "each hour is listed once")),
                ("days", "weekday", WEEKDAYS, ("b8", "b11", "b13"),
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
    return out
