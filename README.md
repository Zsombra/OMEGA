# OMEGA

**The BattleGrid Strategy Builder column system: extracted, classified, documented, and
made buildable offline.**

The Strategy Builder lets you define custom report columns — your own data points — that
feed the Strategy Report an intelligence agent reads before it makes a pick. The rules
governing which columns are *legal*, what *maths* each performs, how many *values* one
column actually produces, and how those roll up into a routing decision were scattered
across ten MCP discovery tools and written down nowhere.

This repository extracts the whole contract from the live connector, classifies every
dimension of it, documents the underlying maths, and ships a Python toolkit that validates
a proposed column **before** it touches your account — and a generator that composes whole
strategies from a thesis.

> **The toolkit is read-only by construction.** Nothing in `omega/` calls a BattleGrid
> write tool; it emits a submit-ready payload to `out/` and submitting stays a separate,
> human-initiated act.
>
> **The write path itself is now proven**, exercised by hand against the connector on
> 2026-08-24. A custom table, a full condition set and a from-scratch strategy were all
> written and read back — see [16 · The write path](docs/16-the-write-path.md).
>
> **And on 2026-08-28 the loop closed for GENERATED plans too:** the first
> omega-generated strategy was compiled, applied under explicit per-instance user
> authorization, read back byte-identical to the approved plan, and archived
> immediately (the user's chosen disposition) — id `6a8bca67…`, never bound, never
> deployed. Quota is back to **24/25**.
>
> **The same day's measurement campaign closed the write surface's last unmeasured
> edges** (10 compiles, zero applies): the authorable anchors are exactly
> **5m/15m/1h/4h** (the 13-value schema enum overstates; all four fully measured,
> defaults identical), the BG-14 ranked boundary is **limit 4** (exact bracket —
> realistic ranked universes cannot compile), and catalog-bound enforcement is
> asymmetric (R:R both edges, minAtrPct not at all).
>
> **And on 2026-08-29 the revision loop closed too:** the first omega-generated
> UPDATE was applied under a four-write authorization — restore `6a8bca67`, one
> compile, one apply (`wire_update`, full body from the Thesis, R:R override 1.5 → 2.0,
> nothing else moved), re-archive. Measured on the way: the R:R diff axis is
> `tradeLevelPolicy`, and full-body UPDATEs re-mint section identities in lockstep.
> Both halves of the generated write path — create and revise — are now proven.
>
> **As of 2026-08-29 the authoring-assistant surface exists:** the measured
> vocabulary, the Thesis guardrails, the one-page offline brief, the creation
> registry with its prepare-never-execute checklist, and the conversation
> procedure itself — [20 · The authoring procedure](docs/20-the-authoring-procedure.md).

## Where it stands (2026-11-30, contract 187.1.0, OMEGA v0.22.0)

- **588 metrics** in 14 families, every hint re-read on 2026-11-30 ([01](docs/01-metric-layer.md),
  [02](docs/02-transform-layer.md)); 22 platform section templates and 4 custom ones.
- **A strategy is nine draft axes** (`ACTIVATION` since contract 185.6.0), staged through its draft and committed on
  the player's word. OMEGA pins the six draft tools and twelve authoring tools at 187.1.0
  (`data/contract/_manifest.json`, `writeSurface`).
- **What the stage holds beyond its schema is measured and checked offline**: the activation rules, a schedule that
  lets the strategy decide no bar close, name / tagline / description at 50 / 80 / 500 characters, 256,000 UTF-8 bytes
  a stage, `minRiskRewardRatio` 0.5 to 5, nine authorable main candles
  ([the 2026-11-30 record](docs/plans/2026-11-30-omega-v0-22-0-contract-187-1.md)).
- The release records are in `docs/plans/`, newest last. The block below is the state at contract 108, kept as
  history.

## Where it stood (2026-10-12, contract 108)

- **Conditions are the only entry gate.** Contract 108 removed signal rules, the aggregate-score gate and the
  required-count gate. A strategy is eight draft axes, and its entry gate is a required or verdict-carrying condition
  ([08](docs/08-strategy-generation.md), [09](docs/09-conditions.md)). The signal model (docs 05, 07, 10–13,
  `omega.membership`, `omega.scoring`, `omega.aggregate`) is history, kept importable.
- **The vocabulary is derived from the saved write schema**, not typed: 13 clause operators, 171 metrics (156
  measured, 15 known by name and refused until measured), 17 served transforms (`bandTouch` retired, `levelInteraction`
  unmeasured), the custom section and column arms — `data/derived/condition_vocabulary_108.json`.
- **The column space** is 619 legal atoms / 920 shapes / 8,367 operand-expanded, every one rendered live.
- **What is left needs live reads** (none writes; each is the user's word): the 15 metrics' contracts,
  `levelInteraction`, the per-header operators and hold domain, `list_strategy_vocabulary` at 108 — listed in
  [the 2026-10-12 record](docs/plans/2026-10-12-omega-report-surface-108.md).
- battlegrid-manager pins a tagged OMEGA release and drives the draft lifecycle (stage → read → commit); OMEGA
  itself never calls the platform.

The sections below are the project's history in the order it happened; the numbers in "What the extraction found"
are the August extraction's.

---

## Start here

**[docs/00-mental-model.md](docs/00-mental-model.md)** — the seven layers, end to end.

| | |
|---|---|
| [01 · Metric Layer](docs/01-metric-layer.md) | every metric (588 at 187.1.0; 86 at the August extraction), classified by family, kind, unit, timeframe mode |
| [02 · Transform Layer](docs/02-transform-layer.md) | all 16 transforms: formulas, parameters, null behaviour, spread pools, privilege |
| [03 · Column Compilation](docs/03-column-compilation.md) | how a column becomes output headers; fan-out; chaining; naming |
| [04 · Sections & Budgets](docs/04-section-report-budget.md) | composition rules, timeframe resolution, what actually costs you |
| [05 · Aggregation Math](docs/05-signal-aggregation-math.md) | the scoring derivation and what follows from it *(retired at 108)* |
| [06 · Cookbook](docs/06-cookbook.md) | recipes that compile, and ten traps |
| [07 · Signal Membership](docs/07-signal-membership.md) | which of the 84 signals your report can actually feed — offline *(retired at 108)* |
| [08 · Strategy Generation](docs/08-strategy-generation.md) | compose a complete validated strategy from a thesis — `wire()` is the exact CREATE request, and the critique states the measured execution profile |
| [09 · Conditions](docs/09-conditions.md) | the condition DSL, ambient headers, offline type-checking — and, since 108, the entry gate |
| [10 · Outcome Feedback](docs/10-outcome-feedback.md) | which signals earned their allocation — and when to refuse to say *(retired at 108)* |
| [11 · Signal Scoring](docs/11-signal-scoring.md) | how a raw indicator reading becomes the 0–1 number that gets aggregated *(retired at 108)* |
| [12 · Routing Feasibility](docs/12-routing-feasibility.md) | would this strategy route — and which signals are holding it back *(retired at 108)* |
| [13 · Temporal Spread](docs/13-temporal-spread.md) | the second axis: what survives across time, and what was one instant |
| [14 · Column Space](docs/14-column-space.md) | every table you could build: 488 shapes, 1779 expanded — all of them rendered live, 0 header mismatches — and the 349 nothing has ever used |
| [15 · What the account has built](docs/15-what-the-account-has-built.md) | the audit: not one custom column has ever existed on this account |
| [16 · The write path](docs/16-the-write-path.md) | how to actually write — the schema that refuses its own required key, the first generated plan to compile viable, and the execution surface modelled from measurement |
| [17 · The full sweep](docs/17-the-full-sweep.md) | **1,759 of 1,759** shapes verified live, 0 header mismatches — and the 421 that were never legal |
| [18 · Indicator census](docs/18-indicator-census.md) | which named indicators this platform can build, which it cannot, and **why not** |
| [19 · Is the data correct?](docs/19-is-the-data-correct.md) | the tape and the indicator maths, checked against Hyperliquid rather than against BattleGrid |
| [20 · The authoring procedure](docs/20-the-authoring-procedure.md) | how a session turns intent into a strategy — the vocabulary, the guardrails, the honesty gate, and the per-authorized live loops |
| [21](docs/21-platform-drift-2026-09-05.md) – [24](docs/24-tpo-panel-logger.md) | platform drift records (09-05, 09-09), the vendor skill pack, the TPO panel logger |
| [plans/](docs/plans/) | the re-extraction records since 2026-10-06: the draft lifecycle (v91), conditions-only (108), the condition vocabulary (108), the REPORT surface (108) |

## What the extraction found

| | |
|---|---|
| Metrics | **86** across 10 families |
| *Drift (2026-09-09)* | ***144 live** (contract 54.1.0); SWING_HIGH/LOW renamed to DONCHIAN_UPPER/LOWER, nine TPO metrics added, `entry.levelSource` removed. See [22 · Platform drift](docs/22-platform-drift-2026-09-09.md)* |
| Authorable transforms | **16** |
| Composability matrix | **322 / 1,376 cells legal — 23.4% density** |
| Platform-privileged pairs | **4** (used by preset sections, denied to authors) |
| Platform section templates | 25, spanning 124 columns over 74 metrics |
| Compiler probes | 20, all matching the derived matrix |
| Membership probes | 24, mapping 52 metrics to 17 signal modules |

Seven findings that shape everything:

1. **The metric×transform matrix is a sparse partial function.** `ADX × classifyState` is
   rejected — yet `includeTrendStrength` uses exactly that pair. Some pairs are reserved
   for the platform.
2. **One column ≠ one data point.** `RSI14 × trajectory × window:4` compiles to **5**
   headers. Fan-out, not column count, spends the ~16,000-token report budget.
3. **The aggregation math is an allocation-weighted mean**, reverse-engineered by probe and
   confirmed exactly: `Σ(score×alloc)/Σ(alloc) ≥ gate`. **Tier 0 carries zero weight.**
4. **Timeframe-inert metrics can't sit in a section with a timeframe override** — a
   section-level rule invisible from metric contracts alone.
5. **Signal membership is module-level, and 34 of 86 metrics feed no signal at all** —
   including `VWAP`, `CLOSE_CHANGE`, `TRADES` and every crowd and derived metric. Weighting
   a signal your report can't feed adds to the aggregation denominator and *suppresses*
   your score.
6. **Conditions are advisory, not a gate** — *"they may make you more selective, never
   less."* And three ambient sections (`session-field`, `market-breadth`,
   `reference-pairs`) are referenceable for free, costing nothing against your budget.
7. **There is no realised outcome data to learn from yet.** 23 of 24 agents have never
   evaluated anything; the one with history has 18 closed trades against a platform
   minimum sample of 20. `omega/performance.py` is built and gated accordingly — it
   returns *no* recommendation rather than a confident one drawn from noise.

## Toolkit

```bash
pip install -e ".[dev]"
PYTHONPATH=. python examples/build_section.py
```

```python
from omega.types import Column, CustomSection, Report
from omega.validate import validate_report
from omega.fanout import cost_report, outputs_for
from omega.emit import emit

panel = CustomSection(title="MR Stretch Panel", benchmarkTicker=None, columns=[
    Column(metric="VWAP", transformId="distance", timeframe={"rel": "anchor"}),
    Column(metric="RSI14", transformId="trajectory",
           timeframe={"rel": "anchor"}, window=4, bars="closed"),
])
report = Report(anchor="1h", sections=[panel])

print(validate_report(report).report())   # composability, operands, orderings, chains, budgets
print(cost_report(report).render())       # headers + token cost vs all 7 budgets
emit(report, "mr-panel")                  # -> out/mr-panel.json  (NOT submitted)
```

| Module | Responsibility |
|---|---|
| `omega/contract.py` | load the corpus snapshot |
| `omega/types.py` | pydantic models mirroring the MCP JSON Schemas |
| `omega/validate.py` | offline pre-flight — catches errors without a round-trip |
| `omega/fanout.py` | predict headers, cost the report against every budget |
| `omega/aggregate.py` | the scoring math, `minimum_score_to_route` inversion |
| `omega/membership.py` | predict signal membership offline; flag allocation that can't be fed |
| `omega/conditions.py` | condition DSL builders; type-check clauses against real headers |
| `omega/generate.py` | compose a whole strategy from a thesis; critique it |
| `omega/performance.py` | per-signal edge from realised trades; refuses to rate a small sample |
| `omega/emit.py` | write a validated payload to `out/` — never submits |

## Layout

```
data/contract/     raw extraction (metrics, transforms, templates, categories) + _manifest.json
data/performance/  one real signal-log/outcome pair (parser fixture)
data/derived/      composability matrix, spread graph, type system, privileged pairs,
                   composition rules, compiler probes, aggregate oracle,
                   signal module map
docs/              00–24, plans/ (the re-extraction records)
omega/             the toolkit (`python -m omega.table` drives the column loop)
scripts/           build_corpus.py, build_docs.py, write_manifest.py
examples/          build_section.py, build_strategy.py
tests/             1373 tests, incl. the compiler and membership probes replayed
```

`data/contract/` is raw extracted fact. `data/derived/` is analysis computed from it.
Docs 01 and 02 are **generated** — regenerate rather than hand-editing:

```bash
PYTHONPATH=. python scripts/build_corpus.py && PYTHONPATH=. python scripts/build_docs.py
```

## Verification

```bash
python -m pytest tests/ -q     # 1373 passed (2026-10-12)
```

- 86/86 metrics; all 10 family counts reconcile with the connector
- 21/21 compiler probes: the validator's verdict matches the live compiler
- every predicted header string matches the compiler's `outputs[]` exactly — verified
  against live renders covering **all 16 transforms and all 3 timeframe rels**, which
  corrected **nine** header mispredictions across six captures, and surfaced a silent
  platform failure where colliding headers drop a section from `conditionColumns`
- aggregation matches `simulate_aggregate_score` to the last digit
- spread pools verified self-excluding, and symmetric but for the reference prices: since contract v181 `CLOSE` and
  `LAST` are the base of every spread over another reading, so no other reading lists them as an operand
- all 21 metric-bearing membership probes replay against the offline predictor,
  module-for-module (the two platform-section probes carry no metric list)
- the generated `squeeze-breakout` strategy's predicted membership matches the live
  connector exactly — 18 signals, signal for signal
- the membership map independently reproduces two production strategies' scorecards:
  `EL_ALAMEIN` (32 non-zero allocations) and `MATH-C3` (15)
- generated conditions and `marketReadText` verified against a live
  `preview_strategy_report` render: every clause resolved, both markers referenceable
- the generated condition DAG resolves live — `conditionRef` composes, and the ambient
  context layers cost zero columns

## Caveat

The corpus is a **dated snapshot of a live system** (`data/contract/_manifest.json`). The
connector's own instructions warn that cached capability lists stop being authoritative
after a deployment. Re-run `scripts/build_corpus.py` against a fresh extraction before
trusting the matrix on a changed platform.
