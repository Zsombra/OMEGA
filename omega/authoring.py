"""The authoring surface: what can be said, whether a Thesis says it legally, and
the one-page honest brief (design 2026-08-29). Everything here is DERIVED from the
measured maps and constants, with one exception: MODULE_DESCRIPTIONS, the
plain-language one-liners, which exist nowhere machine-readable and are hand-written."""
from __future__ import annotations

from .execution import (CATALOG_BOUND_ENFORCED, CATALOG_BOUNDS,
                        PLATFORM_EXECUTION_DEFAULTS, SCHEMA_BOUNDS,
                        validate_execution)
from .conditions import NO_ENTRY_CONDITION, entry_gates
from .generate import (AUTHORABLE_ANCHORS, CADENCE_FOR_ANCHOR, EXIT_ROLES, MODELLED_ANCHORS, MODULE_CLAUSES,
                       MODULE_RECIPES, RANKED_LIMIT_MEASURED_MAX, REFUSED_ANCHORS, REGIME_TF_FOR_ANCHOR, Thesis,
                       _build_conditions)
from .preflight import (STAGE_AXES_MAX_BYTES, STAGE_AXES_SENTENCE, STAGE_LIMIT_PROBES, axes_bytes,
                        identity_limit_problems)
from .validate import Finding

# The one hand-written table: what each module's columns measure, in plain language.
MODULE_DESCRIPTIONS = {
    "BOLLINGER": "price position against the volatility bands (%B, width, touches)",
    "CVD": "cumulative volume delta - net aggressor buying vs selling (crypto-only)",
    "FLOW_DIVERGENCE": "perp-vs-spot flow agreement or divergence (crypto-only)",
    "FUNDING": "perp funding rate level and direction",
    "MACD": "MACD momentum: histogram trend and signal-line crosses",
    "MFI": "money flow index (volume-weighted RSI) - reads the 50 midline; its zone column is display-only",
    "MOVING_AVERAGES": "EMA/SMA stack alignment and distance from the SMA200",
    "OPEN_INTEREST": "open interest level and trend",
    "PRICE_STRUCTURE": "swing highs/lows and position within the recent range",
    "REGIME": "the platform's own trend/volatility/momentum regime labels",
    "RELATIVE_STRENGTH": "PPO/ROC momentum relative to the market",
    "RSI": "RSI level, zone and trajectory",
    "STOCHASTIC": "stochastic %K/%D zone and crosses",
    "SUPPORT_RESISTANCE": "distance to structural support/resistance zones",
    "TREND_STRENGTH": "ADX trend-strength filter (carries no direction of its own)",
    "VOLATILITY": "ATR level and expansion/contraction (filter, no direction)",
    "VOLUME": "volume surges, dry-ups and the OBV trend",
}


def _clause_text(c: dict) -> str:
    col = c["column"]["header"]
    if c["op"] == "is":
        return f"{col} is '{c['label']}'"
    if c["op"] == "in":
        return f"{col} in {c['labels']}"
    if c["op"] == "between":
        return f"{col} between {c['low']} and {c['high']}"
    return f"{col} {c['op']} {c['value']}"


def vocabulary() -> dict:
    """The assistant's complete menu - every module, anchor, universe rule and
    execution knob the platform was MEASURED to accept."""
    modules = {}
    for m in sorted(MODULE_RECIPES):
        spec = MODULE_CLAUSES[m]
        modules[m] = {
            "measures": MODULE_DESCRIPTIONS[m],
            "directional": "up" in spec,
            "readings": {k: _clause_text(spec[k]()) for k in sorted(spec)},
            # "signals" (the module's signal ids) retired 2026-10-11: contract 108 removed signal rules
        }
    return {
        "modules": modules,
        # v0.22.0: the nine main candles the stage authors (measured 2026-11-30); `cadence` is None where it was
        # never measured, `modelled` says whether omega's column model was measured on that anchor
        "anchors": {a: {"cadence": CADENCE_FOR_ANCHOR.get(a),
                        "regimeTimeframe": REGIME_TF_FOR_ANCHOR[a],
                        "modelled": a in MODELLED_ANCHORS}
                    for a in AUTHORABLE_ANCHORS},
        "universe": {
            "explicitMaxTickers": 50,
            "rankedMaxLimit": RANKED_LIMIT_MEASURED_MAX,
            "_why": "ranked limit measured 2026-08-28 against BG-14's preview cap for "
                    "the standard report shape; wider reports refuse earlier",
        },
        "execution": {
            "defaults": dict(PLATFORM_EXECUTION_DEFAULTS),
            "schemaBounds": dict(SCHEMA_BOUNDS),
            "catalogBounds": dict(CATALOG_BOUNDS),
            "catalogEnforced": dict(CATALOG_BOUND_ENFORCED),
        },
        "stances": {"ALIGN": "the tape should agree with the direction",
                    "FADE": "the crowd should be leaning the other way"},
    }


DIRECTIONAL_MODULES = frozenset(m for m, s in MODULE_CLAUSES.items() if "up" in s)


def validate_thesis(thesis: Thesis) -> list[Finding]:
    """The guardrails plan() lacks. Each check is a verified footgun or a measured
    bound; nothing here is a style opinion."""
    out: list[Finding] = []
    for m in thesis.modules:
        if m not in MODULE_RECIPES:
            out.append(Finding("error", "THESIS_UNKNOWN_MODULE", f"weights.{m}",
                               f"{m} is not one of the {len(MODULE_RECIPES)} modules - "
                               f"plan() would silently drop it (verified 2026-08-29)"))
    for m, tier in thesis.weights.items():
        if not isinstance(tier, int) or not 0 <= tier <= 3:
            out.append(Finding("error", "THESIS_BAD_WEIGHT", f"weights.{m}",
                               f"allocation tier must be an int 0-3, got {tier!r}"))
    directional = [m for m in thesis.weights if m in DIRECTIONAL_MODULES]
    if len(directional) < 2:
        out.append(Finding("error", "THESIS_TOO_FEW_DIRECTIONAL", "weights",
                           f"only {len(directional)} directional module(s) weighted - "
                           f"below 2, plan() silently emits NO conditions and NO "
                           f"verdicts (verified 2026-08-29)"))
    if thesis.stance not in ("ALIGN", "FADE"):
        out.append(Finding("error", "THESIS_BAD_STANCE", "stance",
                           f"stance must be ALIGN or FADE, got {thesis.stance!r}"))
    if thesis.anchor not in AUTHORABLE_ANCHORS:
        refused = (f"the stage refuses it: \"Timeframe '{thesis.anchor}' is not authorable as a main candle.\""
                   if thesis.anchor in REFUSED_ANCHORS else "it is not a timeframe the stage schema lists")
        out.append(Finding("error", "THESIS_UNMEASURED_ANCHOR", "anchor",
                           f"{thesis.anchor!r} is not authorable - {refused}; the main candles the platform authors "
                           f"are {list(AUTHORABLE_ANCHORS)} (REPORT_TIMEFRAME_NOT_AUTHORABLE, measured 2026-11-30 at "
                           f"187.1.0, {STAGE_LIMIT_PROBES} anchors)"))
    elif thesis.anchor not in MODELLED_ANCHORS:
        out.append(Finding("warning", "THESIS_ANCHOR_MODEL_UNMEASURED", "anchor",
                           f"the stage authors a {thesis.anchor} main candle (measured 2026-11-30 at 187.1.0, "
                           f"{STAGE_LIMIT_PROBES} anchors), but omega's column model - hold ceilings, chain depths, "
                           f"the presets' reports, the cadence - was measured on {list(MODELLED_ANCHORS)} only: read "
                           f"the draft's diagnostics and a report preview before trusting this plan"))
    # v0.22.0: IDENTITY's lengths, which the axis's schema does not declare and the stage holds (measured 2026-11-30)
    for field, length, limit, sentence in identity_limit_problems(
            {"name": thesis.name, "tagline": thesis.tagline, "description": thesis.description}):
        out.append(Finding("error", f"THESIS_{field.upper()}_TOO_LONG" if length else "THESIS_NAME_EMPTY", field,
                           f"{length} characters{' (trimmed)' if field == 'name' else ''}, the limit is {limit}: the "
                           f"stage refuses it in the draft's diagnostics - \"{sentence}\" (measured, "
                           f"{STAGE_LIMIT_PROBES} identity)"))
    sel = thesis.resolved_coin_selection()
    if sel.get("mode") == "explicit" and len(sel.get("tickers", [])) > 50:
        out.append(Finding("error", "THESIS_UNIVERSE_TOO_WIDE", "coin_selection",
                           f"{len(sel['tickers'])} tickers - the schema caps explicit "
                           f"lists at 50"))
    if sel.get("mode") == "ranked" and sel.get("limit", 0) > RANKED_LIMIT_MEASURED_MAX:
        out.append(Finding("error", "THESIS_UNIVERSE_TOO_WIDE", "coin_selection",
                           f"ranked limit {sel['limit']} exceeds the measured BG-14 "
                           f"boundary {RANKED_LIMIT_MEASURED_MAX} - the compile "
                           f"preview refuses above it (measured 2026-08-28)"))
    # THESIS_UNFEEDABLE_REQUIRED retired 2026-10-11 with Thesis.required (contract 108: no signal rules)
    # contract 108: conditions are the only entry gate - a thesis whose generated conditions carry no
    # verdict and no required condition yields a strategy that never trades (the draft's NO_ENTRY_CONDITION)
    try:
        conds = _build_conditions(thesis)
    except ValueError:
        conds = None                    # an unknown exit role; reported just below
    if conds is not None and not entry_gates(conds):
        out.append(Finding("error", NO_ENTRY_CONDITION, "conditions",
                           f"the thesis generates {len(conds)} condition(s) and none is required or carries a "
                           f"verdict - the strategy would never trade (contract 108: conditions are the only "
                           f"entry gate; the draft warns {NO_ENTRY_CONDITION})"))
    for role in thesis.exits:
        if role not in EXIT_ROLES:
            out.append(Finding("error", "THESIS_UNKNOWN_EXIT_ROLE", f"exits.{role}",
                               f"{role!r} is not one of the generated condition roles "
                               f"{list(EXIT_ROLES)} - plan() would refuse it"))
    out += validate_execution(thesis.execution or {})
    out += stage_size_findings(thesis)
    return out


def stage_size_findings(thesis: Thesis) -> list[Finding]:
    """THESIS_STAGE_TOO_LARGE when the axes this thesis plans to would exceed the 256,000 UTF-8 bytes one stage may
    send (omega.preflight.STAGE_AXES_MAX_BYTES): the stage refuses such a call and writes nothing. [] when the thesis
    cannot be planned - its other findings say why."""
    from .generate import plan
    try:
        size = axes_bytes(plan(thesis).axes())
    except Exception:           # an unplannable thesis (unknown module, unread bracket ...) is reported elsewhere
        return []
    if size <= STAGE_AXES_MAX_BYTES:
        return []
    return [Finding("error", "THESIS_STAGE_TOO_LARGE", "axes",
                    f"the plan's axes serialise to {size} UTF-8 bytes of compact JSON, over the "
                    f"{STAGE_AXES_MAX_BYTES} one stage may send: the stage refuses it and writes nothing - "
                    f"\"{STAGE_AXES_SENTENCE}\" (measured, {STAGE_LIMIT_PROBES} bytes). Stage fewer axes per call "
                    f"or shorten the report")]


def brief(p) -> str:
    """The offline deliverable (decision 4, 2026-08-29): everything the user needs
    to judge the thesis, zero live calls. p is a StrategyPlan."""
    t = p.thesis
    findings = validate_thesis(t)
    w = p.axes()
    exits = [c for c in w["CONDITIONS"]["conditions"] if c["exitSide"]]
    lines = [
        f"{t.name}" + (f" - {t.tagline}" if t.tagline else ""),
        f"stance {t.stance} | anchor {t.anchor} "
        f"({CADENCE_FOR_ANCHOR.get(t.anchor, '?')}/"
        f"{REGIME_TF_FOR_ANCHOR.get(t.anchor, '?')}) | "
        f"universe {t.resolved_coin_selection()}",
        "weighted modules: " + (", ".join(
            f"{m}:{tier}" for m, tier in sorted(t.weights.items()) if tier) or "none"),
        "",
        "thesis findings:" + ("" if findings else " none"),
        # Finding.__str__ omits the code; the brief must carry it (the codes are
        # the vocabulary doc 20 explains), so render it explicitly.
        *[f"  [{f.severity}] {f.code} {f.path}: {f.message}" for f in findings],
        "",
        "critique:",
        *[f"  {line}" for line in p.critique()],
        "",
        # contract 108: no SIGNAL_RULES axis (the "84 rules (N weighted)" count went with it)
        f"create draft axes: {len(w)} axes, {len(w['REPORT']['sections'])} sections, "
        f"{len(w['CONDITIONS']['conditions'])} conditions ({len(exits)} exit rules)",
        "entry gate: " + (", ".join(p.entry_gates()) or f"NONE ({NO_ENTRY_CONDITION})"),
    ]
    return "\n".join(lines)
