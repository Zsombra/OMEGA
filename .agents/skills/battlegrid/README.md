# @battlegrid/mcp-server

[![npm version](https://img.shields.io/npm/v/@battlegrid/mcp-server)](https://www.npmjs.com/package/@battlegrid/mcp-server)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

MCP server for [BattleGrid](https://battlegrid.trade) — play crypto prediction games, author trading strategies, and manage intelligence agents from AI agents.

It is a thin, authenticated **stdio proxy** to BattleGrid's remote MCP server (Stripe `@stripe/mcp` pattern — no business logic). It discovers tools, prompts, and resources live from the server and re-exposes them to local MCP clients (Claude Desktop, Claude Code, Cursor). Capabilities are always **discovered live** — this package never hardcodes the tool catalog.

## v32 — MCP SDK v2, both protocol eras, Node 20

**The proxy now runs on MCP SDK v2 and requires Node.js 20 or newer.** That is the whole reason for the MAJOR: SDK v2
supports no older Node, and dropping a supported runtime is a break in how the proxy runs, even though nothing about
how you call it changes.

- **Upstream, it negotiates.** The proxy speaks protocol 2026-07-28 to a server that serves it — BattleGrid does from
  contract v116 — in one `server/discover` round trip, and falls back to the 2025 `initialize` handshake with one that
  does not. No release is needed when the server moves.
- **Downstream, nothing changes.** Your local client connects over stdio as before, every argument but `account` is
  forwarded verbatim, and the announced contract is still read from the upstream handshake.
- **A transient failure is retried on a fresh connection**, and an authentication failure (HTTP 401 or 403) is
  reported at once, read from the HTTP status rather than from the error's wording.

## v31 — the announced contract is read from the server, not declared here

**The package version no longer tracks the server's contract, and no longer claims to.** Through v30 it did: the proxy announced `battlegrid@<package version>` downstream, so the published number was read as the contract a client would reach, and keeping the two in step was a manual release chore. It did not hold — the package sat at `11.0.0` against a deployed contract of `19.3.0` for ten days, `5.1.0` was declared here and never published at all, and four of the last five releases were version bumps carrying no code change.

From v31 the proxy reads the contract version out of the upstream handshake at connect time and relays it verbatim. What a local client reads is therefore what the connected server just announced — correct by construction, on every connection, with no release involved.

**Two versions, two meanings, and they are expected to differ:**

| | What it describes | Where to read it |
|---|---|---|
| Package version | This proxy's own code — a fix here, a dependency bump, a docs correction | `npm view @battlegrid/mcp-server version` |
| Contract version | The server's wire contract, live | The stdio handshake (`battlegrid@<contract>`), or `GET /mcp/version` |

Seeing package `31.x` alongside handshake `battlegrid@33.x` — the package **behind** the contract — is the system working, not a missed release. That is the pair that looks alarming and is not: the contract moved, and no release here was needed. Both numbers are printed to stderr at startup, labelled.

**What this changes for you:** nothing about how you call anything. Upgrading the package no longer waits on a server deploy, and a server deploy no longer strands you on a package that names the wrong contract — reconnect and the announcement follows. **Contract breaking-change notes are no longer keyed to package versions**, since a contract move is no longer a release here; the v11-and-earlier notes below are kept as history, and the live vocabulary is always discovery.

## Contract history — v189 (every trading row names its account; what cannot be marked is absent)

**v189 is MAJOR: three served figures may now be `null`.** BattleGrid gains paper wallets: a wallet of simulated money
an agent can trade on. No tool serves a paper wallet's trade, signal, order, position, block or halt. Every row a
trading tool serves is a real one and says so, and every breakdown tool answers a paper wallet's `teamId` as it
answers an unknown id. No tool is added or retired.

### Retyped output — the reason v189 is MAJOR

- **`netAfterLlmUsd`** is `number | null` in the LLM spend figures of `get_agent_llm_spend` and
  `get_llm_spend_breakdown`, and in `get_account_review_analytics`' rows and totals. It is `null` where a scope nets
  nothing; every scope a tool reads today still serves a number.
- **`openUnrealizedPnl`** in `get_agent_profile` and **`unrealizedPnlUsd`** in `get_public_agent_open_positions` are
  `number | null`: `null` when at least one position is open and none has a usable mark. A book of only unpriced
  positions served `0` before.

A client typed on `number` for any of the three must admit `null`.

### Widened output

- **`list_agent_trades`, `list_signal_logs` and `list_agent_open_orders`**: every row gains `accountKind`
  (`REAL` | `SIMULATED`) and `teamId`, the kind and the wallet of the account the row was made on. Every row served is
  `REAL`.
- **`list_user_active_positions`**: every position gains `accountKind`, and a position's `pricingStatus` admits
  `NOT_MARKED`.
- **The LLM spend figures** gain `offWallet` (`{ ... } | null`, the shape of `agentSpend`): the scope's agents' model
  spend that was recorded on no account, which is a Trade Arena match's decisions. It is served for the account, for
  an agent and for a strategy cohort not narrowed to a team, so `agentSpend` plus `offWallet` is all of their spend.
  It is never subtracted from `netAfterLlmUsd`. It is `null` on a team's scope and on a member row.

### Widened input

- **`list_officer_reviews`**: `teamId` accepts a paper wallet's id. A review is of an agent, not of a trade.

### Changed values — the same schemas serve a different value

- **A Trade Arena match's model spend leaves every `agentSpend` and `netAfterLlmUsd`** and is served as `offWallet`.
  A wallet's net after model spend is its trading result less the model spend of its own trading.
- **A breakdown fact is counted on the team whose account it was made on.** It was counted on the team its agent is
  on now, so an agent's history moved with the agent. `get_cost_economics_breakdown` and `get_llm_spend_breakdown` say
  so in their descriptions.
- **`list_signal_logs` narrowed to a team** lists the signals made on that team's account, for any of the caller's
  agents, including an agent that has since moved to another team.
- **`get_agent_profile`'s `runStatus`** reads the owner's halt on the real venues only: an agent halted on a paper
  wallet reads `active`.

## Contract history — v188 (an agent on a paper wallet trades; its account's open result may be absent)

**v188 is MAJOR: one served figure may now be `null`.** An agent placed on a paper wallet is scanned, decided and
traded on the simulated venue under its own risk settings. No tool is added or retired, and no input changes.

### Retyped output — the reason v188 is MAJOR

- **`openUnrealizedPnlUsd`** on an agent's account risk budget is `number | null` in `get_agent_budget`,
  `reset_agent_drawdown_baseline` and `get_agents_hub`. It is `null` on a paper wallet's account, whose open trades
  carry no venue-marked unrealized result. A client typed on `number` must admit `null`.

### Widened output

- **`get_account_state`**: each of `paperWallets` gains `funds`, `{ asOfMinute, equityUsd, closedResultUsd,
  marginInUseUsd, freeMarginUsd } | null`, read from the wallet's ledger as of its last settled minute and `null`
  before it has settled one. None of the figures counts an open trade's running result.

### Removed refusal

- **Market Grid's agent doors no longer refuse an agent on a paper wallet.** v187.2 answered `AGENT_ON_PAPER_WALLET`;
  the entry is now admitted, paid from the arena wallet, with the agent's game spend held on its own account's budget.
  No schema names the code.

### Changed text

- **`commit_radar_deployment_draft`**'s consequence says a deployment on a paper wallet fires simulated trades on the
  wallet's account. It said the deployment fires nothing until paper wallets trade.

## Contract history — v187.2 (paper wallets are listed and named where a team is)

**v187.2 is MINOR: one served object widens by one key and one input widens by one optional key.** Nothing v187.1
accepted is refused, and no served field is removed or retyped.

### Widened output

- **`get_account_state`** serves `paperWallets` beside `teams`: the caller's paper wallets, each with its id, name,
  revision, status, opening balance and closing time. `teams` stays the teams with a wallet.

### Widened input

- **`list_radar_deployments`** takes an optional `teamId`. A team of the caller's, of either kind, narrows the list to
  its deployments; with none it lists what it listed before.
- **Every Radar tool's `teamId`** accepts a paper wallet's id, and **`commit_agent_draft`**'s `teamId` an open paper
  wallet's. Their descriptions say so. An agent on a paper wallet and a deployment on one are placed, and until v188
  nothing trades them.

## Contract history — v187.1 (a Strategy Officer can propose a strategy's activation policy)

**v187.1 is MINOR: one value is added to the officer's proposal vocabulary, and the served review widens to carry
it.** Nothing v187.0 accepted is refused, and no served field is removed or retyped.

### Widened input

- **A Strategy Officer's proposal may carry `ACTIVATION`** — `{ activation }`, the strategy's whole activation policy,
  both gates, in `stage_strategy_draft`'s own axis shape — beside `CONDITIONS`, `ENTRY`, `TRADE_LEVEL_POLICY`,
  `POSITION_MANAGEMENT` and `REPORT`. A proposal still carries exactly one axis. It is the lever of a regime, an hour
  or a weekday finding, which had none before. The officer submits on its own channel, not through a tool this proxy
  lists; the submit judges the policy with the strategy's own assessment, so a policy the strategy would refuse (a
  schedule gate switched on with no window) is refused `PROPOSAL_INVALID` and nothing is recorded.

### Widened output

- **`list_officer_reviews`**: a review's `proposal.axes` may carry `ACTIVATION`. A strict client validating the
  review must admit the key; `assessment.diff[].axis` has named every strategy draft axis since v185.5.
- **`push_officer_proposal` and `apply_officer_proposal`** stage and commit an `ACTIVATION` proposal as they do every
  strategy axis. The policy decides when every agent bound to the strategy is on duty, in Radar, Market Grid and Trade
  Arena alike; the stored assessment's `impact.boundAgentCount` says how many.

## Contract history — v187.0 (an Arena slot is an agent; its strategy decides when it plays)

**v187.0 is MAJOR: inputs v186 accepted are refused, and served fields are removed or renamed.** An Arena (Market Grid)
deployment lists agents in order, each with its grid-confidence bar. A listed agent is on duty for a session while it
is active and its strategy's activation policy holds at the session's start: the regime gate on the arena's reference
coin at the strategy's own regime timeframe, and the schedule gate at the session's UTC hour and weekday. A slot
carries no condition, and no slot is a default. No tool is added or retired.

### Rejected input — the reason v187.0 is MAJOR

- **`stage_deployment_policy_draft`** accepts one axis, `SLOTS: { slots }`, each slot `{ agentId, minConfidence }`. A
  draft still sending `RULES`, `DEFAULT_SLOT` or `REGIME_ANCHOR` is refused as an unrecognised key.
- **`preview_deployment_resolution`**'s `SLOTS` subject and **`test_generate_deployment_grid`** take slots
  `{ agentId, minConfidence, priority }`. A slot still naming `conditions` or `isDefault` is refused, as is a slot list
  naming an agent twice. Both tools refuse `regimeReferenceCoinId` and `regimeTimeframe`. A `simulatedRegime` stands in
  for the reading of every listed agent whose regime gate is on.

### Reshaped output

- **A served Arena slot** loses `isDefault`, `conditions` and `sessionAvailability`, and its `priority` is never null.
- **Every resolution** loses `regimeUsed`. An on-duty member loses `matchedIsDefault`, and its `matchedSlotPriority` is
  never null. A `RESOLVED`, `IDLE` or `WARMING` resolution gains `duty`: one row per listed active agent, `{ agentId,
  onDuty, activation: { policy, outcome } | null, regimeTimeframe, reading, awaitingReading }`, with `activation` null
  when that agent's strategy's policy could not be read. `WARMING` is served only while a listed agent's regime gate
  awaits a reading that may still land.
- **`get_deployment_policy` and `list_deployment_policies`**: a policy loses `regimeReferenceCoinId`,
  `regimeTimeframe`, `liveRegime`, `anchorTf` and `changePct`, and `anchorTicker` is renamed `regimeReferenceTicker`.
  `get_deployment_policy`'s `authoringContext` loses `sessionOptions`, `regimeReferenceCoinId` and `regimeTimeframe`.
- **`get_deployment_policy_draft` and `list_deployment_policy_drafts`** serve the one `SLOTS` axis.

### Unchanged doors

- **`generate_agent_grid`, `submit_agent_grid` and the Market Grid entry draft's commit** are a person's act: each
  resolves the agent's one slot for its bar, is not judged by the activation policy, and no longer refuses while a
  regime reading lands.

### v187.0.1 — a Radar close-decision record is kept 30 days

- **`get_radar_close_decisions`** keeps a record 30 days after its bar, where it kept 90, so a page ends at the oldest
  bar inside 30 days; its description says so. Nothing is added, removed or retyped.

## Contract history — v186 (a Radar slot is an agent; its strategy decides when it runs)

**v186 is MAJOR: inputs v185 accepted are refused, one tool is retired, and served fields are removed or renamed.** A
Radar deployment lists agents in order, each with its conviction bar. A listed agent is on duty while it is active and
its strategy's activation policy holds: a regime gate and a schedule gate, authored on the strategy's `ACTIVATION` axis
(`stage_strategy_draft`, since v185.5). A slot carries no condition, and no slot is a default.

### Rejected input — the reason v186 is MAJOR

- **`stage_radar_deployment_draft`** accepts one axis, `SLOTS: { slots }`, each slot `{ agentId, minConviction }`. A
  draft still sending `RULES` or `DEFAULT_SLOT` is refused as an unrecognised key.
- **`preview_radar_resolution`**'s `SLOTS` subject takes slots `{ agentId, priority, minConviction }`. A slot still
  naming `conditions` or `isDefault` is refused, as is a slot list naming an agent twice or holding more than ten slots.
- **`preview_agent_radar_deploy` and `deploy_agent_to_radar`** take `minConviction` in place of `slot`; a call still
  sending `slot` is refused.

### Retired tool

- **`get_radar_market_hours`.** The market-hours presets moved to the strategy, with `get_strategy_market_hours`.

### New tools (`mcp:read`)

- **`get_strategy_market_hours`** serves the market-hours presets as UTC hours, for a schedule window of a strategy's
  `ACTIVATION` axis.
- **`preview_strategy_close_coverage`** takes `{ schedule, strategyTimeframe }` and serves how many of that
  timeframe's bar closes over the next 168 hours the schedule lets a deployed agent decide.

### Reshaped output

- **A served Radar slot** loses `isDefault` and `conditions`, and its `priority` is never null. An on-duty row loses
  `isDefault`, and its `slotPriority` is never null.
- **`resolvesNow`** (`get_radar_deployment`, `list_radar_deployments`, `preview_radar_resolution`): `ruleOutcomes` is
  replaced by `activationOutcomes`, one entry per listed active agent, `{ agentId, activation: { policy, outcome },
  holds }`.
- **`preview_radar_resolution`** and the impact of `get_radar_deployment_draft` lose `ruleReadings`, and the preview
  loses `ruleCloseCoverage`.
- **`preview_agent_radar_deploy`**: a coin loses `defaultAgentDisplayName`, and a placed coin's `priority` is never
  null.
- **`list_officer_reviews`**: `proposalSubject` loses the `DEFAULT_AGENT` kind, and a review recorded on a retired
  Radar axis is served with `proposal`, `assessment` and `proposalSubject` null.

### Renamed and removed values

- The idle reason served when every eligible agent's policy was judged and none holds is `ACTIVATION_NOT_MET`, where it
  was `NO_RULE_MATCH`.
- A regime reading's `transition.effect` reads `POLICY_WOULD_HOLD` / `POLICY_WOULD_STOP_HOLDING`, where it read
  `RULES_WOULD_MATCH` / `RULES_WOULD_STOP_MATCHING`.
- A batch deploy's placement `ADD_DEFAULT` and `APPEND_RULE` are replaced by `APPEND_SLOT`.
- A withdraw's `effect` (`get_agent_radar_holdings`, `withdraw_agent_from_radar`) no longer reads `REMOVE_DEFAULT`.
- A `get_radar_activity` journal row written from v186 on serves `slotIsDefault: null`.

## Contract history — v185 (a strategy holds one bracket per direction)

**v185 is MAJOR: an input v184 accepted is refused, and served fields are removed.** A strategy no longer lists stops
and exit plans for the agent to pick a pair from per trade. Each direction holds one bracket — one stop and one exit
plan — and every trade in that direction runs it. Stop kinds and exit plans themselves are unchanged.

### Rejected input — the reason v185 is MAJOR

- **`stage_strategy_draft`**'s `TRADE_LEVEL_POLICY` axis carries `tradeBracket: { LONG: { stop, exitPlan }, SHORT:
  { stop, exitPlan } }`. A draft still sending `tradeLevelMenu`, or a direction still sending `stops` / `exitPlans`, is
  refused as an unrecognised key.
- **`commit_strategy_draft`** refuses an ATR stop outside the strategy's own Floor–Hard stop band, naming
  `tradeBracket.<DIRECTION>.stop.atrMultiple`. Such a stop could never place a trade. Every refusal v184 made of a stop
  or an exit plan still stands.

### Reshaped output

- **`get_strategy`, `archive_strategy`, `restore_strategy`, `commit_strategy_draft` and `get_public_strategy`** serve
  `tradeBracket` in place of `tradeLevelMenu`.
- **`preview_strategy_trade_levels`**' construction serves the bracket's one `stop`, its one `setup` (or `null`) and the
  `refusal` that names the rule skipping it, in place of `stopCandidates`, `setups`, `rejectedPairs` and `counters`.

## Contract history — v184 (one refusal for a coin that is not live)

**v184 is MAJOR: a published refusal loses its details.** No input schema moves, everything v183 accepted is still
accepted, and the refusal for a coin that is not in the catalog does not change.

### Narrowed refusal details — the reason v184 is MAJOR

- **`stage_radar_deployment_draft` and `commit_radar_deployment_draft`** refuse a first deployment on a coin that is
  not live without `details.nextAct`. v183 answered it with `nextAct: "stage"`, but a radar draft is keyed by its coin,
  so no staged value repairs it: choose a live coin instead. Every other validation refusal of those two tools still
  carries `nextAct: "stage"`.

### Narrowed output

- **`propose_entry_decision` and `get_trade_conversation`** no longer list `UNKNOWN_COIN` among the surface error's
  `reasonCode` values. Neither ever served it: an unknown `coinTicker` is refused at the door as `VALIDATION_ERROR`
  naming `coinTicker`, as before.

### Changed text

- **The not-live refusal's message** reads "`<ticker>` is delisted, so nothing new can be deployed on it. Choose a
  live coin." on the two draft tools above, on the diagnostic `get_radar_deployment_draft` serves, and on the per-coin
  refusals of `deploy_agent_to_radar` and `preview_agent_radar_deploy`. Its `code` is unchanged.

## Contract history — v182 (a Developing read states when it was read)

**v182 is MAJOR: a published output field is removed.** No input schema moves, and everything v181 accepted is still
accepted.

Since v175 a Developing read decides on the higher-timeframe bar as it stood at one minute: the decided bar's final
minute on a decided bar, the newest folded minute at the latest values. v182 serves that minute as the read's
**cut-off**: an ISO instant, the close of the newest source minute folded into the bar in progress. On a decided bar
that is the decided bar's close.

### Removed output — the reason v182 is MAJOR

- **A condition outcome loses `developingRead` and serves `developingAsOf` in its place.** `developingAsOf` is the
  cut-off of the outcome's Developing reads, the earliest across its operands, or `null` where it read no bar in
  progress. This applies wherever an outcome is served: `preview_strategy_report`'s detailed
  `authoring.conditionOutcomes`, `get_radar_close_decisions`, `list_gate_blocks`, `preview_radar_resolution` and
  `get_agent_coin_qualification`. Read `developingAsOf !== null` where you read `developingRead`. It is narrower:
  a Developing column that read a bar its own close completed, and a fixed-horizon change (`chg4h` on a `1h`
  strategy), read no bar in progress and serve `null`. A record written before v182 serves `null`.
- **The authoring inventory keeps `developingRead`.** On a report condition column, a scalar vocabulary entry and an
  anchor relation it still states which bar a header reads, before anything is read.

### Added output

- **`get_signal_log` and `get_public_agent_signal_log_detail`:** each condition outcome serves `developingAsOf`,
  `null` on a row written before v182.
- **Every trade condition register** serves `developingAsOf` on each condition, beside `provisional`.
- **A rendered section column** serves an optional `asOf`, present only where a row it renders read a bar in progress:
  the earliest cut-off across its rows. This is served by `preview_strategy_report`, `get_market_context`,
  `get_context_sources_preview`, `get_context_source_full_preview` and the signal logs' stored report.

### Changed text

- **The trade condition glossary** defines `developingAsOf`, and **the report columns glossary** defines `asOf`. Both
  warn that volume and range on a bar in progress cover only the part of it elapsed by the cut-off.

## Contract history — v181 (price is the base of every spread over another reading)

**v181 is MAJOR: a spread that takes a reference price as its second side over another reading is refused.** No
schema moves, and every other column is accepted as v180 accepted it.

`spread` computes `base − operand`, so the base decides the sign. Price compared with another reading is now always
the base, so "price above the level" reads positive in every such column, and one question has one stored form.

### Rejected input — the reason v181 is MAJOR

- **A reference price is never the plain operand of a spread whose base is not one.** `EMA20 × spread(CLOSE)`,
  `PRIOR_TPO_VAH × spread(CLOSE)`, `EMA20 × spread(LAST)` and `HL2 × ema(34) × spread(CLOSE)` are refused with
  `VALIDATION_ERROR` / `REPORT_COLUMN_OPERAND_UNSUPPORTED` on every surface that builds a report column.
- **The refusal names the form to write, where the server admits it at the column's rung:** `CLOSE × spread(EMA20)`,
  `LAST × spread(EMA20)`, or `CLOSE × spread({ metric: HL2, transformId: ema, window: 34 })`. Where no such form is
  admitted (a session-profile level off the anchor rung, or `LAST` off the anchor), it names none.
- **Still accepted:** `CLOSE × spread(LAST)` and `LAST × spread(CLOSE)` (two reference prices keep both orders), and an
  average of price as an operand (`{ metric: CLOSE, transformId: ema, window: 34 }`).

### Narrowed output

- **`get_metric_construction_hints`' plain spread operand lists drop `CLOSE` and `LAST`** for every base that is not
  a reference price: `spreadOperands`, `spreadOperandsOffAnchor`, and each chained `spread` outer's `operands`. The
  averaged lists (`spreadAverageOperands*`) are unchanged.

### Moved stored columns

- **The stored `PRIOR_TPO_{VAH,POC,VAL} × spread(CLOSE)` columns are now `CLOSE × spread(PRIOR_TPO_*)`**, headed
  `close_pTpo{VAH,POC,VAL}_spread`. The conditions that read them flipped their operator and mapped their threshold, so
  they pass on the same bars. A condition naming `pTpo{VAH,POC,VAL}_close_spread` is refused as an unknown header.

## Contract history — v179 (radar tools name a coin by its ticker)

**v179 is MAJOR: fifteen radar tools rename the input that names a coin, and two reshape their result.** Nothing else
moves, and every other tool accepts what v178 accepted.

A radar tool that addresses a coin now takes the coin as the player names it — its ticker or exchange symbol, in any
case (`SOL`, `AAPL`, `kPEPE`) — and the server resolves it. No `get_coin_metadata` read comes first. A HIP-3 coin's
id is not its ticker (`xyz_aapl` for `AAPL`), so a guessed id used to fail on those coins.

### Rejected input — the reason v179 is MAJOR

- **`coinId` is refused; name `coinTicker`.** On `get_radar_deployment`, `pause_radar_deployment`,
  `resume_radar_deployment`, `delete_radar_deployment`, `preview_radar_resolution`, `get_radar_activity`,
  `get_radar_activity_summary`, `get_radar_close_decisions`, `stage_radar_deployment_draft`,
  `get_radar_deployment_draft`, `commit_radar_deployment_draft` and `discard_radar_deployment_draft`. Every input is
  strict, so a call still naming `coinId` is refused as an unrecognized key.
- **`coinIds` is refused; name `coinTickers`.** On `preview_agent_radar_deploy`.
- **Each entry names `coinTicker`.** Each `deploy_agent_to_radar` coin and each `withdraw_agent_from_radar` holding.
- **A coin the platform does not list is refused naming its field.** A list resolves whole, so one unknown ticker
  refuses the call, and two spellings of one coin in one list are refused as a repeat.
- **Name the coin on `commit_radar_deployment_draft` exactly as on the draft read.** The approval a player sees pairs
  the two by the value you named.

### Reshaped output

- **`stage_radar_deployment_draft` and `discard_radar_deployment_draft` name `coinTicker`** — the coin's canonical
  ticker — in place of `coinId`. Every other radar output keeps `coinId`.

### Added output — officer runs only

- **A Radar target in the officer's review context serves `coinTicker`** beside `teamId` and `coinId`. Only
  BattleGrid's officer runs read that context; no connected client is offered `get_officer_review_context`.

### Changed text

- **`get_agents_hub`** tells you to pass a radar row's `symbol` as `coinTicker`, with its `teamId`, to
  `get_radar_deployment`.

## Contract history — v183 (a stop's ATR distance is stated once; every trade-level verdict names its dial)

**v183 is MAJOR: two fields leave one tool's output.** No input schema moves, and everything v182 accepted is still
accepted.

### Removed output — the reason v183 is MAJOR

- **`preview_strategy_trade_levels`: a setup row no longer carries `stopLossDistanceAtrMultiple`, and a refused pair
  no longer carries `slDistanceAtrMultiple`.** A stop's distance in ATR is stated once, on its stop row:
  `stopCandidates[].distanceAtrMultiple`, the multiple its verdict was judged at. To read a setup's or a pair's, find
  the stop row whose `method` and `price` match its `slMethod` and `slPrice`. The distance in percent
  (`slDistancePct`) is unchanged, and a refused pair is now exactly the `RrRejectedPair` the signal logs serve.

### Changed text

- Every trade-level verdict, stage and reason is described by one meaning that names the dial recovering it. A stop
  refused `BELOW_FLOOR` names `minStopLossAtrMultiple`, `ABOVE_CEILING` names `maxStopLossAtrMultiple`, and
  `ABOVE_STRUCTURAL_CEILING` states that no dial recovers it. A refused pair's `RISK_REWARD_TOO_LOW` names
  `minRiskRewardRatio`. A nearest level's `WRONG_SIDE` states that it is refused only when none of its kind sits beyond
  the entry, at its own reading.
- A refused pair's `computedRR` states its three decimals, and the preview's `rejectedPairs` states that
  `TARGET_LEG_BELOW_ORDER_FLOOR` never appears there. No served value moves.

## Contract history — v176 (a strategy is private or published)

**v176 is MAJOR: one enum member leaves served outputs, and two public reads are reshaped.** No input schema moves,
and everything v175 accepted is still accepted.

A strategy now has two visibilities. `UNLISTED` is private: it has no page and no name on any public read, and its
agents' public signal logs say nothing of it. `PUBLIC` is published: its page carries the whole strategy, which is
what a fork copies, and its agents' public signal logs carry its reasoning. `PROTECTED`, which published a strategy
with its reasoning withheld, is gone, and so is the plan entitlement that gated it.

### Narrowed output — one reason v176 is MAJOR

- **A strategy's `visibility` is `UNLISTED` or `PUBLIC`.** `get_strategy`, `list_strategies`, `archive_strategy`,
  `restore_strategy` and `commit_strategy_draft` no longer serve `PROTECTED`.
- **The strategy reference a public read names has two arms:** `{ visibility: "PUBLIC", id, name }` and
  `{ visibility: "UNLISTED" }`. It is served by `get_agent_explorer` and `get_public_agent_signal_log_detail`;
  `get_public_strategy_library`'s row `ref` is the `PUBLIC` arm alone.

### Reshaped output — the other reasons

- **`get_public_strategy` is one object and carries the strategy in full.** It has no `visibility`: the read serves
  published strategies only, and a private or unknown id is not found. Beside the identity it now serves
  `marketReadText`, `conditions`, `sections` in the shape `get_strategy` serves (a custom section with its subject,
  note and columns), `entry`, the trade-level policy (`minAtrPct`, `minStopLossAtrMultiple`,
  `maxStopLossAtrMultiple`, `minRiskRewardRatio`, `tradeLevelMenu`) and the thirteen exit-policy fields.
  `sectionTitles` names each section's kind, key and title in order; `columnContracts` carries the contract of every
  custom section's columns, positional over the custom sections; `forkable` stays. It carries none of its owner's
  agent or position counts. A client that discriminated on `visibility`, or whose decoder closes the object, refuses
  this read.
- **`get_public_agent_signal_log_detail` says nothing of a private strategy outside `reasoning`.** Removed from the
  common shape: `candidateLevels`; `reasoning` on `pipeline.decision` and on `linkedEntryDecision`;
  `closeTriggerConditionKey` on `pipeline.outcome`; `setupOptions` on `pipeline.attempt`; and every key of a reason
  detail except its six figures (`atrPct`, `minAtrPct`, `closestSlDistancePct`, `minSlDistancePct`, `bestRiskReward`,
  `minRiskReward`). The `FULL` arm of `reasoning`, served exactly when the recorded strategy is `PUBLIC`, gains
  `decisionReasoning`, `setupOptions`, `candidateLevels`, `rrRejectedPairs` and `closeTriggerConditionKey`. Under a
  private strategy, or none recorded, the arm is `WITHHELD` and the detail carries the trade alone: direction,
  conviction, chosen levels, execution and outcome. `get_signal_log`, the owner's read, is unchanged.

### Changed text

- **The notice that another player's prose is data** now also names a published strategy's description and its custom
  section titles and notes. It is carried by `get_public_strategy_library`, `get_public_strategy` and `fork_strategy`.
- **`fork_strategy`, `get_public_strategy`, `get_public_strategy_library`, `get_agent_explorer` and
  `get_public_agent_signal_log_detail`** describe the two visibilities.

## Contract history — v175 (a Developing read decides at the decided close)

**v175 is MAJOR: a published output vocabulary gains a member.** No input schema moves, and everything v174
accepted is still accepted. Authoring now accepts compositions v174 refused.

A **Developing read** is a column selecting Developing above the strategy timeframe, or a change over a horizon above
it (`chg4h` on a `1h` strategy, `oiRegime` on a `15m` one). On a decided bar it is now read as the higher-timeframe bar
stood at the decided bar's final minute, so the radar close step, the trade evaluation and the exit sweep all read
one value for that bar. At the latest values it is the latest bar in progress.

### Widened output — the reason v175 is MAJOR

- **`FORMING_CANDLE` joins the per-bar families a decision's missing data names.** It is the higher timeframe's bar
  in progress, read at the decided bar's final minute. A decision waits on it while it is `ABSENT` and misses naming
  it when it is `GONE`. It is served wherever a shortfall's family is: `get_signal_log`,
  `get_public_agent_signal_log_detail`, `list_gate_blocks`, `get_radar_close_decisions`,
  `get_agent_coin_qualification` and `preview_radar_resolution`. A client whose decoder closes the family enum refuses
  these reads.

### Widened acceptance

- **`stage_strategy_draft` and `commit_strategy_draft` accept a verdict-carrying condition and an exit rule over a
  Developing read**, and a column turning Developing under one. `CONDITION_VERDICT_READ_ILLEGAL` is no longer raised,
  and `CONDITION_EXIT_READ_ILLEGAL` now names only a closure no completed bar moves.
- **Still refused:** a hold over more than one bar, or a sequence step, over a Developing read (`DEVELOPING`).

### Changed values — the same schemas serve a different value

- **A Required condition decided by a Developing read gates as evaluated.** It passes on `TRUE` and blocks naming its
  `FALSE` or `UNRESOLVED`, where it used to block as `UNRESOLVED` whatever it read. This moves what
  `list_gate_blocks` records, what `get_agent_coin_qualification` judges, and which picks a Market Grid entry is
  offered.
- **`get_strategy_column_contract`'s `anchorRelation`** for a Developing column above the anchor serves `readSummary`
  "Includes the bar in progress, read at each strategy close." and `readCost` "Holds one close.".

### Changed text

- **The rendered report sections' `bars` description** restates `Developing`: the higher-timeframe bar still in
  progress, as it stands at each close of the strategy bar. This is served by `preview_strategy_report`,
  `get_market_context`, `get_context_sources_preview` and `get_context_source_full_preview`.

## Contract history — v169.2 to v169.4 (one win-rate rounding; every realized figure exact)

**All three are MINOR: the same schemas serve different values.** No input moves, no output narrows, and nothing
v169.1 accepted is refused. Round money to the cent, and a percent to the decimals you want, when you display it.

### Changed values — the same schemas serve a different value

**v169.2 — every closed-trade win rate rounds once.** Wins × 1000 ÷ closed trades, to whole thousandths, served as a
one-decimal percent or the equal three-decimal fraction.

- **`get_agent_explorer`'s `winRatePercent`** on `entries[]`, `stats` and `aggregations.modelVendors[]` is a
  one-decimal percent: 2 of 3 serves `66.7`, where it served `67`.
- **`get_agent_profile`'s `tradeWinRatePct`** is a one-decimal percent: 2 of 3 serves `66.7`, where it served
  `66.66666666666666`.
- **`get_public_agent_signal_performance`'s `winRatePercent`** multiplies before it divides: 201 of 400 serves `50.3`,
  where it served `50.2`.
- **`get_signal_log`'s `log.trackRecord` READY rows' `winRate`**, for a thesis written after the deploy: 201 of 400
  serves `0.503`, where it served `0.502`. A stored record keeps the value its model read.

**v169.3 — the remaining realized figures are exact.** Each serves the exact 8-decimal realized sum where it served
whole cents: trades of `12.345` and `-4.10` serve `8.245`, where they served `8.25`.

- **`get_agent_llm_spend` and `get_llm_spend_breakdown`**: `realizedNetUsd` and `netAfterLlmUsd`, pooled and per
  member. Net after LLM is the exact net less the platform spend rounded once to cents. The
  `LLM_SPEND_FLIPS_NET_AFTER_LLM` highlight is decided on, and valued at, that served figure.
- **`get_account_review_analytics`**: `agents[]` and `totals` `realizedNetUsd` and `netAfterLlmUsd`.
- **`get_agent_review_analytics`, `get_agent_review_slices` and `get_review_slices_breakdown`**: every row's
  `realizedNetUsd`, and the coin rows' `feesUsd`.
- **`list_agent_trades`'s `summary.netPnlUsd`**, **`list_strategies`' `viewerPerformance.realizedPnlUsd`** and
  **`get_public_strategy_library`'s `rows[].performance.realizedPnlUsd`**. The library's `TOP` order now separates
  cohorts less than a cent apart.

**v169.4 — one closed-trade rollup.** Averages are the exact mean of the total, and best and worst are the persisted
amounts.

- **`get_agents_hub`'s `roster[].closedTrades` and `get_agents_portfolio_pnl`'s `agentTrades[].closedTrades`**:
  `avgNetPnlUsd` is the exact mean of `totalNetPnl` over `closedTradeCount`, and `bestNetPnlUsd` / `worstNetPnlUsd`
  are the persisted amounts. Trades of `5.678, -2.5, 0, 1.004` serve `1.0455`, `5.678` and `-2.5`, where they served
  `1.05`, `5.68` and `-2.5`.
- **`performance.avgPnl`** on `list_intelligence_agents`, `get_intelligence_agent` and the receipts that carry the
  agent record (`activate_intelligence_agent`, `archive_intelligence_agent`, `commit_agent_draft`): 8 decimals, no
  longer the database's binary-float average (`0.6666666666666666` serves `0.66666667`).
- **`get_agent_profile`'s `avgNetPnl`**: the same mean.

### Changed text

- **`get_agent_llm_spend` and `get_llm_spend_breakdown`** (v169.3) say each spend figure is rounded once to cents,
  and the realized net and net after LLM are exact.

## Contract history — v169 (one exact rule for realized net; the hub's per-agent average is gone)

**v169 is MAJOR: one published output loses a field.** No input moves, and nothing v168 accepted is refused.

### Removed output — the reason v169 is MAJOR

- **`get_agents_hub` no longer serves `summary.avgPnlPerAgentUsd`.** It was a lifetime average per agent, rounded
  differently from the fleet's. Read `get_agents_portfolio_pnl`'s `avgRealizedNetPnlPerAgentUsd`, the one per-agent
  average, over the period you ask for.

### Changed values — the same schemas serve exact values

Realized trade money is now summed by one rule: exact at the persisted 8-decimal scale, never rounded to the cent on
the server. Round to the cent yourself when you display it.

- **`get_agents_hub`'s `summary.totalRealizedNetPnl`** — the roster's lifetime realized net, now described as
  all-time. Rows of `-100` and `30.555` used to total `-69.44`; they now total `-69.445`.
- **`get_agents_portfolio_pnl`'s `realizedNetPnlUsd`, `avgRealizedNetPnlPerAgentUsd` and every `agentTrades[]`
  `realizedNetPnlUsd`** — they served whole cents and now serve the exact values. The fleet's `LIFETIME` realized net
  equals `get_cost_economics_breakdown`'s `ACCOUNT` pooled `netPnl` at `LIFETIME`. An agent's figure may print one
  cent from the others' total, and from its own `agents[]` `pnlUsd` when it sits exactly on a half cent.

## Contract history — v156 (a crowd reading no bar can serve is not a condition; trades name their config version)

**v156 is MAJOR: writes v155.1 accepted are refused, and one published result narrows.** No input schema moves.

### Refused input — the first reason v156 is MAJOR

- **A condition on a crowd reading no decided bar can serve is refused**, entry or exit, with `VALIDATION_ERROR`
  and authoring code `CONDITION_OPERAND_UNSERVABLE`. Two readings are refused:
  - a live crowd header: the eight `…Live` crowd codes (`pickLive`, `upBiasLive`, `crowdAccLive`, `captRateLive`,
    `upLeanZLive`, `upExcessZLive`, `captExcessZLive`, `accEdgeZLive`), written before the game's candle closes;
  - any crowd header on a main candle no Market Grid time range settles on.
- **Where it refuses:** every strategy write (`commit_strategy_draft`, `restore_strategy`, `fork_strategy`,
  `apply_officer_proposal`) and the radar deploy, rebind and preflight checks (`deploy_agent_to_radar`,
  `commit_radar_deployment_draft`, an agent rebind through `commit_agent_draft`, `preview_radar_resolution`,
  `preview_agent_radar_deploy`, `propose_entry_decision`). Reports and prompts still read those columns.

### Narrowed output — the other reason

- **`preview_strategy_report`'s `authoring.conditionColumns` no longer lists the refused headers**, so the same
  `detail: "detailed"` request returns fewer condition columns.

### Widened acceptance

- **A settled crowd exit rule is accepted and deployable.** An exit rule on a settled crowd reading (for example
  `upLeanZ`) now carries the exit role and deploys on a radar slot. Each decided bar reads the sessions settled at
  or before its close. A coin with no Market Grid cell in that window, or no settled session, leaves the rule
  unread, so it never fires. Exit rules on the four convergence readings (`FLOW_ALIGN`, `SMART_RETAIL`,
  `CAPTAIN_CONF`, `CONFIDENCE`) are still refused on the exit lane.

### Widened output

- **Trades trace to a config version.** `configVersion` is added to `get_agent_explorer`'s entries (a number, the
  agent's current config version), and to `get_public_agent_open_positions`, `get_public_agent_realized_trades`,
  `get_trade_chart` and `get_public_agent_trade_chart` (`number | null`, the version the trade's decision names).
- **A firing condition exit records the crowd it read.** The condition-exit evidence on `get_signal_log` and
  `get_public_agent_signal_log_detail` gains `crowdSettledAt` (`string | null`).

### Changed values — the same schema serves a different value

- **A settled crowd header's `conditionHold.refusal` reads `HISTORY`** where it read `NOT_REWINDABLE`. A hold over
  it still counts one bar.

### Re-worded text

- The `preview_radar_resolution`, `propose_entry_decision` and `restore_strategy` descriptions state that an exit
  rule deciding nothing else is read by the exit sweep.

## Contract history — v155 (every breakdown section serves its highlights)

**v155 is MAJOR: every breakdown envelope gains a required field.** Inputs are unchanged.

### Reshaped output — the reason v155 is MAJOR

- **Every breakdown envelope carries `highlights`.** This covers the agent and breakdown doors of Cost Economics,
  LLM spend, pipeline blocks, review slices, conditions, Entry Discipline, Decision Quality and Conviction
  Calibration.
  - `highlights` is the section's server-computed findings, in policy order, empty when none fires.
  - Each finding is `{ policy, kind, subject, value, sampleSize }`.
  - `kind` is one of `LARGEST_CONTRIBUTOR`, `PULLS_PARENT_NEGATIVE`, `DEVIATION`, `NEGATIVE_EDGE` or `HALTED`.
  - `subject` is an agent, a brain row (agent and model) or a condition row (strategy, revision, condition, and
    whether you may open that strategy).
  - `value` is the figure the policy read, in the policy's unit, and `sampleSize` is its population (null for a halt).
  - A highlight fires only above its section's readiness gate. Entry Discipline serves an empty list.
  - A strict client validating the envelope must admit the field. Nothing else moves.

## Contract history — v154 (Decision Quality and Calibration compare agents and models, in R)

**v154 is MAJOR: two published outputs are reshaped and lose fields.** Two tools are added.

### Reshaped output — the reason v154 is MAJOR

- **`get_agent_decision_quality` answers the brain comparison envelope.** It carries `scope`, `window` (the evidence
  window), `anchor` (`DECIDED`), `minSampleSize` and `rows`.
  - There is one row per model the agent's decisions ran on, never pooled. Each row carries `agent`, `model`, and
    `isCurrentModel`.
  - `rank` is 1-based among the ready rows; it is `null` below the gate.
  - `figures` is the old figure set without `windowDays`.
  - The exit block gains `unmeasuredCount`, `meanExitR`, `meanGrossR` (the ranking figure) and `grossOfCosts`.
  - Read the row with `isCurrentModel`.
- **`get_agent_conviction_calibration` answers the same envelope** with `anchor` `CLOSED`.
  - `figures` loses `windowDays` and gains `brierScore`, the ranking figure, where lower is better.
  - Every band and deployment-rule group loses `averageNetPnlUsd` and gains `averageGrossR`, with `rTradeCount`.
    Compare groups in R, not dollars.

### Added tools

- **`get_decision_quality_breakdown` and `get_conviction_calibration_breakdown`** serve the same envelopes. They take
  `{ teamId?, strategyId?, fromRevision?, toRevision?, agentId? }`, for the account, one team, or a strategy cohort
  narrowed to a team or an agent. The result has one row per (agent, model) and takes no period and no grouping.

## Contract history — v153 (strategy revision cohorts and one evidence window)

**v153 is MAJOR: published outputs lose fields, one tool's input is replaced, and a finding input is narrowed.** Three
tools are added.

### Refused input — one reason v153 is MAJOR

- **`get_agent_entry_discipline` takes `{ agentId }` alone.** `windowStartAt` and `windowEndAt` are refused. The read
  covers the evidence window, the last 90 days ending at the read.
- **`submit_officer_review`'s CONDITION finding requires `strategyId` and `strategyRevision`**, copied from the
  `get_agent_conditions` row it cites. A finding naming no row of the agent's condition evidence is refused.

### Reshaped output — the other reason v153 is MAJOR

- **`get_agent_entry_discipline` answers the scoped-section envelope `{ entryDiscipline }`.** Its `adoption` is one
  row per strategy revision the decisions were read under, and it gains `unstampedDecisions`.
- **`get_agent_review_analytics` drops `condition`.** Cited conditions are `get_agent_conditions`' rows, keyed by
  strategy revision. Its flat window fields give way to `window`.
- **Every breakdown envelope's `window` gains `policy`.** It is `PERIOD` or `EVIDENCE`.
- **Every breakdown envelope's `scope` gains a `STRATEGY` arm.** The arm carries the cohort, every stored revision
  with the axes it changed, and an optional team or agent narrowing.
- **The pipeline blocks figures' `railRefusals` and `halt` are nullable.** They are null at a strategy scope. The
  figures gain `unstampedBlocks`.

### Added tools

- **`get_agent_conditions`** and **`get_conditions_breakdown`** serve one row per (strategy, revision, condition key):
  the checklist verdict against what each citing decision became.
- **`get_entry_discipline_breakdown`** serves Entry Discipline at a strategy cohort.
- **`get_pipeline_blocks_breakdown`** also accepts a strategy cohort. It then serves only the conditions stage.

## Contract history — v152 (LLM spend, pipeline blocks and the review's market slices are scoped sections)

**v152 is MAJOR: two published outputs lose fields, and one tool refuses a call it used to answer.** Six tools are
added.

### Reshaped output — one reason v152 is MAJOR

- **`get_agent_review_analytics` drops `llm`, `railRefusals` and `halt`.**
  - LLM spend and net after LLM are now `get_agent_llm_spend`'s.
  - Rail refusals and the current halt are now `get_agent_pipeline_blocks`'.
  - Both read over a period. The review's window, slices and conditions are unchanged.
- **`get_account_review_analytics` serves `window` in place of `windowDays`.** `window` holds `period` and ISO `startAt`
  and `endAt`.
  - Each row's figures cover that window, over the agents counted on My Agents. Realized net, fees, spend, net after
    LLM and closed trades count the closes in the period; win rate counts the trades decided in it.
  - Each row's `halt` gains `kind: 'AGENT'`.
  - `totals` are the account's own pooled figures, not the sum of the rows.

### Refused input — the other reason v152 is MAJOR

- **`get_account_review_analytics` requires `period`** (`24H`, `7D`, `30D` or `LIFETIME`). A call naming none is
  refused as `VALIDATION_ERROR`. Pass `30D`, the period the Strategy Officer reads.

### New refusal

- **`list_gate_blocks` answers not found** for an agent you cannot access, or for a platform agent that is no longer
  active. It used to serve an empty page.

### Added tools

Each is a scoped-section envelope, in the shape v150 gave Cost Economics. The agent doors take `{ agentId, period }`
and the breakdown doors `{ teamId?, period, groupBy? }`.

- **`get_agent_llm_spend` / `get_llm_spend_breakdown`:**
  - spend by billing mode and in total;
  - realized net and net after LLM;
  - at the account, the spend recorded with no agent.
- **`get_agent_pipeline_blocks` / `get_pipeline_blocks_breakdown`:**
  - gate-block groups by stage;
  - rail refusals;
  - the agent's halt, or the count of halted agents.
- **`get_agent_review_slices` / `get_review_slices_breakdown`:** the market figures of the decisions made in the
  period — overall, and by regime, hour, weekday and coin.

## Contract history — v151 (an arena entry is sealed until lock; from lock its author and reasoning are public)

**v151 is MAJOR: one published output drops three fields.** Nothing a client sends is refused that v150 accepted.

### Reshaped output — the reason v151 is MAJOR

- **`get_market_grid_player_grid` names the entry's author and carries its author's reasoning.** It drops
  `agentConfidence`, `agentConfidencePercent` and `agentReasoning`, and gains `entrySource` (who authored the current
  picks: a deployed or requested agent, the Commander, the Commander with the player, an MCP client, the player by
  hand, or a dice roll) and `reasoning` — the agent's decision or the Commander's or client's rationale, with a
  confidence and one reasoning per current pick, or `null` when no record describes the picks. A client reading the
  dropped fields gets nothing.

### Widened output

- **`get_market_grid_results`' leaderboard entries carry `entrySource`.**
- **An agent's reasoning lists its picks.** The `AGENT` arm of an entry's `reasoning` gains `picks`, one per current
  pick in position order, in `list_my_market_grid_entries` and `get_my_market_grid_entry` as well as the player grid.

### Changed text

- **`stage_market_grid_entry_draft` says the `RATIONALE` is published.** Once the session locks, every player sees
  it beside the grid. Before lock, no other player can read an entry's picks or reasoning, and the lobby's per-coin
  crowd split stays empty for an open session.

## Contract history — v150 (Cost Economics is one scoped section: account, team or agent, over a period)

**v150 is MAJOR: one published tool now requires an input it did not, and its output is reshaped.** One tool is added.

### Refused input — one reason v150 is MAJOR

- **`get_agent_cost_economics` requires `period`** beside `agentId`: one of `24H`, `7D`, `30D` or `LIFETIME`, the
  trailing span ending at the read. It used to read a fixed 90-day window. A call naming only `agentId` is refused
  as `VALIDATION_ERROR`. Pass a period; `30D` is the longest span inside the old window.

### Reshaped output — the other reason v150 is MAJOR

- **`get_agent_cost_economics`' `economics` is the scoped-section envelope.** It carries `scope`
  (`{ kind: 'AGENT', agentId }`), `window` (`period`, ISO `startAt` — `null` for `LIFETIME` — and `endAt`), `groupBy`,
  `pooled`, `members` and `quietMemberCount`. The `rows`, `totals` and `costErodedCount` that sat at the top of
  `economics` now sit under `economics.pooled`. `windowDays` is replaced by `window`. `unreconciledCount` is removed:
  a closed position can no longer lack its money, so every close in the window is counted in its outcome's row.

### Added tools

- **`get_cost_economics_breakdown`** serves the same envelope for your whole account, or for one of your teams when
  `teamId` is given, over a required `period`. `groupBy` may be `TEAM` or `AGENT` for the account and `AGENT` for a
  team; anything else is refused as `VALIDATION_ERROR`. `members` lists each member with a close in the window, each
  with its own figures in the pooled shape, and `quietMemberCount` counts the members that had none. A team that is
  not yours answers not found.

## Contract history — v146.14 (market-structure pivots are LuxAlgo's `leg()` exactly)

**Nothing refused at v146.14 that v146.13 accepted at the shipped lookback cap.** One MINOR moves served values and
widens one served maximum behind unchanged schemas. No tool, field or enum member is added or removed, and no schema
hash moves.

### Changed values — the same schema serves a different value

- **A market-structure pivot is decided by the bars after it alone, as LuxAlgo's `leg(size)` does.** A high of
  length n is a pivot when it is above every high of the n bars after it, and a low when it is below every low of
  them. The bars before it are not read, so a pivot that an earlier, more extreme bar within n hid under v146.13 is
  now recorded. `*_STRUCTURE_EVENT`, `*_STRUCTURE_TREND`, `*_STRUCTURE_LEVEL`, `EQH` and `EQL` can read differently
  from v146.13 on the same bars. The swing-fractal metrics keep their two-sided pairs.

### Depth need — what a column reads to publish one value

- **A structure needs `n + 1` bars and an equal flag the larger of `equalBars + 1` and 800.** At the shipped cap of
  64 `equalBars` serves up to 935 (was 467), and 799 at a cap of 200; above 200 an equal column is still refused.
  `swingLength` keeps its ceiling of 100.

## Contract history — v147 to v147.2 (an arena deployment's member is chosen at the bell, agents leave Radar, an entry's fate is journaled)

**v147 is MAJOR: published results narrow for inputs v146.14 accepted, and one tool refuses a call it answered.**
v147.1 and v147.2 are MINOR. Nothing either refuses was accepted by the version before it.

### Reshaped output — one reason v147 is MAJOR

- **A deployment resolution names its on-duty members, not one agent.** The RESOLVED arm drops `agentId`,
  `agentDisplayName`, `agentAvatarUrl`, `matchedSlotPriority`, `matchedIsDefault`, `minConfidencePercent` and
  `resolved` for `members`, a non-empty array of those fields: every matching rule on duty in priority order, the
  default only when none matches. Which member plays is decided at the Opening Bell. This moves in
  `preview_deployment_resolution`, `test_generate_deployment_grid`, `get_deployment_policy`,
  `list_deployment_policies` and `get_deployment_policy_draft`.
- **A test generation reports the members it tried.** `test_generate_deployment_grid`'s RESOLVED result gains
  `tried` (`agentId`, `agentDisplayName`, `admittedCount`, `gridSize`, `stoodAside` per member), and its
  `generation` is null when every on-duty member stood aside.

### New refusals — the other reason v147 is MAJOR

- **`generate_agent_grid` refuses an agent whose strategy admits too few coins.** When the strategy admits fewer
  pool coins than the grid needs, the call is a `BAD_REQUEST` with details `{admittedCount, gridSize}`, and a
  pending grid cached for that agent and session is discarded.
- **A draft slot naming an agent the caller cannot access is refused** by `preview_deployment_resolution` and
  `test_generate_deployment_grid`, in any slot, not only the winning one.

### Added tools — v147.1

- **`get_agent_radar_holdings`** (`mcp:read`) serves every Radar deployment of the caller that holds one agent,
  enabled or paused, each with its server-decided withdraw `effect`.
- **`withdraw_agent_from_radar`** (`mcp:wager`) takes the agent off the holdings it names, each at the policy and
  revision that read returned, and answers one outcome per holding.

### Widened refusal — v147.1

- **A `CONFLICT`'s `details.reason` gains `RADAR_WITHDRAW_REFUSED`**, carried with `details.refusals`: one entry
  per refused holding, with its own code and message.

### Widened enum — `get_agent_activity_feed`'s `eventType`

- **v147 adds `GRID_STOOD_ASIDE`**: the agent's strategy admitted fewer coins than a grid needs, so it stood aside
  before any spend. A `GRID_SKIPPED` row's `reason` is now a code from one closed vocabulary, not refusal text.
- **v147.2 adds `GRID_ENTRY_RESOLVED`**: settlement's later word on an agent's entry, with `metadata.resolution`
  `ENTERED` (the fee confirmed after the submit returned), `RELEASED` (the entry could no longer be entered) or
  `REFUND_REQUESTED` (a released entry's landed fee is being returned). A `GRID_SUBMITTED` row's `metadata` also
  carries `entryStatus`: `ENTERED`, or `PAYMENT_PENDING` while the fee is still confirming.

### Re-worded text — v147

- The `preview_deployment_resolution` and `test_generate_deployment_grid` descriptions state the on-duty set and
  the member trial. `stage_strategy_draft`'s CONDITIONS axis and the strategies workflow card state that a
  strategy without an entry condition never enters the arena.

## Contract history — v146.13 (market structure follows LuxAlgo's leg, EQH / EQL read `true`)

**Nothing refused at v146.13 that v146.12 accepted at the shipped lookback cap.** One MINOR moves served values
behind unchanged schemas. No tool, field or enum member is added or removed, and no schema hash moves.

### Changed values — the same schema serves a different value

- **Market-structure highs and lows alternate, as LuxAlgo Smart Money Concepts' `leg()` does.** A pivot set records
  a new swing high only after a swing low, and a new low only after a high. A bar that decides both is read as the
  high. A lower low before any new high, or a higher high before any new low, no longer replaces the structure
  level. So `*_STRUCTURE_EVENT`, `*_STRUCTURE_TREND` and `*_STRUCTURE_LEVEL` can read differently from v146.12 on
  the same bars. Two-sided pivot detection is unchanged.
- **`EQH` and `EQL` can read `true`.** Their ATR(200) is now windowed over the 800 closed bars ending at
  the deciding bar. Under v146.12 that window was the whole 1,000-bar fetch, so a flag before the newest bar read
  `false` or no value. A flag is published only where the recorded pivot and the previous one on its side are both
  proven in the read.

### Depth need — what a column reads to publish one value

- **An equal flag reads at least 800 bars.** Its need is the larger of `2 × equalBars + 1` and 800, judged against
  the 1,000-bar floor less the lookback cap. At the shipped cap of 64 every legal `equalBars` fits. Above a cap of
  200 an equal column is refused with `REPORT_COLUMN_DEPTH_EXCEEDED` and a `relation` domain, where v146.12 served it.

## Contract history — v146.1 to v146.12 (1,000-bar history, author-set lengths, pivots on five periods, market structure)

**Nothing refused at v146.1 through v146.12 that v146.0.1 accepted, with one exception for a v146.11 value no client
had read.** Twelve MINORs: eleven widen the metric catalog, its parameters and its served values, and one
(v146.12) narrows two values that v146.11 had just added. Schema hashes move only where the metric enum or the
column shape is inlined, and no tool is added or removed. Reconnect the proxy, or restart it, so discovery reads the
widened enums.

### Narrowed at v146.12 — two values v146.11 added

- **`INTERNAL_STRUCTURE_TREND` and `SWING_STRUCTURE_TREND` read `bullish` or `bearish` only.** v146.11 also served
  `none`, which the server never published; a condition clause that names `none` is now refused.
- **`swingLength` stops at 100.** The served `maximum` is the lesser of 100 and the depth bound (it was 467 at the
  shipped lookback cap). 101 is refused with a message naming the range 10 to 100. `equalBars` is unchanged.

### Changed values — the same schema serves a different value

- **v146.1: the readable history is 1,000 bars per timeframe, up from 210.** Every candle-based header's served hold
  domain widens with it: `maxWindow` and `maxAtLeast` are the 1,000-bar floor less the column's own lookback (985
  for an `RSI14 × value` column, where it was 195). Settled values of the seed-converging and path-dependent
  indicators (the EMAs, RSI, Stoch RSI, MACD, PPO, Keltner, the TTM squeeze channel, WaveTrend, QQE, ATR, ADX and
  DI, Supertrend, Parabolic SAR) are recomputed over 1,000 bars and move by small amounts. Finite-window values do not
  move. The Donchian break memory, the swing pivots' reach and CCI's flat carry hold 979, 997 and 980 bars, and the
  swing label reads no value until 1,000 closed bars have been seen. The move is listed in `METRIC_VALUE_MOVES`.
- **v146.2: `get_onboarding_requirements`' `next` follows the setup path.** The path is
  `TRADING_WALLET → STRATEGY → AGENT → DEPOSIT_USDC → …`, and a rung waiting only on a deposit no longer holds `next`,
  so a new account builds a strategy and an agent before depositing.
- **v146.4: `budgets.conditionFrameReads` reads 2,048, up from 256.** `CONDITION_FRAME_READ_BUDGET_EXCEEDED` names
  the new figure.
- **v146.7: an `aggregate` column over a series shorter than its window reads `null`** (TradingView's `ta.sma`),
  where it read the mean of the elements present. This includes `FUNDING_RATE_AGG24` and `OI_AGG24` at a shorter
  fetch. An `aggregate` column's `lookback.used` counts only its newest bar plus its metric's reach.

### Widened catalog — metrics and studies

- **v146.5: TradingView's six Pivot Points Standard types on the previous UTC day.** These are Traditional R4/R5/S4/S5
  plus Fibonacci, Classic, Camarilla, Woodie and DM: 34 keys, each a level set of `floorPivots`. Its existing level set
  `Pivots` is renamed `Traditional`. A level a type shares with Traditional is read from the Traditional key.
- **v146.8: the six types on the previous ISO week and UTC month.** `PIVOT_WEEK_*` and `PIVOT_MONTH_*`, 41 keys each,
  with the studies `weeklyPivots` and `monthlyPivots`. Each key is absent until its period is complete.
- **v146.10: the six types on the previous UTC quarter and year.** `PIVOT_QUARTER_*` and `PIVOT_YEAR_*`, 41 keys each,
  with the studies `quarterlyPivots` and `yearlyPivots`. They are composed from completed UTC months, so quarterly
  levels first read on 2027-01-01 and yearly levels on 2028-01-01, and read absent until then.
- **v146.11: LuxAlgo Smart Money Concepts market structure, the study `marketStructure`.**
  - `INTERNAL_STRUCTURE_EVENT` / `SWING_STRUCTURE_EVENT` read `BOS↑`, `BOS↓`, `CHoCH↑` and `CHoCH↓`.
  - `INTERNAL_STRUCTURE_TREND` / `SWING_STRUCTURE_TREND` read the trend.
  - `INTERNAL_STRUCTURE_LEVEL` / `SWING_STRUCTURE_LEVEL` read the broken level, which composes over `distance` and
    `levelInteraction`.
  - `EQH` and `EQL` flag equal highs and lows.

  Each reads `null` where the column's own bars cannot state the full series' value.

### Widened input — lengths an author sets

- **v146.6: `rollingMax` and `rollingMin` take an `offset`.** At offset 1 or more, a rolling extreme chains into
  `distance` as the breakout level (`HIGH × rollingMax(55, offset 1)` is `ta.highest(high, 55)[1]`, header
  `high_o1_max55`). The chain-outer vocabulary gains `distance`, and `chainedOuters[outer].offsetMinimum` is served.
- **v146.7: the `ema` transform** (TradingView's `ta.ema`, header `_ema{n}`) with the window unit
  `smoothingLength`. `aggregate`'s window maximum widens from the lookback cap to the depth maximum (936 at the shipped
  cap). Every served bounded window carries `bound` (`lookback` | `depth`).
- **v146.9: swing `leftBars` and `rightBars`** (default 2, header `_l<left>r<right>` off 2/2) on the seven swing
  metrics. Every served metric now carries `parameters`, and every transform entry carries `metricParametersAccepted`.
- **v146.11: `swingLength`, `confluenceFilter`, `equalBars` and `equalThreshold`** on the market-structure metrics.
  They print as header tokens `_s<n>`, `_cf`, `_e<m>` and `_atr<threshold>` off their defaults. A condition's level
  reference carries `swingLength` and `confluenceFilter`.

### Widened output

- **v146.3: every rung `get_onboarding_requirements` serves carries `remedy`** (`{ action, actor }`, `null` when the
  rung is `COMPLETE`).

### New refusal

- **v146.7: `REPORT_COLUMN_DEPTH_EXCEEDED`.** A window, swing pair or structure length whose one-value read does not
  fit the 1,000-bar history less the column's lookback is refused, and the refusal names the knob. A pair off 2/2 or a
  structure metric is refused under `rank`, `relativeTo`, `aggregate` and `ema`.

### Digest move

- `REPORT_CATALOG_SCHEMA_VERSION` 34 → 38. The strategy preview's `vocabularyDigest` and the authoring-contract
  digest move with each catalog widening. `stage_strategy_draft`'s input schema grows from 15,470 to 19,972 bytes.

## Contract history — v146.0.1 (the pegs' and breadth's history starts before the deploy)

**Re-worded text at v146.0.1, behind unchanged schemas.** v146.0.1 is the contract on top of v146.0.0. Nothing a
client sends is refused that v146.0.0 accepted, and no schema moves. Reconnecting is not required.

### Re-worded text — the `PAR_DEV` gloss

- **`PAR_DEV`'s gloss no longer says its series is appended from deploy.** It says the pair's history is seeded at
  boot from the pair's venue candles, so a lookback beyond the history the store holds reads absent. The preview's
  `vocabularyDigest` moves with it; `REPORT_CATALOG_SCHEMA_VERSION` does not.

### Changed values — the same schema serves a value where it read absent

- **A pair section's lookback reads values from before the v146 deploy.** Each declared pair's warmup windows are
  seeded at boot from its venue's own candles: Binance's for `USDC_USDT`, and Coinbase's for `USDT_USD`, whose 4h bars
  are folded from its 1h candles because Coinbase serves no 4h. A quiet minute is carried only while the pair traded
  within its freshness target, as on the live tape. A slot neither the venue nor that rule can decide still reads
  absent.
- **A market section's lookback reads breadth from before the v146 deploy.** A bar the live pass left unwritten is
  healed every hour from the stored per-coin bars by the same fold, and only where every coin of the roster can
  measure it.

## Contract history — v146 (market breadth and the stablecoin pegs are series a section reads)

**Breaking at v146: inputs refused, one section field required, inputs and vocabularies widened.** Market breadth
and the USDT/USD and USDC/USDT pegs stop being scalar modules and become per-bar series. A report section now reads
exactly one subject: the coin being evaluated, one bound instrument (`benchmarkTicker`: a roster coin or a declared
pair), or the market at one breadth scope (`marketScope`). Reconnect the proxy, or restart it, so discovery reads the
new shapes.

### Refused input — the reason v146 is MAJOR

- **The `get_market_context` modules `marketBreadth` and `referencePairs`** are gone. A call that asks for either is
  refused.
- **The platform report modules `includeMarketBreadth` and `includeReferencePairs`** are gone from every
  context-source input and output. A report that places either is refused.
- **Every condition header under the retired scalar families** (`mktUp_all` … `mktStretch_commodities`,
  `usdtUsdDev_market`, `usdcUsdtDev_market`) is refused as an unknown column. Stored conditions that named one were
  moved server-side onto a market or pair section of their own strategy or agent. Read the strategy again for the
  section key and header each one now names (`mktDown_all` became `mktDown` on the strategy's whole-market section).
- **The prompt section kinds `market-breadth` and `reference-pairs`** no longer appear in a preview.
- **`DecisionDroppedInput.BREADTH` and `DecisionDropCause.SPANS_BARS`** leave every decision record.

### Required input

- **Every custom section carries `marketScope`**, a breadth scope or `null`, beside `benchmarkTicker`, on
  `stage_strategy_draft`, `preview_strategy_report` and `save_report_section`, and on every strategy output. Setting
  both is refused: a section reads one subject.

### Widened input

- **`benchmarkTicker` accepts the declared reference pairs `USDT_USD` and `USDC_USDT`**, matched exactly as declared.
  A pair section reads `OPEN`, `HIGH`, `LOW`, `CLOSE` and the new `PAR_DEV`, the signed percentage deviation from
  par.
- **`get_strategy_column_contract` takes the section's `marketScope`.**

### Widened catalog and vocabularies

- **Fourteen metrics.** The market metrics `MKT_UP` … `MKT_UNIVERSE`, plus `MKT_ABOVE_EMA` (the share of the scope's
  coins above their own EMA(50)), are legal on a market section only. `PAR_DEV` is legal on a pair section only. Every
  catalog metric now carries `subjectKinds`, so a client can tell which sections a metric can be placed on before it
  stages one.
- **Two zone vocabularies:** `at par / drifting / depegged` on `PAR_DEV`, and `risk-off / neutral / risk-on` on
  `MKT_ABOVE_EMA`. `classifyZone` is offered on every candle-homed metric that declares a zone vocabulary, which makes
  `CVD`, `CUM_VOLUME_DELTA` and `SPOT_CVD` × `classifyZone` authorable.
- **`BarFamily.REFERENCE`** joins the decided-bar shortfall and data-miss vocabularies, and
  **`AgentConditionLevelRefusal.NOT_ON_SUBJECT_PRICE_AXIS`** joins `get_agent_coin_qualification`'s refusals.
- `REPORT_CATALOG_SCHEMA_VERSION` 33 → 34.

### Digest move

- Schema hashes move on 28 tool entries; no tool is added or removed.

## Contract history — v143 (a Radar deployment is one team's watch on one coin)

**Breaking at v143: one answer narrowed, one input required, outputs reshaped.** A coin may now be deployed on Radar
once per team: two teams of one account can each deploy the same coin, each with its own rules, fires, cooldown and
position. A deployment is addressed by its team and its coin. Reconnect the proxy, or restart it, so discovery reads
the new shapes.

### Narrowed answer — the reason v143 is MAJOR

- **A Radar call naming a coin alone addresses the account's Main team's deployment of it** —
  `get_radar_deployment`, `pause_radar_deployment`, `resume_radar_deployment`, `delete_radar_deployment`,
  `preview_radar_resolution`, `get_radar_activity`, `get_radar_activity_summary`, `get_radar_close_decisions`, and
  `stage_radar_deployment_draft`, `get_radar_deployment_draft` and `discard_radar_deployment_draft`. Before v143 a
  coin had one deployment per account, whatever its team; a client that deployed a coin for another team and still
  calls with the coin alone now reads Main's deployment, or none.
- **`commit_radar_deployment_draft` requires `teamId`.** A commit without it is refused by its schema, and nothing is
  deployed.

### Widened input

- Every tool above takes an optional `teamId`: the team whose deployment of the coin it addresses, the account's Main
  when omitted. Another account's team answers `NOT_FOUND`. A read narrowed to an agent names the team that agent
  trades on, which every `list_radar_deployments` row serves.

### Reshaped output

- **The team beside the coin.** A deployment's `teamId` and `teamName` are always set; `pause_radar_deployment` and
  `resume_radar_deployment` answer `{ teamId, revision }`; `delete_radar_deployment` and `get_radar_activity_summary`
  name the `teamId`; the radar draft reads, the draft listing rows and the commit receipt name `teamId` beside
  `coinId`; an agent's Radar slots in the agent hub name their `teamId`.
- **The officer's Radar targets.** `get_officer_review_context`'s Radar targets serve `teamId` and `coinId`, and a
  Radar proposal's `targetId` is the deployment's key, `<teamId>:<coinId>` — pass it back as given.

## Contract history — v142.3 (read a metric relative to another coin)

**Additive at v142.3: one transform, one column knob and one numeric unit added.** Nothing a client sends today is
refused that it accepted before. Reconnect the proxy, or restart it, so discovery reads the new vocabulary.

- **`relativeTo` ("Relative to coin")** reads a column's metric against the same metric of another roster coin, bar
  by bar. A unit that means the same on every coin gives the difference (`RSI14_ETH_rel` — SOL's RSI minus ETH's, in
  points). A price gives the ratio (`close_BTC_rel` — SOL ÷ BTC, TradingView's `SOLUSDT/BTCUSDT`). It chains the
  series statistics (`close_BTC_rel_z20`) and never `rank`.
- **The column knob `instrument`** names the coin — a roster ticker, `BTC` when omitted. It is resolved like a
  benchmark binding, and a coin that is not active is refused with `REPORT_COLUMN_INSTRUMENT_UNKNOWN`.
- **The numeric unit `priceRatio`** carries a ratio, printed at significant digits.
- **Widened vocabulary:** the transform-id enum gains `relativeTo`, the numeric-unit enum `priceRatio`, a served
  `operandOrder` may name `instrument`, and a column contract's `effectiveParameters` carries `instrument` (`null` on
  every column that reads no other coin).
- **A bar the other coin does not hold is a read that never ran:** a condition over it reads unresolved, never false.

## Contract history — v140 (every count limit is the account plan's, and Bybit is no longer a spot venue)

**Breaking at v140: three outputs reshaped, one refusal widened, one metric retired.** v140 is the contract on top of
v139, and it carries two changes. Every per-account count limit — active agents, active strategies, radar coins,
additional teams — is now the account plan's, so the agent slot usage no longer names a rank. And the spot venues are
Binance and Coinbase only. Reconnect the proxy, or restart it, so discovery reads the new shapes and vocabulary.

### Reshaped output — one reason v140 is MAJOR

- **`list_intelligence_agents` and `commit_agent_draft`** (a create's receipt) drop `slotUsage`
  (`{ level, rank, limit, used, remaining }`) and serve `usage` (`{ used, limit, remaining }`) and `planCode`.
- **`get_account_state`**: `agentSlots` drops `level` and `rank` and keeps `{ used, limit, remaining }`; the state
  serves `planCode` beside it.

A client reading `slotUsage`, `agentSlots.rank` or `agentSlots.level` reads nothing.

### Widened refusal — a plan limit names itself

A create or activation refused at the plan's limit — an agent create or activation, a strategy create or restore, a
radar coin's first deployment, an additional team — is still `FORBIDDEN`, and now carries `details.reason`
`PLAN_LIMIT_REACHED`, `details.entitlement` (`agents`, `strategies`, `radarCoinPolicies` or `additionalTeams`),
`details.planLimit` and `details.planCode`. A radar coin that is already deployed is never counted, so redeploying it
still answers its revision conflict.

### Retired — the other reason v140 is MAJOR

- **`SPOT_CLOSE_BYB` (header `bybClose`, Bybit's spot close) is gone from every authoring input**, and so is every
  header derived from it (`bybClose_now`, `close_bybClose_spread`). Bybit's own record cannot recover a minute its feed
  missed, so it is no longer a spot venue. The SYSTEM `venue-dislocation` template serves six columns: its
  `CLOSE × spread(SPOT_CLOSE_BYB)` column was removed, and no other stored strategy, agent or section named the key.
- **Nothing else moves.** `SPOT_CLOSE_CB`, `SPOT_CLOSE_BN`, `BUY_PRES_CB` and `BUY_PRES_BN` stay. The composite already
  summed only Binance and Coinbase (v139), so `SPOT_CVD`, `SPOT_AVG_TRADE` and `SPOT_DOMINANCE` serve the same values,
  and a period is no longer held back waiting for Bybit's feed.
- The report catalog and the authoring catalog digest drop the key, and the preview's `vocabularyDigest` moves with
  them.

## Contract history — v139 (the spot composite sums only the venues that publish their trade history)

**Breaking at v139: one metric retired, and served values move.** v139 is the contract on top of v138. Production
moved from v138 to v140 in one deploy, so v139 was never served on its own; what it changes arrives with v140.

### Retired — the reason v139 is MAJOR

- **`BUY_PRES_BYB` (header `bybBuyPres`, Bybit's taker-buy share) is gone from every authoring input**, and so is
  every header derived from it (`bybBuyPres_now`, `bybBuyPres_rank_hi`, `cbBuyPres_bybBuyPres_spread`). Bybit
  publishes no trade history, so a minute its feed missed could never be recovered. No stored strategy named it.

### Changed values — the same schema serves a different number

- **The spot composite sums only Binance and Coinbase.** `SPOT_CVD`, `SPOT_AVG_TRADE`, `SPOT_DOMINANCE` and the
  perp/spot flow reads (`PERP_SPOT_FLOW`, `PERP_SPOT_STRENGTH`, `PERP_SPOT_GAP`, `PERP_SPOT_CONFIRMS`) leave Bybit's
  flow out. `SPOT_DOMINANCE` reads lower for a coin Bybit listed, and a bar in which Bybit's feed missed a minute keeps
  the composite's flow where it read null. A day's `SPOT_CVD` stepped once at the deploy.

### Re-worded text — the spot flow glosses

- `SPOT_CVD`, `SPOT_AVG_TRADE`, `SPOT_DOMINANCE` and the `spotFlow` study name the summed venues ("the listed venues
  that publish their trade history (Binance, Coinbase)"). `PERP_SPOT_FLOW` and `PERP_SPOT_GAP` name the coins the spot
  lane lists, and the Perp/Spot Flow section's provenance names the summed venues.
- The report catalog and the authoring catalog digest drop the key, and the preview's `vocabularyDigest` moves with
  them.

## Contract history — v138 (TradingView's defaults, TradingView's CVD, and which values TradingView publishes)

**Breaking at v138: one metric retired, one transform pairing refused, one metric added, catalog outputs widened, and
served values move.** v138 is the contract on top of v137.5. Reconnect the proxy, or restart it, so discovery reads the
new vocabulary.

### Retired — the reason v138 is MAJOR

- **`BB_WIDTH` (header `BBwidth20`) is gone from every authoring input.** It was the Bollinger band spread in price
  units, which TradingView does not publish. Use `BB_WIDTH_PCT` (`bbWidthPct`), TradingView's Bollinger BandWidth
  `ta.bbw`. Every saved column, Market Read marker and doctrine mention was moved to it before deploy, so a stored
  strategy needs no edit.

### Refused behind unchanged schemas

- **`OBV` reads only its changes.** Its series is the running sum of each bar's OBV step from the first bar a column
  reads, so its level is arbitrary. A transform that reads OBV's level (`value`, `rank`, `spread` and every other
  transform outside the six below) is refused on it. `trajectory`, `zscore`, `stddev`, `linregSlope`, `pctl` and
  `efficiency` remain, and their values equal TradingView's OBV changes over the same bars.

### Added

- **`CUM_VOLUME_DELTA` (`cumVolDelta`): TradingView's Cumulative Volume Delta.** Each intrabar's volume is signed by
  its close against its open, then against the previous intrabar's close, then the previous sign, and summed since
  00:00 UTC. Intrabars are 1m on minute and hour timeframes and 5m on 1d. Published at bar close only.
- **`CVD` and `SPOT_CVD` are relabelled as order flow** ("Order-flow CVD", "Order-flow spot CVD"). Their keys, codes
  and values are unchanged.
- **`provenance` on every catalog metric** (`list_strategy_vocabulary`, `get_metric_construction_hints`): `tradingView`
  where TradingView publishes the same value at its default settings, `battleGridDerived` where it does not. The
  authoring-contract digest (`digestVersion` 2) lists `battleGridDerivedMetricKeys`.

### Changed values — the same schema serves a different number (indicator math revision 6)

- **Keltner Channels (`kcUpper`, `kcLower`) are EMA 20 ± 2 × ATR 10**, TradingView's defaults. They were ± 1.5 × ATR 20.
  The TTM squeeze (`kcSqueeze`) keeps its own 1.5 × ATR 20 channel and does not move.
- **The Stochastic (`K`, `D`) is (14, 1, 3)**: `K` is unsmoothed. It was (14, 3, 3).
- **The 1d regime OBV vote reads the day's own OBV change**, so `REGIME_MOM` and the bull and bear vote counts can move
  on a 1d regime rung. The composite regime label does not.
- **Verified unchanged:** PPO, MACD, Supertrend and CMF already equal TradingView's defaults.

## Contract history — v137.5 (Stoch RSI reads 0 over every run of unchanged closes)

**Changed values at v137.5, behind unchanged schemas.** v137.5 is the contract on top of v137.4. Nothing a client sends
is refused that v137.4 accepted, and no schema, description or digest moves. Reconnecting is not required.

### Changed values — the same schema serves a different number

The RSI over an unchanged close now equals the RSI before it, exactly, as TradingView's does (indicator math revision 4).
Before, it drifted by a floating-point residue far below the published places.
- **`stochRsiK` and `stochRsiD` read 0 over a run of unchanged closes**, %K from the 16th equal close and %D from the
  18th. Before, the RSI's residue could leave them anywhere from 0 to 100 there, and a value could differ between a
  short and a long recompute of the same bar. This supersedes v137.4's "where the RSI's own 14-bar range is exactly 0"
  qualifier: over unchanged closes it now always is.
- **`RSI14`, `RSI7`, `RSI2`, `QQE_RSI_MA` and `QQE_STOP` change no published value.**
- **Zones and exchange-wide ranks follow.** A coin on a long flat run now ranks at 0 on Stoch RSI.

## Contract history — v137.4 (flat windows read what TradingView reads)

**Changed values at v137.4, behind unchanged schemas.** v137.4 is the contract on top of v137.3. Nothing a client sends
is refused that v137.3 accepted, and no schema, description or digest moves. Reconnecting is not required.

### Changed values — the same schema serves a different number

On a flat window, these indicators now read what TradingView's Pine v6 built-ins read there (indicator math revision 3).
This supersedes v137's statement that %R, CCI, Stochastic and Stoch RSI read null over a flat window, for every one but %R.
- **`K` and `D` (Stochastic %K/%D) read 0** on a window with no range, where they read null.
- **`stochRsiK` and `stochRsiD` read 0** where the RSI's own 14-bar range is exactly 0, where they read null.
- **`CCI20` holds its last reading** wherever every typical price in its 20-bar window is equal. Before, it read null
  there, or ±66.67 where a float residue was left. The hold lasts for at most 190 bars, then reads null.
- **`willR14` is unchanged**: a window with no range still reads null.
- **Zones and exchange-wide ranks follow.** A flat coin now ranks on these metrics, where it had no rank. A clause such
  as `K < 20` reads TRUE on a flat window, where it read FALSE.

## Contract history — v137.3 (the bar's traded notional in USD)

**Additive at v137.3: three metrics and one chart-axis family.** v137.3 is the contract on top of v137.2. Nothing a client
sends is refused that v137.2 accepted. Reconnect the proxy, or restart it, so discovery reads the widened vocabulary.

### Widened input — new metrics

- **`QUOTE_VOL`** (`quoteVol`): the bar's traded notional in USD, the sum of each trade's price × size from the live tape.
- **`BUY_QUOTE_VOL` and `SELL_QUOTE_VOL`** (`buyQuoteVol`, `sellQuoteVol`): the same, per taker side. The total is
  always the two sides added.
- **Each ranks exchange-wide**: one dollar is one dollar on every coin. The metric-key enum and the ranked-metric enum
  widen on every input and output that carries them.
- **A bar holding a minute the live tape did not cover reads each one absent, never zero.** An MDS restart opens such a
  minute, so the bars around one read absent for now.

### Widened output enum

- **The chart-axis family gains `notional`**, the three metrics' own scale, on the output that carries it
  (`get_agent_coin_qualification`'s `axisFamily`).

### Digest move

- **`vocabularyDigest` and the authoring catalog digest move** with the three metrics. A client caching vocabulary
  against either re-reads `list_strategy_vocabulary`.

## Contract history — v137.2 (the anchored VWAP family with σ bands, and week and month profiles)

**Additive at v137.2: sixty-six metrics and five studies, one value withdrawn, and the metric vocabulary named once per
schema.** v137.2 is the contract on top of v137.1. Nothing a client sends is refused that v137.1 accepted. Reconnect the
proxy, or restart it, so discovery reads the widened vocabulary.

### Widened input — new metrics and studies

- **The anchored VWAP family**, each computed over the column's own timeframe as TradingView's `ta.vwap(hlc3)` computes it
  on that chart: `VWAP_WEEK` (`vwapW`, from Monday 00:00 UTC), `VWAP_MONTH` (`vwapM`), `VWAP_TRADING_SESSION` (`vwapTs`),
  `VWAP_ROLLING_1H`, `VWAP_ROLLING_4H` and `VWAP_ROLLING_24H` (`rvwap1h`, `rvwap4h`, `rvwap24h`), and `VWAP_SWING_HIGH`
  and `VWAP_SWING_LOW` (`avwapSwHi`, `avwapSwLo`, anchored at the latest decided swing pivot).
- **±1/2/3σ bands** `<LINE>_UB1..3` and `<LINE>_LB1..3` on `VWAP` and on each of the six new calendar and rolling lines
  (42 metrics): `line ± k·σ`, with σ the volume-weighted standard deviation over the same bars. Each takes every transform
  a price level takes, `levelInteraction` included.
- **Week and month profiles**, summed from each period's UTC-day profiles on one grid: `WEEK_TPO_POC`/`VAH`/`VAL` and
  `MONTH_TPO_POC`/`VAH`/`VAL` (the current period), `PRIOR_WEEK_TPO_*` and `PRIOR_MONTH_TPO_*`, and the previous
  completed period's high and low, `PWH`/`PWL` and `PMH`/`PML`. A prior level read across its period's roll is absent.
- **The studies** `vwap`, `weekProfile`, `priorWeek`, `monthProfile` and `priorMonth` join the vocabulary. The metric-key
  enum widens on every input and output that carries it.
- **Ranking.** The eight new VWAP lines rank exchange-wide by distance; the bands do not.

### Changed values — the same schema serves a different number

- **`VWAP` on `1d` reads null.** A UTC-day VWAP on a bar as long as the UTC day is only that bar's own typical price. On
  every other timeframe `VWAP` is unchanged. Each anchored line is likewise absent on a timeframe whose bar is as long as
  its anchor's period.

### Schema respelling

- **The metric vocabulary is one named shape, `metricKey`**, published once in each schema's root `$defs` and referenced
  as `#/$defs/metricKey` wherever a metric is named, where it was inlined at each site. What a schema accepts does not
  move; every authoring schema shrinks. `toolCount` stays 149.

### Digest move

- **`vocabularyDigest` and the authoring catalog digest move** with the sixty-six metrics and five studies. A client
  caching vocabulary against either re-reads `list_strategy_vocabulary`.

## Contract history — v137.1 (a condition exit's evidence and slippage, and a spot venue's period bar over quiet minutes)

**Additive at v137.1: one owner output field, three glosses re-worded, and served values move.** v137.1 is the
contract on top of v137, announced once for two changes: a condition exit's evidence (#5809 in BattleGrid) and step 1
of BattleGrid's spot-coverage fix (#5832). Nothing a client sends is refused that v137 accepted. Reconnect the proxy,
or restart it, so discovery reads the widened output and the re-worded vocabulary.

### Widened output — the bars behind a condition exit

- **`get_signal_log`'s `pipeline.outcome` carries `conditionExitEvidence`**: the evidence records of the exit rule named
  by `closeTriggerConditionKey`, oldest firing first. Each names the condition, the strategy revision and the firing bar
  (`timeframe`, `barStart`, `barCloseAt`), and each counted node of the firing condition — a clause's header or a held
  group's operator — with its hold, its true count and every bar's open time, rendered value and outcome.
- **It is empty when `closeTriggerConditionKey` is null**: the position closed for another reason, or before evidence
  was recorded. A firing that found the position already closed by its exchange stop is never served as the close's
  evidence.
- **Owner and admin only.** The public signal-log reads never carry it; their outcome schema is strict and unchanged.

### Changed values — the same schema serves a different number

- **`slippageExit` on a `CONDITION_EXIT` close** is the exit average fill less the close of the bar the exit rule fired
  on, where it was null. Every other close kind is unchanged. `toolCount` stays 149.
- **A spot venue's bar exists for a period it covered and traded in, though quiet minutes in it hold no bar.** A venue
  period used to need a bar in every minute, so a thin coin that went more than its spot-tape freshness target (at
  least 15 minutes) without a trade inside an hour lost that hour's venue bar. Now the bar exists whenever every minute
  was covered and the venue traded in the period, or carried its last price through every minute. So
  `SPOT_CLOSE_CB`, `SPOT_CLOSE_BN`, `SPOT_CLOSE_BYB`, `BUY_PRES_CB`, `BUY_PRES_BN`, `BUY_PRES_BYB`, the
  `spot.venues.*` members, the five declared venue spreads (`SPOT_CLOSE_CB × spread(SPOT_CLOSE_BN)`,
  `CLOSE × spread(SPOT_CLOSE_CB|BN|BYB)`, `BUY_PRES_CB × spread(BUY_PRES_BN)`), their exchange-wide ranks and the
  venue-dislocation template's columns read a value for such a period where they read null.
- **A closed venue close is that period's close at any age.** It is the venue's last trade in the period, as the
  venue's own candle closes, even when that trade was early in the period; a closed reading is never aged. A spread
  against the perp's close can therefore compare two instants on a thin venue. A Developing (forming) venue close is
  still absent once older than the coin's spot-tape target.
- **Unchanged:** the composite's flow, `SPOT_CVD`, `SPOT_AVG_TRADE` and `SPOT_DOMINANCE`. A period with a minute the
  venue's feed and trade history both missed still has no venue bar.

### Re-worded text — the spot close glosses

- **`SPOT_CLOSE_CB`, `SPOT_CLOSE_BN` and `SPOT_CLOSE_BYB`** state when the venue's period bar exists: its close is the
  venue's last trade in the period, or the price it carried through every minute of a period with no trade; it is
  absent where a minute of the period went unseen, or where the coin did not trade on the venue and its price was not
  carried through every minute. Each names its venue's quote currency from BattleGrid's declared quote policy.

### Digest move

- **`vocabularyDigest` and the authoring catalog digest move** with the three glosses. A client caching vocabulary
  against either re-reads `list_strategy_vocabulary`.

## Contract history — v137 (TradingView's indicator math, Stoch RSI %K/%D, and a spread in points)

**MAJOR at v137: one metric key is retired into two, a unit joins every unit enum, and served indicator values move to
TradingView's calculation.** v137 is the contract on top of v136.1. Reconnect the proxy, or restart it, so discovery
reads the new vocabulary.

### Refused input — `STOCH_RSI14` is retired

- **`STOCH_RSI14` (`stochRSI14`, one 0–1 position) is replaced by `STOCH_RSI_K` and `STOCH_RSI_D`** (`stochRsiK`,
  `stochRsiD`, study `stochRsi`): TradingView's Stoch RSI %K and %D (14, 14, 3, 3) on 0–100, with Stochastic %K's zone
  vocabulary and rank ordering. A request naming `STOCH_RSI14` is refused. No stored strategy named it.

### Widened output enum — the `points` unit

- **Every unit enum gains `points`**: a difference of two 0–100 or percent readings, rendered ` pts` with its natural
  sign. A client validating responses against a cached schema refuses a `points` column until it re-reads discovery.

### Changed values — the same schema serves a different number

- **DI+ and DI− read 0–100**, where they read a 0–1 ratio, so the regime's DI vote can clear its 5-point gate:
  `REGIME_TREND_SOURCE` can read `di spread`. ADX follows TradingView's `ta.dmi` on ties and its seed.
- **The Ichimoku spans and lagging close sit one bar earlier**: TradingView's displacement 26, plotted 25 bars ahead.
- **Parabolic SAR follows TradingView's `ta.sar` on a flip.** %R, CCI, Stochastic and Stoch RSI read null over a flat
  window, where they read a bound; Stochastic %D counts a %K of 0.
- **A `spread` over a comparable unit is a difference.** An oscillator, a percent, a ratio, a share, a count or a USD
  notional reads `base − operand` in its difference unit (`points` for an oscillator or a percent), where it read the
  signed % gap; a zero operand reads a value where it read null. A price-like base keeps the % gap. Sign rules (`gt 0`,
  a cross of 0) keep their meaning.
- **`REGIME_DI_SPREAD` reads in `points` at 2 dp** and equals the `DIplus14_DIminus14_spread` column. It is no longer
  offered a spread operand. The ranked `BUY_PRES_CB × spread(BUY_PRES_BN)` set ranks the difference its column reads.
  `toolCount` stays 149.

### Digest move

- **`vocabularyDigest` and the authoring catalog digest move.** A client caching vocabulary against either re-reads
  `list_strategy_vocabulary`.

## Contract history — v136.1 (spot facts per bar: each venue's close and buy share, the composite's flow, and Bybit)

**Additive at v136.1: six metrics and a study, and served values move.** v136.1 is the contract on top of v136.
Nothing a client sends is refused that v136 accepted. Reconnect the proxy, or restart it, so discovery reads the widened
vocabulary.

### Widened input — new metrics and a study

- **`SPOT_CLOSE_BYB`** (`bybClose`): Bybit's spot close, USDT-quoted, in the coin's own unit.
- **`BUY_PRES_CB`, `BUY_PRES_BN` and `BUY_PRES_BYB`** (`cbBuyPres`, `bnBuyPres`, `bybBuyPres`): each venue's buy share
  of its spot volume in the bar's period (0–1), from the venue's taker sides.
- **`SPOT_AVG_TRADE`** (`spotAvgTrade`): the composite spot volume per trade. **`SPOT_DOMINANCE`** (`spotDom`): the
  composite spot volume as a share of composite spot plus the bar's perp volume. Both are absent where a listed venue
  did not cover the period.
- **The `spotFlow` study** joins the vocabulary and carries `SPOT_CVD` with them. The metric-key enum widens on every
  input and output that carries it.

### Widened construction — spot reads are per bar

- **`SPOT_CLOSE_CB`, `SPOT_CLOSE_BN` and `SPOT_CVD` read each bar's spot facts at the column's rung**, where they read
  one value per frame, so each takes a trajectory and a relational operand: `CLOSE × spread(SPOT_CLOSE_CB)` →
  `trajectory` constructs.
- **A composite read** (`SPOT_AVG_TRADE`, `SPOT_DOMINANCE`, `SPOT_CVD`) reads completed bars only, and its column says
  so.
- **The per-venue buy shares and `SPOT_DOMINANCE` rank exchange-wide**, as do five declared venue spreads:
  `SPOT_CLOSE_CB × spread(SPOT_CLOSE_BN)`, `CLOSE × spread(SPOT_CLOSE_CB)`, `CLOSE × spread(SPOT_CLOSE_BN)`,
  `CLOSE × spread(SPOT_CLOSE_BYB)` and `BUY_PRES_CB × spread(BUY_PRES_BN)`.

### Widened output enum

- **`BarFamily` gains `SPOT_COMPOSITE`** on every output that names the family of an input a decision waited on or
  missed: a decision's spot read stands on the coin's composite at its due bar. A coin whose data profile withholds the
  spot tape stands its spot conditions on its own bar, so they decide `INSTRUMENT` rather than wait.

### Changed values — the same schema serves a different number

- **A venue close reads the column rung's bar close**, where it read the newest `1m` close within 15 minutes.
  Confirmed reads the closed bar's close; Developing reads the venue's forming bar, absent once it is older than the
  coin's spot-tape freshness target; a venue that did not cover the period reads null.
- **`SPOT_CVD`'s `value` is the same number at the anchor.** Its `trajectory` and `efficiency` read per-bar values at
  the rung where they read `1m` samples; a thousand-unit ticker such as `kPEPE` reads in its own unit (÷1000); and a
  span every listed venue covered without a trade reads `0` where it read null.
- **`PERP_SPOT_*` read the composite `cvd` at the two newest closed anchor bars**, both halves on one clock.
- **No perp metric, settled indicator or stored header moves**; `cbClose_bnClose_spread` keeps its header.
  `toolCount` stays 149.

### Digest move

- **`vocabularyDigest` and the authoring catalog digest move** with the six metrics and the study. A client caching
  vocabulary against either re-reads `list_strategy_vocabulary`.

## Contract history — v136 (one ranked universe: rank within a category, select coins by a ranked metric)

**Breaking at v136: `get_top_ranked_coins` is retired, and one value moves.** v136 is the contract on top of v135.2.
Reconnect the proxy, or restart it, so discovery reads the new tool list and schemas.

### Removed tool — and its replacement

- **`get_top_ranked_coins` is gone, with no alias.** Discover leaders with `preview_strategy_report` and a ranked
  `coinSelection`: `{ "mode": "ranked", "limit": 10, "category": "ALL", "rankBy": { "metric": "ROC12", "ordering": "hi" } }`.
  The answer is the leaders' report rows, not a bare list.
- **The old metrics map onto ranked metrics:** `abs_change` is `CLOSE_CHANGE` with ordering `far`, `volume` is `RVOL`
  with ordering `hi`. `rsi_activity` has no replacement.
- **Three of the old tool's defaults are not carried over.** A ranked selection defaults to crypto, so name
  `category: "ALL"` to rank every asset class. It ranks at the preview's authorable timeframe, not at any `interval`.
  It has no default `limit`.
- `toolCount` goes from 150 to 149.

### Widened input

- **A `rank` column takes a category `scope`** (`all` by default, or one of the breadth scopes such as `crypto`,
  `l1` or `defi`). The rank is filtered at read time from the same exchange-wide ranked set, so its `universe` is the
  scope's coin count. A scope holding fewer than five coins ranks none. A non-default scope adds an `_<scope>` token
  to the header. `scope` is refused on a report-scoped rank, which ranks the report's own coins.
- **A ranked `coinSelection` takes `rankBy: { metric, ordering }`.** It is refused outside the served
  `rankScope: "exchangeWide"` / `rankOrderings` vocabulary. Without `rankBy`, ranked selection is by 24h volume, as
  before.

### Added output

- **The column contract's effective parameters carry `scope`**: the rank's scope, or `null` for a column that does
  not rank exchange-wide.

### Changed values — the same schema serves a different number

- **Category membership is the coin's main category only.** A secondary category assignment no longer places a coin
  in that category, so breadth `defi` folds 12 coins where it folded 13. The Asset Browser filter and counts, the
  breadth fold, a scoped rank and a ranked selection now agree on every category's coins.

### Digest move

- **`vocabularyDigest` moves.** A client caching vocabulary against it re-reads `list_strategy_vocabulary`.

## Contract history — v135.2 (room for 32 conditions, a column's relation to the anchor, and a condition column's family)

**Additive at v135.2: two output fields, and two served limits rise.** v135.2 is the contract on top of v135.1. Nothing
a client sends is refused that v135.1 accepted. Reconnect the proxy, or restart it, so discovery reads the new output
schemas.

### Added output

- **`get_strategy_column_contract`'s `timeframe` carries `anchorRelation`:** where the column reads against the strategy
  anchor (`rung`: `above` · `at` · `below`), whether its read is still in progress at the strategy's close
  (`developingRead`), and the column editor's served Read-row line for it (`readSummary`, ending "Default here." for a
  Developing default at or below the anchor) and cost line (`readCost`, "No verdict, can’t be an exit.", for a
  developing read). It is `null` for a column with no bar set to read under an anchor, a call with no
  `anchorTimeframe`, or a reference that resolves to no timeframe.
- **`preview_strategy_report`'s `authoring.conditionColumns[].outputs[]` carry `family`:** the catalog family of the
  metric the column reads, or `null` for a report-level scalar. It is display grouping only, and a stored condition
  does not carry it.

### Changed values — the same schema serves a different number

- **A strategy may declare 32 conditions, and a condition may hold 32 leaf clauses**, up from 16 each:
  `budgets.strategyConditions` and `budgets.conditionClauses` read 32, and the refusals name 32.
  `budgets.conditionFrameReads` stays 256, and every clause costs at least one frame read, so a strategy cannot fill
  both caps at once.

### Skill

- **The strategy-examples skill's recipes gain a *Recency and structure* section:** bars since a clause read TRUE
  (under n, at least n, between a and b), the first cross above a level in N bars, the first non-edge reading in N bars
  and k lower highs in N bars, each a whole condition built from the shipped hold, groups and operators. It reaches
  this package through the export lane.

### Digest move

- **The authoring catalog digest moves with the served budgets.** A client caching vocabulary against it re-reads
  `list_strategy_vocabulary`.

## Contract history — v135.1 (the bar clock, trading-session levels and a period level that stops at its roll)

**Additive at v135.1: thirty-five metrics and five studies, and one value moves.** v135.1 is the contract on top of
v135. Nothing a client sends is refused that v135 accepted. Reconnect the proxy, or restart it, so discovery reads the
widened vocabulary.

### Widened input — new metrics and studies

- **The bar clock:** `UTC_HOUR`, `DAY_OF_WEEK` (0–6 UTC, 0 = Sunday) and `TRADING_SESSION` (`asia` 00–08, `london`
  08–13, `newYork` 13–21, `late` 21–24 UTC; fixed windows, no daylight-saving rule). Each is a fact of the read bar's
  open time, so a session window is an ordinary condition. A weekend or the London–New York overlap is a composition.
- **Trading-session levels:** `ASIA_*`, `LONDON_*` and `NEW_YORK_*` (`HIGH` / `LOW` / `OPEN`) for the current
  session, `null` outside it, and `PRIOR_*` for the previous instance of each.
- **Swept flags:** `PRIOR_<S>_HIGH_SWEPT` / `_LOW_SWEPT`, read `swept` or `intact`.
- **Opening ranges:** `OR15_HIGH`, `OR15_LOW`, `OR30_HIGH`, `OR30_LOW`, absent until each range closes.
- **Initial-balance extensions:** `IB_EXT_UP_150`, `IB_EXT_DOWN_150`, `IB_EXT_UP_200`, `IB_EXT_DOWN_200`, `null` for
  a zero-range initial balance.
- **Studies:** `barClock`, `tradingSessions`, `priorTradingSessions`, `openingRange` and `ibExtensions`. The
  metric-key enum widens with them on every input and output that carries it.

### Changed values — the same schema serves a different number

- **A period level read across its roll is `null`.** A `spread` with one candle side, or a `levelInteraction`, over
  a bundle-homed period level (a UTC day's or a trading session's) reads `null` on a bar outside the instance the
  level was taken from. Before, it was measured against the next day's or session's level. A required condition over
  one fails closed on the roll bar. `distance` and a spread between two bundle-homed levels are unchanged.
- **Prose says "UTC day" where it said "session"** for the day-fold metrics, `VWAP` and `CVD`. "Session" is now only a
  game session, and the condition strip labels a trading session with its window ("New York 13–21 UTC"). The served
  `nullBehavior` of `spread` and `levelInteraction` states the roll rule.

### Digest move

- **`vocabularyDigest` moves.** A client caching vocabulary against it re-reads `list_strategy_vocabulary`.

## Contract history — v135 (an efficiency window counts changes, and six series statistics)

**Breaking at v135: an `efficiency` window means one less than it did, and one output key is replaced.** v135 is the
contract on top of v134. Reconnect the proxy, or restart it, so discovery reads the new schemas.

### Re-specified input — the same field means something else

- **An `efficiency` column's `window` counts bar-to-bar changes** and reads `window + 1` bars, as TradingView's
  `er(src, n)` does; it counted the bars read. The default, 20 changes, reads the same 21 bars as before. An explicit
  window `w` reads one bar more than it did, so send `w − 1` to read the bars you meant. The largest legal window is
  one below the cap, and a window at the cap is refused. Stored windows on the server are already moved to `w − 1`.

### Reshaped output — something you read moved

- **`rankableSpreadOperands` is gone** from `get_metric_construction_hints` and every catalog transform entry. Read
  **`chainedOuters`** instead, present exactly when `chainSuccessors` is and keyed by its members. Each entry has the
  `operands` construction accepts under that outer (`null` where the inner names none) and the chained column's
  `windowMaximum`. Rank's operands are `chainedOuters.rank.operands`.
- **`chainOuterParameters`** (required) declares each chain outer once, on `get_metric_construction_hints` and the
  report catalog.
- **A served `window` carries required `unit`:** `seriesElements`, `seriesChanges` (`efficiency`) or `priorElements`
  (`pctl`).

### Widened input and enums

- **Six transforms:** `zscore`, `stddev`, `linregSlope`, `pctl`, `rollingMin` and `rollingMax`, on every metric with a
  series home and over every relation. A `zscore` header's column contract serves five `zoneBands` (`extreme low`
  below −2 through `extreme high` above 2).
- **`efficiency` is accepted** on the 27 oscillators and over `distance` and `spread`.
- **`budgets.columnLookback` is 64**, where it was 32, for windows and offsets.
- A transform measurement's `nullPolicy` gains `endpoints`.

### Narrowed offer

- **A series chain over a spread operand with no per-bar value** (`EMA5 × spread(MARK) × trajectory`) is no longer
  offered. Construction already refused it, and the refusal now names the side and the operands that work.

### Changed values

- **An `efficiency` value whose newest or oldest bar is missing, or whose series is shorter than `window + 1`, is
  `null`.** A clause over it reads UNRESOLVED instead of reducing the bars present. Expect this on coins with session
  gaps, young listings and short history homes.
- **`vocabularyDigest` moves.**

## Contract history — v134 (Multi-Timeframe Confluence becomes columns, and the perp/spot rate gap)

**Breaking at v134: the Multi-Timeframe Confluence platform section is retired.** v134 is the contract on top of
v133. Reconnect the proxy, or restart it, so discovery reads the new schemas.

### Rejected input — something you send is no longer accepted

- **`includeMtfConfluence` is refused** wherever an input names a platform section: every authoring, staging and
  preview input, `get_strategy_section_template`'s section key and `get_context_source_full_preview`'s `sourceKey`.
  **`mtfConfluence` is refused** in `get_market_context`'s `modules`.
- **Its lower-timeframe reads stay authorable as custom columns:** `MA_ALIGN × value`, `RSI14 × classifyZone` and
  `ADX × classifyZone` at `{rel:'lower'}` (headers `MAalign_ltf`, `RSI14_ltf_zone`, `ADX14_ltf_zone`). The primary and
  higher-timeframe reads belong to Moving Averages, RSI, Trend Strength and Higher Timeframe Context.
- Stored strategies and agents are already migrated on the server. Each placement became a custom section titled
  `Multi-Timeframe Confluence (lower rung)`, and a Market Read marker `ADX14_…_state` became `ADX14_…_zone`.

### Removed output — a key you read is gone

- **`includeMtfConfluence`** leaves every agent context-source read (`get_intelligence_agent`,
  `list_intelligence_agents`, `get_agent_explorer`, `activate_intelligence_agent`, `archive_intelligence_agent`,
  `commit_agent_draft`, `get_agent_prompt_context_preview`) and `list_strategy_categories`. The prompt-section kind
  `mtf-confluence` leaves `get_context_sources_preview` and `get_context_source_full_preview`.

### Widened input — a new metric

- **`PERP_SPOT_GAP`** (`perpSpotGap`): the perp/spot rate gap `|spot rate − perp rate|`, 0 to 2, offered `value` and
  the report-scoped `rank`. It is `null` on the bar after the UTC-day reset and where the spot tape is unavailable,
  never `0`. A required or direction-setting condition over its rank is refused at radar-policy save with
  `CONDITION_UNREADABLE_BY_RADAR_SCAN`, as a ranked crowd column already is.

### Changed values

- **Six verdict glosses state their gates:** `FLOW_ALIGN`, `SMART_RETAIL`, `CAPTAIN_CONF`, `CONFIDENCE`,
  `PERP_SPOT_FLOW` and `PERP_SPOT_STRENGTH` serve the catalog gloss followed by the gate sentence over their operands'
  headers. Read the sentence instead of restating thresholds.
- **A regime-timeframe column's `timeframe` is the regime timeframe**, whichever sections the report places. Before,
  it read the anchor, or `null` without Module 16 or 17.

## Contract history — v131 (an agent's arena decisions and a trade's thesis are read where each is made)

**Breaking at v131: one tool is replaced and some keys you read are gone.** v131 is the contract on top of v130.1. No
input you send to a surviving tool is refused. Reconnect the proxy, or restart it, so discovery reads the new tool,
schemas and descriptions.

### Removed tool — something you called is gone

A call naming it is answered as an unknown tool; there is no alias.

- **`get_agent_thought_log`**: call `list_agent_market_grid_decisions({ agentId, cursor?, limit?, window?, since?,
  until? })` for an agent's arena decisions, and `get_signal_log({ agentId, logId })` for a trade, whose thesis is
  `thesisReasoning`. `list_signal_logs({ agentId })` finds the trades.

### Added tool

- **`list_agent_market_grid_decisions({ agentId, cursor?, limit?, window?, since?, until? })`** (`mcp:read`) — one of
  your agents' arena decisions, newest first, one keyset page at a time (`limit` 1–50, default 20; page with
  `nextCursor`). Each is a decision the agent's model reached in a Market Grid session — submitted, reassessed, stood
  down after the model was consulted, failed after a model call, or a test generation — with its
  `marketGridSessionId` (never null), its picks, its reasoning, the model's confidence and the floor enforced
  against it. A stand-down before any model call (eligibility, cost limit) is not a decision: it is only in
  `get_agent_activity_feed`. It declares `_meta["anthropic/maxResultSizeChars"]`, narrowed by `limit`.

### Narrowed output — a shape you read has fewer members

- **The decision `outcome`** has the arena vocabulary only: `AGENT_TRADE_THESIS`, `SKIPPED_COST_LIMIT` and
  `SKIPPED_ALREADY_SUBMITTED` are not members of `list_agent_market_grid_decisions`'s `outcome`. A decision has no
  `coinGridSessionId`.

### Added output — a field you can read

- **`thesisReasoning` on `get_signal_log`**: the trade thesis the agent's model wrote for that decision, `null` for a
  log written before theses were recorded. The public signal-log reads never carry it.

### Removed output — a key you read is gone

- **`thoughtLogId` on `get_agent_activity_feed` rows.** An event's `marketGridSessionId` and `createdAt` locate its
  decision: read `list_agent_market_grid_decisions({ agentId })` and match the session.
- **`sourceThoughtLogId`** on `get_signal_log`, `get_public_agent_signal_logs` and
  `get_public_agent_signal_log_detail` rows, and on `list_gate_blocks` rows. A signal log's thesis is its own
  `thesisReasoning`.

### Renamed field — a key you matched changed

- **`test_generate_deployment_grid`**: `thoughtLogId` is **`marketGridAgentDecisionId`**.

## Contract history — v130.1 (your agent's profile header, your account's fills and your trade conversations read through MCP)

**Additive at v130.1: three read tools.** v130.1 is the contract on top of v130. Nothing a client sends is refused
and nothing it reads is reshaped. Reconnect the proxy, or restart it, so discovery reads the new tools.

### Added tools

- **`get_agent_profile({ agentId, timeframe?, signalSource? })`** (`mcp:read`) — the profile header of one of your
  agents, as its profile page shows it: identity and run state, then the KPI band over `timeframe` (a trailing
  performance window, `LIFETIME` by default; not `get_agent_explorer`'s leaderboard timeframe) and the
  `signalSource` selection (empty, the default, is every source). The open-position figures are priced live. It
  answers `{ profile }`, or `{ profile: null }` unless the agent is a private agent on your account; archived agents
  are served. For the P&L from the budget baseline read `get_agent_performance`; for the fixed Decision Quality
  window and its slices read `get_agent_review_analytics`.
- **`list_user_fills({ limit? })`** (`mcp:read`) — what the venue filled on your account, newest first: every agent's
  and every manual order's fills alike, attributed to no agent or decision. `limit` is 1–200, default 50, and
  narrows a result over the declared size cap. `orderId` is the venue's order id; the BattleGrid attribution fields
  are `null` on this read. One trade's fills are `get_trade_outcome_by_decision`'s, on a `list_agent_trades` row's
  `decisionId`. It queries the exchange, so it is slower and can fail when the exchange is unreachable.
- **`list_trade_conversations({ agentId?, cursor?, limit?, window?, since?, until? })`** (`mcp:read`) — your trade
  conversations, newest activity first, one keyset page at a time (`limit` 1–50, default 20; page with
  `nextCursor`), windowed by last activity. A row's `id` is the `conversationId` `get_trade_conversation` reads.
  `agentId` narrows within your own conversations.

### Corrected descriptions

`get_trade_conversation` names a `list_trade_conversations` row's `id`, beside a `propose_entry_decision` result, as
where its `conversationId` comes from. `get_agent_review_analytics` names `get_agent_profile` for a window or a signal
source you choose.

## Contract history — v130 (one audit-history tool per audience, and a blocked fire names its gate block)

**Breaking at v130: one answer narrows for a call you could already make.** v130 is the contract on top of v129.1.
No input you could send is refused. Reconnect the proxy, or restart it, so discovery reads the new tool, schemas and
descriptions.

### Narrowed answer — a call you made now returns less

- **`get_position_audit_history` reads your own positions only.** It serves any position your agents opened,
  archived agents included, and answers `NOT_FOUND` for another user's position, as it answers a missing one. Until
  v130 it served another user's ACTIVE agent's position and refused your own archived agent's. To read another
  user's ACTIVE agent's position, call `get_public_agent_position_audit_history` with the same arguments.

### Added tool

- **`get_public_agent_position_audit_history({ agentId, positionId })`** (`mcp:read`) serves the public order-lifecycle
  audit trail of a position, for an ACTIVE agent only. An archived agent's position is `NOT_FOUND`, as a missing one
  is. Its result is `get_position_audit_history`'s: one oldest-first `events[]` stream. `get_public_agent_open_positions`
  now names it as the read of a position's live protection and its reprices.

### Added output — a field you can read

- **`gateBlockId` on every `get_radar_activity` row and every `get_radar_activity_summary` recent row**, at both
  `detail` levels. On a `FIRE_DISPOSITION` row whose disposition is `FIRED`, it names the gate block that refused that
  fire's evaluation: find it in `list_gate_blocks({ agentId, since: <the row's occurredAt> })`. It is `null` when that
  evaluation wrote no gate block (a fire that wrote a signal log names no gate block) and on every other row. A
  strict-schema client accepts the new key on each variant.

### Declared sizes — the result cap is announced

- `list_agent_open_orders` and `list_user_active_positions` carry `_meta["anthropic/maxResultSizeChars"]`. Neither
  takes a narrowing input: each serves the whole live set in one result. For one position's orders read
  `get_position_audit_history`; for one coin's open agent position read `get_agent_decision_context`.

### Corrected descriptions

`get_radar_deployment` names `policyId`, `coinId`, `coinTicker`, `enabled` (false is a pause: skipped at sweep
discovery, slots kept) and every `resolvesNow` member, `isIdle`, `agentRegimeReadings` and `ruleOutcomes` included;
`get_agent_thought_log` names `list_signal_logs` as the read of trade decisions alone and
`list_my_market_grid_entries` as the read of arena entries alone; `get_radar_activity` names `gateBlockId`.

## Contract history — v129.1 (the activity feed names only events that happen)

**Not breaking.** v129.1 is the contract on top of v129. No input acceptance moves and no served page changes.
Reconnect the proxy, or restart it, so discovery reads the new schemas.

### Narrowed output — a shape you read has fewer members

- **`get_agent_activity_feed`**'s `eventType` no longer lists `AGENT_UPDATED`, `EARLY_ENTRY_SUBMITTED`,
  `GRID_SUBMITTED_VIA_TELEGRAM` or `GRID_UPDATED_VIA_TELEGRAM`. Nothing records them and no stored event carries one,
  so no row you could read changes. The historical values older rows carry — `MULTI_AGENT_DISPATCHED`,
  `AGENT_OUTCOMPETED`, `AGENT_WON_COMPETITION`, `REASSESSMENT_TRIGGERED`, `AGENT_BLOCKED_NO_ALLOCATION` — are still
  served.

### Corrected descriptions

`get_agent_activity_feed` no longer names an "updated" lifecycle event. `get_radar_activity`'s `filter` input states
that `FIRES` keeps each fire's disposition and its evaluation outcome, which is what it has returned since v127.

## Contract history — v129 (every record list takes one time window)

**Breaking at v129: `get_public_agent_realized_trades` renames its `timeframe` input to `window`, and sixteen list
tools accept the same window.** v129 is the contract on top of v128.1. No output moves. Reconnect the proxy, or
restart it, so discovery reads the new schemas.

### Rejected input — a key you sent is refused

- **`get_public_agent_realized_trades` no longer takes `timeframe`.** Send the same value as `window` (`1D`, `7D`,
  `30D` or `LIFETIME`; default `LIFETIME`). The input is strict: a call that still sends `timeframe` is refused as
  invalid arguments.

### Widened input — a window you can now ask for

- **One window on every record list paged by `cursor`:** `list_signal_logs`, `list_agent_trades`, `list_gate_blocks`,
  `get_radar_activity`, `get_radar_close_decisions`, `get_public_agent_signal_logs`,
  `get_public_agent_realized_trades`, `get_agent_thought_log`, `get_agent_activity_feed`,
  `list_my_market_grid_entries`, and `list_strategy_drafts`, `list_agent_drafts`, `list_radar_deployment_drafts`,
  `list_deployment_policy_drafts`, `list_officer_drafts` and `list_market_grid_entry_drafts`.
- **Either a trailing preset or explicit bounds, never both.** `window: '1D' | '7D' | '30D'` is the last 24 hours,
  7 days or 30 days, measured by the server on every page you read. Or leave `window` at `LIFETIME` and send
  `since` (inclusive) and/or `until` (exclusive), each an ISO-8601 date-time with an offset (`Z` or `±hh:mm`).
- **The window is over the instant the list is ordered by:** a signal log's or thought's creation, a trade's close,
  a radar event's occurrence, a close decision's bar open, an entry's original submission, a draft's last update.
- **Refused before any read, naming the field:** `since` not strictly before `until` (names `since`); a preset other
  than `LIFETIME` beside `since` or `until` (names `window`); a bound with no offset, or before year 0001 (names the
  bound).
- **Summaries follow the window.** `list_agent_trades`' `summary` and `resultSummary`, `list_signal_logs`' `summary`,
  `list_gate_blocks`' `summary` and `list_my_market_grid_entries`' facets cover the windowed scope, not all history.
- **Cursors are unchanged.** A `nextCursor` you already hold still pages. Read the next page with the same window;
  a cursor read under a different window serves the rows after its key that lie inside the window you send now.

### Not windowed

`list_market_grid_sessions`, `list_officer_reviews`, the live-state reads (positions, open orders), catalogs,
rankings and bar series take no window; sending `window` to them is refused as an unknown input, as before.

## Contract history — v128.1 (a signal's debrief reads through MCP)

**Additive at v128.1: two read tools.** v128.1 is the contract on top of v128. Nothing a client sends
is refused and nothing it reads is reshaped.

### Added tools

- **`get_signal_debrief`** — `{ agentId, logId }`: the debrief of a signal log of your own agent.
- **`get_public_agent_signal_debrief`** — `{ agentId, logId }`: the same debrief for a signal log on an
  agent's public profile.

Both answer `{ debrief }`, a `DecisionDebriefDTO` or `null`. The debrief's verdict is `null` until its
24-hour mark resolves; read again after that.

## Contract history — v128 (an agent's stop and take-profit move through the agent's own protection)

**Breaking at v128: `override_agent_protection` takes new input and returns a new answer, and two tools announce
that they are destructive and reach the exchange.** v128 is the contract on top of v127. Reconnect the proxy, or
restart it, so discovery reads the new schemas and annotations.

### Rejected input — a key you sent is refused

- **`override_agent_protection` no longer takes `effectiveStopLoss` or `effectiveStopLossOrderId`.** Send
  `{ decisionId, stopLossPrice?, takeProfitPrice? }` — each price a positive decimal string, at least one of the two.
  The input is strict: a call that still sends `effectiveStopLossOrderId` is refused as invalid arguments. You name
  levels, never orders; the server finds the live leg itself.
- **A level the live mark has already crossed is refused** — a stop must sit on the loss side of the mark and a
  take-profit on its profit side. Read `decisionId`, `effectiveStopLoss` and `effectiveTakeProfit` from
  `list_user_active_positions` or `get_agent_decision_context`. To exit now, call `close_agent_position`.

### Reshaped output — the answer you read changed

- **`override_agent_protection` answers `{ decisionId, success, result }`.** `success` is true only when every leg you
  asked to move committed. `result.kind` is one of:
  - `level-crossed` — `{ leg, markPrice }`: that leg (`SL` or `TP`) would fill at once against the mark; nothing was
    written;
  - `mark-unavailable` — the live mark is stale or missing; nothing was written;
  - `rate-limited` — `{ retryAfter }` seconds; nothing was written;
  - `dispatched` — `{ stopLoss, takeProfit }`, each leg's own outcome (`null` for a leg you did not send).
- **Read each leg on its own.** Only `committed` moved the leg. A stop can come back `queued`: it is recorded and will
  be placed as soon as the amendment in progress finishes. A take-profit with no resting leg is `execution-not-open`
  with `observedStatus: "MISSING_TAKE_PROFIT"`. The never-produced `stale-order` outcome is gone. A committed stop is
  never rolled back because the take-profit failed.
- **The take-profit moves too.** The tool used to move the stop only.

### Changed annotations

- `close_agent_position` and `override_agent_protection` declare `destructiveHint: true` and `openWorldHint: true`.
  A client that asks before destructive or open-world calls now asks before both.

## Contract history — v127 (a read serves what its code computes, and says so)

**Breaking at v127: two answers narrow for calls you could already make, and every radar journal row gains one
field.** v127 is the contract on top of v126. No input you could send is refused. Reconnect the proxy, or restart it,
so discovery reads the new descriptions and schemas.

### Narrowed answer — a call you made now returns less

- **`get_trade_chart` and `get_public_agent_trade_chart` return `UNAVAILABLE` for a CLOSED trade with no stored
  chart.** A read used to capture the chart on the spot and answer `READY`; it no longer writes anything or fetches
  candles. The chart is captured once, by a background job after the trade closes (it retries for about two and a
  half hours). `UNAVAILABLE` now covers: no entry decision or no position; a position that has not closed; and a
  closed position whose capture is still waiting out its delay, failed, or predates capture. Trades closed before
  2026-07-28 without a chart stay `UNAVAILABLE`.
- **`get_agent_explorer` returns 25 entries by default** (was 100). `limit` still accepts 1-100; pass it to ask for
  more. A result over the result cap is refused with `nextAct: narrow` — ask again with a smaller `limit`.

### Added output — a field you can read

- **`signalLogId` on every `get_radar_activity` row and every `get_radar_activity_summary` recent row.** On a
  `FIRE_DISPOSITION` row whose disposition is `FIRED`, it names the signal log that fire's evaluation wrote — open it
  with `get_signal_log({ agentId, logId })`. It is `null` when that evaluation wrote none (screened out or blocked
  before a log existed) and on every other row. A strict-schema client accepts the new key on each variant.

### Corrected answers — same shape, true values

- **`get_intelligence_agent`** and the receipts of create, update, activate and archive serve your rolling-24h LLM
  spend on the agent (`last24hCostUsd`), your own active Arena deployments of it (`activeGameCount` — another
  user's deployments of a platform agent are not counted) and `hasActiveAssignments`, the values
  `list_intelligence_agents` serves. They used to serve `0`, `0` and `false`.
- **`get_agent_decision_context`** serves the open position's real `signalLogId` (it served `''`). It answers only
  for an agent position that is OPEN on the coin; for a coin that did not trade, read `list_gate_blocks` and
  `get_radar_activity_summary`.
- **`get_radar_activity`'s `FIRES` filter** keeps each fire's `EVALUATION_OUTCOME` row beside its disposition — the
  only record of a fire refused before it wrote a signal log.

### Declared sizes — the result cap is announced

- `get_radar_activity` (narrow with `limit`, `detail` or `includeCurve`), `get_agent_explorer` (narrow with `limit`),
  `get_public_agent_signal_log_detail` and `list_radar_deployments` (read one coin with `get_radar_deployment`)
  carry `_meta["anthropic/maxResultSizeChars"]`.

### Corrected descriptions

`get_signal_log` names every block with its null case; `get_public_agent_signal_log_detail` states that a FAILED log
returns `log: null`; `get_radar_deployment` says a null `minConviction` is no floor (never inherited) and
`resolvedConviction` is the slot's own bar; `get_radar_activity_summary` names `ENTRY_VOID` and its 168-hour window;
`list_radar_deployments` names `summary.radarPaused`; `get_regime_snapshot`'s 4h is a default only — a Radar slot
reads its agent's own regime timeframe.

## Contract history — v126 (a queued entry executes at its close; nothing waits for an approval)

**Breaking at v126: three entry-decision tools leave the catalog you discover, two outputs narrow, and one status
value is renamed.** v126 is the contract on top of v125. Reconnect the proxy, or restart it, so discovery reads the
new catalog.

A request you queue with `propose_entry_decision` is now an entry the player has already consented to: at the
agent's decided strategy-bar close, a qualifying entry is placed at once, sized by the agent's own risk budget, with
no further step. Confirm with the player before calling it — their ask to trade that coin with that agent, or a
standing instruction to trade for them, is the consent. The `mcp:wager` grant is that standing permission for an MCP
client, and the consent screen says so.

### Removed tools — something you called is gone

A call naming one is answered as an unknown tool; there is no alias, and none has a replacement call.

- **`accept_entry_decision`**: nothing waits to be accepted. The entry executes at its decided close; consent comes
  before `propose_entry_decision`.
- **`cancel_entry_decision`**: a decided entry is not cancelled. Withdraw a queued request with
  `cancel_entry_request({ requestId })` until its close fires.
- **`list_pending_approvals`**: read a pending request with `get_entry_request({ requestId })`, and placing and live
  positions with `list_user_active_positions()`.

### Narrowed output — a shape you read has fewer members

- **`propose_entry_decision`** (now titled *Queue Entry*) returns `result` as `queued | error`. The `recommendation`
  and `no_trade` members are gone; a decided close's answer lands in the request's conversation, read with
  `get_trade_conversation`.
- **`get_agents_hub`** publishes no approval: `hubStatus` is `IN_TRADE`, `RADAR_ARMED`, `ARENA_DEPLOYED` or `IDLE`
  (in that precedence), rows have no `pendingApprovalCount`, and the summary has no `totalPendingApprovalCount`.

### Renamed value — a word you matched changed

- The execution status **`AWAITING_APPROVAL` is `PROPOSED`** wherever it is published (`get_signal_log`,
  `get_public_agent_signal_log_detail`): a position whose order is being placed. Match `PROPOSED` where you matched
  `AWAITING_APPROVAL`.

### Re-specified behavior

- **A queued request's entry executes at its decided close.** Its conversation's `recommendation` card is the entry
  locator: it names the decision (`get_entry_decision`) and the position the request placed.
- **Every request that is not withdrawn is answered once.** A request whose deadline passed unanswered is answered by
  the next sweep — `close_missed` for its bar, or the engine's `EVALUATION_FAULTED` for a fired one whose decision job
  is gone — and reads as pending through `get_entry_request` until then.

## Contract history — v125 (MCP serves the read the client shows)

**Breaking at v125: nine trade and signal tools leave the catalog you discover, one tool joins it, two outputs
reshape, one tool refuses three inputs, one output field and three ack fields are gone.** v125 is the contract on top
of v124. Reconnect the proxy, or restart it, so discovery reads the new catalog.

### Removed tools — something you called is gone

Each was a parallel, narrower or dead read beside the one the web client shows. A call naming one is answered as an
unknown tool; there is no alias.

- **`list_trade_outcomes`**: call `list_agent_trades({ agentId })`, then
  `get_trade_outcome_by_decision({ decisionId })` for a trade's fills, fees, gross P&L, slippage, leverage,
  `closedBy`, duration, excursion and `exitRepriceSource`.
- **`get_signal_performance`**: call `get_public_agent_signal_performance({ agentId })`. The owner's slice is
  `list_signal_logs({ agentId }).summary` and `list_agent_trades({ agentId }).summary`.
- **`get_agent_open_positions`**: call `get_public_agent_open_positions({ agentId, filter: { coinTicker: [...] } })`.
- **`get_public_agent_unrealized_pnl`**: call `get_public_agent_open_positions({ agentId, filter: { signalSource } })`;
  its `unrealizedPnlUsd` is the figure.
- **`list_session_agent_positions`**: call `list_user_active_positions()`; each position carries
  `marketGridSessionId`.
- **`get_order_status`**: call `list_agent_open_orders()` for the platform's record, `get_open_orders()` for the
  venue's.
- **`get_decision_order_attribution`**: call `list_agent_open_orders()`, `list_user_active_positions()` and
  `list_agent_trades()`; each row names its `decisionId`.
- **`list_entry_decisions`**: call `list_signal_logs({ agentId })`, then `get_signal_log({ agentId, logId })`.
- **`get_agent_fund_allocation`**: call `get_agent_budget({ agentId })` for `haltedAt`, `haltReason` and
  `perTradePushEnabled`.

### Added tool and fields

- **`get_public_agent_open_positions({ agentId, filter })`** serves an agent's open book, newest open first. Each
  row carries its decided `stopLoss` and `takeProfit` and its live `mark` (`unrealizedPnlUsd`, `movePercent`,
  `roePercent`; `null` when the coin has no usable mark), beside the marked rows' `unrealizedPnlUsd` and an
  `unpricedPositionCount`. The row's open instant is `openedAt`; `leverage` and `signalLogId` are never null, and
  there is no `timeHorizon`. An archived or unknown agent reads as no positions.
- **`list_agent_trades`** rows carry `decisionId`, the key `get_trade_outcome_by_decision` takes. The tool accepts
  `q` (1–64 characters after trimming).
- **`list_agent_open_orders`** rows carry `exchangeOrderId` (`null` until the venue acknowledges), `cloid` and
  `decisionId`, so an agent order joins `get_open_orders` and chains to its decision.

### Reshaped output — something you read moved

- **`list_signal_logs`** serves the My Agents Signals tab's read: `{ signals, nextCursor, summary }` across every one
  of your agents unless `agentId` narrows it. Each row names its agent and carries `rejection`, the reason and detail
  of the signal's rejected agent position, `null` otherwise.
- **`list_user_active_positions`** serves every position once, in `positions`. Each `agents` entry keeps its group
  figures and loses its nested `positions`.

### Rejected input — a key you sent is refused

- **`list_signal_logs`** refuses `direction`, `terminalStatus` and `signalSource` as unrecognised keys. Its `agentId`
  is optional, and it accepts `coinTicker`, `q`, `cursor` and `limit` (1–50, default 10).

### Removed fields — a value you read is gone

- **`skippedCount`** leaves `get_public_agent_signal_performance`; it was always `0`. `skipCount` counts the SKIP
  decisions, and `blockedCount` counts the agent's ineligible attempts.
- **`availableUsd`, `lifetimeAllocatedUsd` and `lifetimeRecalledUsd`** leave the `allocation` that
  `halt_intelligence_agent`, `resume_intelligence_agent` and `set_agent_per_trade_push` return; it is now
  `{ agentId, haltedAt, perTradePushEnabled }`. The three figures were zero on every agent.

### Declared result size

- **`list_signal_logs` and `list_agent_trades` declare the configured result cap.** A page past it is refused with
  `nextAct: narrow`; ask again with a smaller `limit`.

## Contract history — v124 (an agent's record is its thought log and its activity feed)

**Breaking at v124: three agent-record tools leave the catalog you discover, and a thought-log entry loses a
field.** v124 is the contract on top of v123.2.0. Reconnect the proxy, or restart it, so discovery reads the new
catalog.

### Removed tools — something you called is gone

Each was a duplicate door onto the two per-agent reads. A call naming one is answered as an unknown tool; there is
no alias.

- **`get_agent_journal({ agentId, limit })`**: call `get_agent_thought_log({ agentId, limit })` and
  `get_agent_activity_feed({ agentId, limit })`. Read the owner's `username` from `get_account_state()`.
- **`get_user_thought_log`**: call `get_agent_thought_log({ agentId })` for each agent
  `list_intelligence_agents()` lists. Read a trade's reasoning from `get_signal_log`, and an arena entry's reasoning
  from `list_my_market_grid_entries` and `get_my_market_grid_entry`.
- **`get_user_activity_feed`**: call `get_agent_activity_feed({ agentId })` for each agent
  `list_intelligence_agents()` lists.

### Reshaped output — a field you read is gone

- **`get_agent_thought_log` entries no longer carry `marketSnapshot`.** For an arena decision it held the agent's
  whole resolved prompt, larger than the result cap, so a page holding one could not be served at all, even at
  `limit: 1`, and no later entry could be reached. Each entry still carries its outcome, written reasoning, grid pick
  and parsed picks, confidence and the floor enforced against it, its usage-event link and its creation instant.

### Declared result size

- **`get_agent_thought_log` declares the configured result cap.** A page past it is refused with
  `nextAct: narrow`; ask again with a smaller `limit`.

### Descriptions

- `get_agent_thought_log` names both decisions it records: an arena grid decision and a trade thesis
  (`AGENT_TRADE_THESIS`, whose full pipeline is `get_signal_log`).
- `get_agent_activity_feed` names the event families its rows carry: arena auto-submit triggers and grid outcomes,
  cost-limit and insufficient-funds blocks, funds committed to a trade or a wager, halts and admission blocks, and
  lifecycle events.

## Contract history — v122 (only an officer's own turn records a review)

**Breaking at v122: two officer review tools leave the catalog you discover.** v122 is the contract on top of v121.
Reconnect the proxy, or restart it, so discovery reads the new catalog.

### Removed tools — something you called is gone

- **`get_officer_review_context` and `submit_officer_review`** are published only to a Strategy Officer's own turn,
  which runs on BattleGrid's server. A call naming either through this proxy is answered as an unknown tool. A second
  opinion on an officer's review is your own reading, never a record.

### Added tool and fields

- **`run_officer({ officerId })`** runs one of your officers now, as its schedule would, and answers before any
  review starts: `QUEUED` with `agentCount`, `NOTHING_TO_REVIEW` (nothing queued or billed) or `ALREADY_QUEUED`. It
  follows `commanderAccess` from `get_account_state`, not `llmAccess`.
- **`pendingRun`** on each officer `list_officers` and `get_officer` serve: `{ state, queuedAt }` while a run is
  waiting or running, otherwise null. **`presets`** on `list_officers`: the starting points a new officer is
  staged from.
- The **Officers** workflow routes from `list_officers` to the `battlegrid-officers` skill.

## Contract history — v123 (a metric's code states its indicator's length)

**Breaking at v123: eighteen report header stems are renamed.** v123 is the contract on top of v122. Reconnect the
proxy, or restart it, so discovery reads the new schemas.

### Rejected input — something you send is no longer accepted

- **A condition column or a `{…}` Market Read marker naming a retired header is refused.** A metric's code now ends
  with its indicator's single length: `CCI` → `CCI20`, `ADX` → `ADX14`, `ATR` → `ATR14`, `BBwidth` → `BBwidth20`,
  `pctB` → `pctB20`, `donchianHi` / `donchianLo` → `donchianHi20` / `donchianLo20`, `donchianHiPrior` /
  `donchianLoPrior` → `donchianHiPrior20` / `donchianLoPrior20`, `donchianBrkHi` / `donchianBrkLo` →
  `donchianBrkHi20` / `donchianBrkLo20`, `bbUpper` / `bbLower` → `bbUpper20` / `bbLower20`, `willR` → `willR14`,
  `stochRSI` → `stochRSI14`, `DIplus` / `DIminus` → `DIplus14` / `DIminus14`, `RVOL` → `RVOL20`. Every suffix and
  prefix is kept (`ADX14_state`, `dist_donchianLo20`, `RVOL20_rank_hi`). Metric **keys** do not move (`ADX`, `RVOL`,
  `DONCHIAN_UPPER`), so a column you author by key is unchanged. Stored strategies, agents, drafts and open
  positions are rewritten on the server.

### Reshaped output — something you read moved

- **Rendered headers, condition columns, glossary entries and catalog `code` values serve the new stems.** A client
  that matches a header by its old text no longer finds it.
- **`list_strategy_vocabulary`'s `budgets` gains required `marketReadChars`**, the Market Read bound. A strategy's
  `marketReadText` now runs to 4,000 characters, where 2,000 was the bound.

### Widened input

- **Seven metric keys are added:** `CLOSE_LOCATION`, `PRIOR_SWING_FRACTAL_HIGH`, `PRIOR_SWING_FRACTAL_LOW`,
  `SWING_FRACTAL_HIGH_BARS_AGO`, `SWING_FRACTAL_LOW_BARS_AGO`, `CMF20` and `EMA8`.

## Contract history — v120 (the readiness ladder is three milestones)

**Breaking at v120: `get_onboarding_requirements` reshapes its rungs and re-specifies its counts.** v120 is the
contract on top of v119. No input schema moves, so nothing you send is refused that v119 accepted. Reconnect the
proxy, or restart it, so discovery reads the new schema.

### Reshaped output — something you read moved

- **Each rung's `lane` is gone; `milestone` takes its place.** Every entry of `requirements[]` names one of
  `ACCOUNT` (trading wallet, USDC deposit, agent brain), `AUTHORIZE` (agent trading, agent wagers, unified-account
  activation) or `DEPLOY` (playbook, agent, armed radar, arena deployment). A strict client that reads `lane` fails
  to parse the response.
- **`milestones[]` is added**, one per milestone in ladder order: `id`, `complete`, `completedRungCount`,
  `requiredRungCount` and `progressPercent`, an integer from 0 to 100 that the server computes.

### Re-specified values — same field, new meaning

- **`completedCount` / `totalCount` count milestones** — complete milestones out of three — not spine rungs.
- **Agent wagers and unified-account activation are required.** `battleReady` (and `status: BATTLE_READY`) now
  needs every milestone; only the arena deployment is optional, and it is what `nextBranch` names while open.
- **`next` is the first open required rung.** Under `NEEDS_ATTENTION` (armed agents, a known gap) it is the first
  open rung armed trading depends on, so an unsigned wagers consent or an unactivated account is setup, never an
  alert.

## Contract history — v119 (an array names its scope once)

**Breaking at v119: a field every row repeated moves to the response, and three repeated fields are gone.** v119 is
the contract on top of v118.1. No input schema moves, so nothing you send is refused that v118.1 accepted. Reconnect
the proxy, or restart it, so discovery reads the new schemas.

### Reshaped output — something you read moved

- **The agent and its owner** move from each row to the response as `agentId` and `userId`, on `list_gate_blocks`,
  `get_agent_thought_log` and `list_entry_decisions` (`entries[]`), `get_agent_activity_feed` (`events[]`),
  `get_agent_journal` (`recentThoughts[]`, `recentActivity[]`) and `list_trade_outcomes` (`outcomes[]`).
- **The agent** moves to the response as `agentId` on `list_signal_logs` and `get_public_agent_signal_logs`
  (`entries[]`) and on `get_agent_automation_status` (`assignments[]`).
- **The owner** moves to the response as `userId` on `get_user_thought_log` (`entries[]`), `get_user_activity_feed`
  (`events[]`), `list_pending_approvals` (`approvals[]`) and `list_intelligence_agents` (`agents[]`). Each row keeps
  the agent it belongs to, and each agent keeps its own capabilities.
- **The screened agent** moves to the response as `agentId`, `agentName` and `strategyTimeframe` on
  `get_agent_coin_qualification`; each of its `verdicts[]` drops them.
- **The session** moves off each row: `list_session_agent_positions` drops `marketGridSessionId` from every position,
  flat and grouped, and carries it once on the response. `get_market_grid_results` drops `sessionId` from each of
  `resolutions[]` and `players[]`; read `session.id`.
- An empty page still names its scope.

### Removed fields — something you read is gone

- **A trade outcome's `createdAt`** on `list_trade_outcomes` and `get_trade_outcome_by_decision`. Read `closedAt`,
  which carried the same instant.
- **A public realized trade's `outcomeId`** on `get_public_agent_realized_trades`. Read `positionId`, which is now
  never null.
- **A score breakdown captain's `symbol`** on `get_market_grid_results` (under `players[]` and `playerGrids`). Read
  `coinId`, which named the same coin.

### Behaviour behind unchanged schemas

- **A UUID you send is read in its lower-case spelling,** so the id a response names is the id each of its rows
  answers to, whatever case you sent it in.

## Contract history — v118.1 (a server fault says whether repeating is safe)

**Nothing you send is refused that v118 accepted.** v118.1 is the contract on top of v118. No input schema moves.
Reconnect the proxy, or restart it, so discovery reads the new annotation below.

### Added fields

- **`details.correlationId`** is on every error envelope. The server mints it once per call and writes it on that
  call's one log entry, so quote it when you report a failure.
- **`details.retryable`** is on a server fault: `SERVICE_UNAVAILABLE` from an unavailable dependency, and every
  `INTERNAL_ERROR`. It says whether repeating the same call unchanged is safe, never that it will succeed:
  - `true` means a repeat has no additional effect. If the repeat is then refused, follow that refusal;
  - `false` on `SERVICE_UNAVAILABLE` means the call may have taken effect, so read the current state before
    repeating it;
  - `false` on `INTERNAL_ERROR` means repeating fails the same way;
  - absent, on any typed refusal, means its message and `nextAct` say whether repeating helps.

### Reclassified

- **A dependency the server could not use answers `SERVICE_UNAVAILABLE`**, where it answered `INTERNAL_ERROR`. That
  covers a dropped database or Redis connection, a serialization failure or deadlock, a network timeout, and the
  exchange budget declining to admit a call. `retryable` is `true` for a tool that declares `readOnlyHint` or
  `idempotentHint`.
- **`reset_agent_drawdown_baseline` declares `idempotentHint: false`.** Each call moves the drawdown baseline to now,
  so a repeat forgives any loss realized in between.

## Contract history — v118 (a refused argument is the house error envelope)

**Breaking at v118: an argument refusal is JSON, and the scope check comes first.** v118 is the contract on top of
v117. No schema moves, so nothing you send is refused that v117 accepted. Code that read the SDK's refusal sentence
must read the envelope instead.

### Reshaped output — something you read has a new shape

- **A call whose arguments the tool's schema refuses** is an `isError` result whose text is the same JSON envelope
  every other refusal uses: `{ "code": "VALIDATION_ERROR", "message", "details": { "issueCount", "issues" } }`. It
  was the SDK's `Input validation error: …` sentence.

### Refusal vocabulary

- **`details.issues`** holds the first 20 issues in the order the parse found them. Each is `{ path, message }`:
  - `path` is where the issue is, as segments within the arguments object, and `[]` is the arguments object itself;
  - `message` is the schema's own text, so a remedy the schema appends to an issue reaches you unchanged.
- **`details.issueCount`** is how many issues the parse found. It exceeds the length of `issues` when more than 20
  were found.
- **An unrecognised key** is reported at the path of the object it was sent on, by an issue whose message names the
  key. A retired argument therefore shows up as an issue on its parent object, not as a path ending in its own name.
- **`message`** is the first issue's message.
- **The refusal carries no `details.nextAct`.** Recover by making the same call with corrected arguments. A refusal of
  a draft's staged content still carries `nextAct: "stage"`, so the two are told apart by `details.issues`.

### Behaviour behind unchanged schemas

- **The required scope is checked before the arguments are parsed.** A credential without the tool's scope is refused
  `FORBIDDEN` with `details.requiredScope` whatever it sends. Before, an argument object the schema refused was
  answered by the parse first.

## Contract history — v117 (decided changes read at their horizon bar)

**Breaking at v117, behind unchanged schemas.** v117 is the contract on top of v116; no input or output schema moves.

### Rejected input — something you send is no longer accepted

- **A verdict carrier or hold that reads a change over a horizon above the strategy timeframe is refused.** That is
  `chg4h` and `chg24h` on a `1h` strategy, and `oiRegime` (the `1h` change) below `1h`. Such a change is a developing
  read whatever its selector.
  - **Where it is refused:** a strategy save, draft stage or preview, refused `CONDITION_VERDICT_READ_ILLEGAL` or
    `CONDITION_HOLD_ILLEGAL`. Restoring an archived strategy that holds one is refused the same way until it is
    repaired.
  - **What the refusal says:** it names the carrier and the column, with a remedy that reads a horizon at or below
    the strategy timeframe.

### Behaviour behind unchanged schemas

- **A change is the frame's price against its horizon bar's open.** A decided frame reads it exactly where it read
  UNRESOLVED, and a horizon whose bar was not read is UNRESOLVED where it read FALSE.

## Contract history — v116 (the server moves to MCP SDK v2 and protocol 2026-07-28)

**Breaking at v116: `test_generate_deployment_grid` takes its payload at the top level.** v116 is the contract on top
of v115.1. Reconnect the proxy, or restart it, so discovery reads the new schemas.

### Rejected input — something you send is no longer accepted

- **`test_generate_deployment_grid` takes `presetId`, `slots`, `simulatedRegime?`, `regimeReferenceCoinId?` and
  `regimeTimeframe?` as top-level arguments.** A call that still wraps them in `request` is refused naming `request`.
  `preview_deployment_resolution`, `preview_radar_resolution` and `get_strategy_section_template` keep their `request`.

### Behaviour behind unchanged schemas

- **Schemas are JSON Schema 2020-12**, the 2026-07-28 default dialect, and still declare no `$schema`. A named shape
  (`marketGridEntryCellAxis`, `conditionNode`, `conditionColumn`, `conditionHold`) moves from the root `definitions`
  to the root `$defs`, referenced as `#/$defs/<name>`, and a described or optional use publishes as
  `{ $ref, description? }` rather than `{ description?, allOf: [{ $ref }] }`. Acceptance does not move.
- **The endpoint's own refusals carry new JSON-RPC codes:** `-31401` (no valid credential), `-31403` (no `mcp:read`),
  `-31405` (any method but `POST`) and `-31429` (over the request budget), where each carried `-32000`. The HTTP status
  and `Retry-After` do not move.
- **An unknown tool name is a JSON-RPC `-32602` error**, where it was an `isError` result, and argument errors name
  each issue as `path: message`.
- **A 2025-era HTTP client receives each response as a one-event `text/event-stream`**, where it received
  `application/json`; a 2026-07-28 client receives JSON. `GET` and `DELETE` on `/mcp` answer 405.
- **A random submit that carries reasoning records your client's declared name** on its journal row. Through this proxy
  that name is `battlegrid-proxy`.
- **Authorization responses carry `iss`** (RFC 9207).

## Contract history — v115.1 (the server's schema library moves to Zod 4)

**Nothing you send is refused that was accepted at v115.** v115.1 is the contract on top of v115. It deploys together
with v116, so a connected client reads v116's schemas: the named shapes below sit under `$defs` there. Reconnect the
proxy, or restart it, so discovery reads the re-published schemas.

### Behaviour behind unchanged schemas

- **A reused or recursive input shape is named under the root `definitions`**, referenced as `#/definitions/<name>`,
  where it was `#/$defs/<name>`: `marketGridEntryCellAxis` (the 25 `CELL_n` axes of
  `stage_market_grid_entry_draft`), `conditionNode` (the recursive condition tree), `conditionColumn` and
  `conditionHold`. A described or optional use publishes as `{ description?, allOf: [{ $ref }] }`.
- **Schemas spell more of what they already checked:** a uuid, date-time or email field adds its `pattern`, an
  integer its bounds at ±9,007,199,254,740,991, a discriminated union is `oneOf` and a literal union `anyOf` of
  `const`s. Acceptance does not move.
- **The slot and condition members of a slot set** (`preview_radar_resolution` and `preview_deployment_resolution`
  `SLOTS`, `test_generate_deployment_grid`) publish without `additionalProperties: false`. They always dropped an
  unknown key, so a slot you read can be sent back as it is.
- **Validation messages take Zod 4's wording**, in the argument errors and a refusal's `message`: `Required` becomes
  `Invalid input: expected string, received undefined`, and `Unrecognized key(s) in object: 'x'` becomes
  `Unrecognized key: "x"`. Codes, fields and envelope keys do not move.

### Widened output

- **`get_market_grid_results.playerGrids` states its numeric grid-position keys, and `reasonCodeDetails` on
  `get_signal_log` and `get_public_agent_signal_log_detail` its reason-code keys, as `propertyNames`.** The results
  always carried exactly these keys.
- **`stage_agent_draft`'s `STRATEGY_BINDING.strategyId`** no longer carries the agent id's description.

## Contract history — v114 (every paginated read takes the same cursor)

**Breaking at v114: the radar close-decision read pages by cursor, and old cursors expire.** v114 is the contract on
top of v113. Reconnect the proxy, or restart it, so discovery reads the new schemas.

### Rejected input — something you send is no longer accepted

- **`before` on `get_radar_close_decisions`.** Omit `cursor` for the first page, then send the `nextCursor` the
  previous page returned. `before` is refused as an unrecognised key naming it; nothing translates it.
- **A cursor another read served, or one served before v114,** is refused naming `cursor`. Every cursor is accepted
  only by the read that wrote it; restart a held listing from its first page. Every cursor input is bounded at 2,048
  characters.

### Reshaped output — something you read moved

- **`nextBefore` → `nextCursor`** on `get_radar_close_decisions` (`null` on the last page). A page now holds at most
  `limit` records — it no longer runs past `limit` to finish its oldest bar — and records within one bar order by
  record id. The tool declares a large result narrowed by `limit`.

## Contract history — v113 (one pagination shape: an opaque cursor)

**Breaking at v113: nine reads page by cursor.** v113 is the contract on top of v112. Reconnect the proxy, or restart
it, so discovery reads the new schemas.

### Rejected input — something you send is no longer accepted

- **`page` on the nine paginated reads** — `get_agent_thought_log`, `get_user_thought_log`,
  `get_agent_activity_feed`, `get_user_activity_feed`, `list_gate_blocks`, `list_signal_logs`,
  `list_entry_decisions`, `get_public_agent_signal_logs` and `get_public_agent_realized_trades`. Omit `cursor` for the
  first page, then send the `nextCursor` the previous page returned. `page` is refused as an unrecognised key naming
  it; nothing translates it.
- **A cursor the server did not write** is refused naming `cursor`, before any read.

### Reshaped output — something you read moved

- **`total` → `nextCursor`** on the nine reads (`null` on the last page); the thought-log, activity-feed and
  realized-trades reads also drop `page` and `limit`. `list_gate_blocks` keeps `summary`, which still spans every row.
  Rows come newest first, ties broken by id, so a page boundary never skips or repeats a row.

### Behaviour behind unchanged schemas

- **`list_signal_logs` naming only `signalSource`** now narrows by it; it used to return every source.

## Contract history — v112 (one input name per identity)

**Breaking at v112: three input names retire.** v112 is the contract on top of v111.1. Reconnect the proxy, or restart
it, so discovery reads the new schemas.

### Rejected input — something you send is no longer accepted

- **`symbol` on `get_regime_snapshot` and `get_regime_history`** — send `coinTicker` (default `BTC`).
- **`ticker` on `get_coin_candles` and `get_coin_performance_history`** — send `coinTicker`.
- **`marketGridSessionId` on `list_session_agent_positions`** — send `sessionId`.

  Each retired name is refused as an unrecognised key naming it; nothing translates it. Responses keep `symbol` and
  `marketGridSessionId` where they published them.
- **An unknown coin on two filters.** `list_entry_decisions`' `coinTicker` and the public-profile `filter.coinTicker`
  facet now resolve like every other coin input — `kPEPE` filters `PEPE`, any casing works — and an unknown coin is
  refused naming `coinTicker` or `filter.coinTicker[i]`, where it used to answer an empty page.

## Contract history — v111.1 (every read fits hosted Claude, and a large one says so)

**One refusal is added at v111.1; nothing you send is refused that was accepted.** v111.1 is the contract on top of
v111. Reconnect the proxy, or restart it, so discovery reads the new schemas and the new resource.

### Refusal vocabulary

- **`RESULT_TOO_LARGE`.** A read-only tool whose result would serialize past the server's result-character cap
  (at most 150,000, hosted Claude's tool-result cap) is refused whole, never cut, with details
  `{ limit: "result_chars", actual, maximum }`. `get_market_context` (fewer `modules`), and `get_agent_journal`,
  `list_gate_blocks` and `list_market_grid_sessions` (a smaller `limit`) add `nextAct: "narrow"`; a read with no
  input that asks for less adds none. A tool that writes is never refused this way. The code also joins the draft
  diagnostics' `code` enum.

### Behaviour behind unchanged schemas

- **The server instructions are an index within 4,096 characters**, the length Claude reads: the rules every session
  needs, then one routing line per workflow naming its entry tool and skills. The workflow cards move to the
  `battlegrid://guide/workflows` resource, and the grid format stays in `battlegrid://reference/grid-format`.
- **Ten large reads declare `_meta["anthropic/maxResultSizeChars"]`** equal to the server's cap, so Claude Code keeps
  their results in the conversation rather than moving them to a file.
- **Input schemas hold each reused or recursive shape once, under named `$defs`**, where they pointed into a sibling
  property; they accept exactly what they accepted. No schema publishes `{ "not": {} }`, and four strategy outputs
  stop publishing `conditionVerdicts`, a property no response carried.
- **Descriptions name their parameters instead of listing the members of an input enum**; the enum is the list.

## Contract history — v111 (the draft tools take their arguments at the top level)

**Breaking at v111: every draft-lifecycle tool takes its id, `draftVersion` and payload as top-level
arguments.** v111 is the contract on top of v110.13. Reconnect the proxy, or restart it, so discovery
reads the new schemas.

### Rejected input — something you send is no longer accepted

- **The `request` envelope on the twenty-five draft-lifecycle tools** — `stage_`, `get_`, `commit_` and
  `discard_<kind>_draft`, and `list_<kind>_drafts`, for the agent, strategy, Arena deployment, radar deployment
  and Market Grid entry kinds. The fields that sat under `request` — the kind's id (`agentId`, `strategyId`,
  `presetId`, `coinId` or `sessionId`), `draftVersion`, `axes`, `expectedRevision` and `cursor` — are now the
  tool's own top-level arguments. A call that still wraps them in `request` is refused as an unrecognised key
  naming `request`; nothing translates it. A refusal's path into the payload loses its leading `request`.
- **A number sent as a string** stays refused at the new top level, as it was under `request`: a
  `draftVersion` of `"0"` is refused naming `draftVersion`.

### Behaviour behind unchanged schemas

- **`request` stays exactly where its payload is a union or a refinement**: `get_strategy_section_template`,
  `preview_radar_resolution`, `preview_deployment_resolution` and `test_generate_deployment_grid`. A draft
  preview's `draftVersion` stays inside their `request`. Their schemas do not move.
- **A retried commit replays across the cutover.** Its idempotency key is still the entity id and the
  `draftVersion`, so a commit retried in the new shape returns the first commit's receipt.
- **On a multi-account proxy, `account` sits beside a draft tool's own arguments**, as it does beside every
  other flat tool's. The proxy still strips only `account`.
- **Each `get_<kind>_draft` description states how long a `draftVersion` holds** — every write to the draft
  moves it — and, for every kind but the strategy, the event that ends the kind's drafts: a Market Grid
  session leaving PENDING, an agent's deletion, a deployment's un-deploy.

## Contract history — v110.9 (the price zone reads the channel of the bars before)

**Served values move at v110.9; no schema moves.** v110.9 is the contract on top of v110.8. Nothing you send
is refused.

### Behaviour behind unchanged schemas

- **`zone` (`PRICE_ZONE`) classifies the price against the channel of the 20 bars before the classified one**
  (`DONCHIAN_UPPER_PRIOR` / `DONCHIAN_LOWER_PRIOR`). `breakout high` and `breakdown low` now hold on a close
  beyond that channel: they are the label form of `dist_donchianHiPrior gt 0` and `dist_donchianLoPrior lt 0`.
  Against the same-bar channel, which includes the bar's own high and low, they could never be read. A `zone`
  clause's condition levels are the two prior rails.
- **`near high` and `near low` are the outer fifth of that channel by position**: at least 0.8 of the way from
  the low to the high, or at most 0.2. Before, they meant within 1% of price of an edge. The nearer edge wins,
  and the band widens with the channel. A channel with an absent rail or no width reads `null`.

## Contract history — v110.6 (the Donchian channel as of the bar before)

**Additive at v110.6: two Donchian metric keys, and level-interaction labels judged against the level in
force when the bar opened.** v110.6 is the contract on top of v110.5. Nothing you send is refused.

### Widened enum — something new you can send

- **`DONCHIAN_UPPER_PRIOR` and `DONCHIAN_LOWER_PRIOR`** (codes `donchianHiPrior`, `donchianLoPrior`)
  in every tool that takes a column (`stage_strategy_draft`, `preview_strategy_report`,
  `get_strategy_column_contract`, `get_metric_construction_hints`): the 20-bar channel edges as of the
  bar before, Pine's `ta.highest(high, 20)[1]` and `ta.lowest(low, 20)[1]`. The close-based Donchian
  breakout is `dist_donchianHiPrior crossesAbove 0`; the state "close above the prior 20-bar high" is
  `dist_donchianHiPrior gt 0`; a failed breakout is `donchianHiPrior_lvl is reject_from_below`. They take
  `levelInteraction` and not the cross-coin `rank`. Their history begins when the server deployed them.

### Behaviour behind unchanged schemas

- **`levelInteraction` decides the side and the break against the level in force when the bar opened**:
  the bar's own reading for a level fixed before the bar, the previous bar's reading for a level computed
  from its own bar. Labels move on `DONCHIAN_BROKEN_HI`, `DONCHIAN_BROKEN_LO`, `SWING_FRACTAL_HIGH`,
  `SWING_FRACTAL_LOW`, `ICHI_SPAN_A`, `ICHI_SPAN_B` and `ICHI_LAG`, only on bars where the level stepped
  across the prior close and on the bar a level first appears (null becomes a label). No other level's
  label moves. The transform's `formula` and `nullBehavior` text say so.

## Contract history — v110 (a metric names the one line it reads)

**Breaking at v110: the metric keys `MACD`, `PPO` and `KC_MID` are refused.** v110 is the contract on
top of v109. The catalog now offers each oscillator's line and signal beside its histogram, so the
histogram keys say which line they read, and every indicator member the server publishes is a metric
or reads through one.

### Rejected input — something you send is no longer accepted

- **The metric keys `MACD` and `PPO`** are refused by every tool that takes a column
  (`stage_strategy_draft`, `preview_strategy_report`, `get_strategy_column_contract`,
  `get_metric_construction_hints`). Author `MACD_HIST` and `PPO_HIST` — the same histograms.
- **The metric key `KC_MID`** is refused. The Keltner basis is the 20-period EMA: author `EMA20`.
- **The header codes `MACD`, `PPO` and `ROC`** render as `MACDhist`, `PPOhist` and `ROC12`, so a
  condition or Market Read marker naming `MACD_cross`, `PPO_trend` or `ROC_1h` is refused; address
  `MACDhist_cross`, `PPOhist_trend`, `ROC12_1h`. Strategies, agents and drafts already stored are
  rewritten by the server; only what you send changes.

### Widened enum — something new you can send

- **Seven metric keys**, each reading a member the server already computes: `MACD_LINE` and
  `MACD_SIGNAL` (codes `MACDline`, `MACDsig`), `PPO_LINE` and `PPO_SIGNAL`, `ROC15`, and the Donchian
  break memory `DONCHIAN_BROKEN_HI` and `DONCHIAN_BROKEN_LO`. The MACD line's zero cross is
  `MACD_LINE × crossDetect`; the signal-line cross is `MACD_HIST × crossDetect`.

### Widened output

- **`gloss` is required on every catalog metric entry** (`get_metric_construction_hints`), every
  vocabulary metric and every study (`list_strategy_vocabulary`): what the metric is, and what a
  study reads and each number in its label means — `MACD (12, 26, 9)` is the 12- and 26-period EMAs
  and the 9-period signal.

## Contract history — v109 (a player's picks are entered through their entry draft)

**Breaking at v109: `submit_market_grid` and `update_market_grid` are removed.** v109 is the contract on
top of v108. A player's picks for a session live in their Market Grid entry draft — the same draft their
builder on the session page writes as they pick — and an entry is placed or changed by committing it.

### Rejected input — something you send is no longer accepted

- **`submit_market_grid` and `update_market_grid`** leave discovery with no alias. A call gets the
  standard unknown-tool refusal. Play is stage → get → commit:
  `stage_market_grid_entry_draft({ request: { sessionId, draftVersion, axes } })` with one
  `CELL_n: { cell: { coinId, prediction } }` per grid position (`CELL_0` is the captain) and a
  `RATIONALE` carrying the reasoning, confidence, model name and per-cell pick reasoning the removed
  tools required; `get_market_grid_entry_draft` for the diff, diagnostics and impact; then
  `commit_market_grid_entry_draft({ request: { sessionId, draftVersion, expectedRevision } })` on the
  player's word. `random_submit_market_grid` and `submit_agent_grid` are unchanged.

### Added tools

- **`get_market_grid_entry_draft`, `stage_market_grid_entry_draft`, `discard_market_grid_entry_draft`
  and `list_market_grid_entry_drafts`** (`mcp:read`) read and stage the player's picks for free: no
  entry, fee, deposit or LLM access. **`commit_market_grid_entry_draft`** (`mcp:wager`) enters a session
  the player has not entered, charging the session's entry fee (the read's `impact.entryFee`), or
  replaces a live entry's picks for no fee.

### Refusal vocabulary

- **An entry that already exists is a revision `CONFLICT`** naming the live entry's revision, with
  `nextAct: get_draft`: read the draft again and commit over the revision it returns.

## Contract history — v108 (conditions are the only entry gate; signal rules are removed)

**Breaking at v108: signal rules, the aggregate-score gate and the required-count gate are removed.**
v108 is the contract on top of v107. A strategy's deterministic entry gate is its conditions: a
required condition, or a condition that carries a verdict. A strategy that declares neither never
trades, and its draft says so with the warning `NO_ENTRY_CONDITION`.

### Removed tools

- **`simulate_aggregate_score`, `list_strategy_signals`, `get_strategy_signal_definition`,
  `derive_strategy_rule_view` and `get_coin_signal_preview`** leave discovery with no alias. A call
  gets the standard unknown-tool refusal.

### Rejected input — something you send is no longer accepted

- **`stage_strategy_draft` refuses the `SIGNAL_RULES` and `SETUP_GATES` axes** as unrecognized keys.
  The ATR floor `minAtrPct` is staged in the `TRADE_LEVEL_POLICY` axis, beside the stop-loss multiples
  and the risk-reward minimum; a `TRADE_LEVEL_POLICY` stage without it is refused.
- **`decide_trade` cites `entry.conditionChecklist`**: 1–8 items `{ conditionKey, verdict,
  interpretation }` over the decision's evaluated entry conditions, each key at most once, `CONFIRM`
  only on a condition that read TRUE. `signalChecklist` and `signalModulesUsed` are refused.
- **The signal-log and agent-profile filters refuse `dominantBias`.**

### Reshaped output — something you read has moved or been removed

- **Strategies, agents and drafts** lose `signalRules`, `signalRuleTally`, `minAggregateScore` and
  `minRequiredCount`; the trading-config catalog loses the gate dial steps.
- **Qualification and scans** (`get_agent_coin_qualification`, `scan_agent_coins`, `scan_coin_agents`)
  lose the score and required-count gates, the score shortfall and the signal readings. Scan rows rank
  qualifying first, then by ticker or agent name.
- **Radar reads** lose every score field: the activity events, the close decision, the curve samples
  (`{ at, atrPct, qualified }`) and the curve digest.
- **Entry decisions** carry `conditionChecklist` in place of `signalChecklist` and `signalModulesUsed`.
  The public signal-log detail serves it as `{ name, outcome }` only.
- **Signal logs and signal performance** lose the aggregate score, bias, conflict and count fields; a
  signal-log detail loses its scorecard and serves `candidateLevels`. The agent explorer loses its
  average score.

### Narrowed enums

- **The qualification and screen reasons lose `AGGREGATE_BELOW_MIN` and `REQUIRED_COUNT_BELOW_MIN`
  and gain `NO_ENTRY_CONDITION`**, which is the first reason a strategy fails. The attempt reasons lose
  `NO_ALLOCATED_SIGNALS`, and the error codes lose `REPAIR_REQUIRED`.

A client that stages a signal rule or a gate, cites a signal in `decide_trade`, or reads a score field
breaks at v108, which is why this is a MAJOR.

## Contract history — v107.1 (an arena entry is recorded before its fee moves)

**Additive at v107.1: a paid entry can be recorded while its fee confirms.** v107.1 is the contract on top
of v107. The server now records your entry first, then sends the fee, then settles the entry on the
venue's answer, so a fee can never move for an entry that was not recorded. No input changes.

### Widened output

- **`submit_market_grid`, `random_submit_market_grid` and `submit_agent_grid` results gain
  `entryStatus`**: `ENTERED`, or `PAYMENT_PENDING` when the entry is recorded and its fee is still
  confirming at the venue. A payment-pending entry plays once its fee lands before lock; otherwise it is
  released, and a fee that lands after that is refunded.
- **`entryState` gains `PAYMENT_PENDING`** on `get_my_market_grid_entry`. `list_my_market_grid_entries`
  shares the element schema but never returns one.

### Refusal vocabulary

- **`details.wagerErrorCode` gains `ACCOUNT_NOT_UNIFIED`** on the three submit tools: an entry fee is
  paid only from a unified-collateral account (`unifiedAccount` or `portfolioMargin`).

### Behaviour behind unchanged schemas

- **`check_market_grid_submission` answers `hasSubmitted: true`** for a payment-pending entry.
- **`update_market_grid` refuses a payment-pending entry** with `CONFLICT` until it is in play.

## Contract history — v106 (the Opening Bell: a session starts at its scored candle's open)

**Breaking at v106: Two-Look entry is retired. A deployment slot drops `entryStrategy`, and a
deployment draft refuses one.** v106 is the contract on top of v105.5. Every automated entry now looks
once, inside the Opening Bell window: from `startsAt` (the open of the one candle a session scores)
until `lockAt` (entries close).

### Reshaped output — something you read has moved or been removed

- **`entryStrategy` leaves every deployment slot**: `get_deployment_policy`, `list_deployment_policies`,
  `get_deployment_policy_draft`, `pause_deployment_policy`, `delete_deployment_policy`,
  `preview_deployment_resolution` and `test_generate_deployment_grid`.

### Rejected input — something you send is no longer accepted

- **`stage_deployment_policy_draft` refuses `entryStrategy`** on a `RULES` rule and on the
  `DEFAULT_SLOT`, as an unrecognized key. `preview_deployment_resolution`'s `SLOTS` subject and
  `test_generate_deployment_grid` no longer publish the key, and they strip it if it is sent.

### Widened output

- **Every Market Grid session surface gains `startsAt`**, the Opening Bell. That covers
  `get_market_grid_session`, `list_market_grid_sessions`, `get_market_grid_results`, and a deployment's
  target session and open entries. A Coin Grid summary's `startsAt` equals its `lockAt`.
- **`get_agent_prompt_context_preview`'s market context gains `startsAt` and
  `millisecondsSinceOpeningBell`**, both nullable.

### Behaviour behind unchanged schemas

- **`lockAt` keeps its name and now means "entries close"**, the end of the Opening Bell window, a
  fixed fraction of the session's duration after `startsAt`. Read `startsAt` for when a session starts
  or what it scores. Submitting, editing and cancelling stay open until `lockAt`.
- **`SESSION_START` rules match `startsAt`.**

A client that reads `entryStrategy` from a slot, or stages one into a deployment draft, breaks at v106,
which is why this is a MAJOR.

## Contract history — v103 (a column's contract carries its read size, measurement and series home)

**Breaking at v103: a transform entry drops `sideRequired` and `operandRequired`, and
`get_strategy_column_contract` validates its ticker as a coin symbol.** v103 is the contract on top of
v102.1.1, which changed only two deployment-draft input descriptions.

### Reshaped output — something you read has moved or been removed

- **`sideRequired` and `operandRequired` leave every transform entry** `get_metric_construction_hints`
  serves. Each restated a field the same entry already carries: read
  `authoring.parameters.side.required` and `authoring.parameters.inputs.required` instead, where an
  absent parameter means the transform does not accept it.

### Rejected input — something you send is no longer accepted

- **`get_strategy_column_contract`'s `benchmarkTicker` is a coin symbol**: trimmed, 1–20 characters of
  the coin-symbol charset. Any non-empty string was accepted before.

### Widened input — something new you can send

- **The fixed `64` maximums leave strategy authoring**: a column's `window` and `offset`, a custom
  section's `columns` and the `conditions` arrays. The configured budgets `list_strategy_vocabulary`
  serves under `budgets` judge them instead — `sectionColumns`, `strategyConditions`,
  `conditionClauses` and `columnLookback`. `window` and `offset` keep their integer floors.

### Widened output

- **The column contract gains `lookback`, `measurement` and `seriesHome`.**
  - `lookback: { used, cap }` — the bars the column reads, against the lookback budget a save holds it to.
  - `measurement: { transform, chainedTransform }` — how each transform reads its series: `readShape`,
    `windowUnit`, `priceBasis` and `nullPolicy`. `chainedTransform` is `null` for an unchained column.
  - `seriesHome` — where the metric's series is kept: `candle`, `history`, or `null` when it has none,
    which is why a series transform does not compose on it.
- **`list_strategy_vocabulary` gains `conditionGrammar`**: the group depth, the operator and group
  operator vocabularies and the verdicts a condition is written in.
- **A category example gains `clause`**: `{ op: 'between', low, high }`, or `null` for an example with
  no recipe clause. The structure family gains two recipes — `VWAP × distance` held `between -2 2`
  ("price within ±2% of VWAP") and `STRUCT_ZONES × nearestZoneDist(support)` held `between 0 1.5`
  ("approaching support").
- **A `window` or `offset` declaration gains `minimum`**, the smallest value the transform accepts.

### Behaviour behind unchanged schemas

- **A column whose read size exceeds the lookback budget is refused with
  `REPORT_COLUMN_LOOKBACK_EXCEEDED`** by `get_strategy_column_contract` exactly as by a save, before
  the column is built. A window too large to build was a construction failure before.
- **A value below a declared `minimum` is refused naming the transform that declares it**, including
  a chained transform's window.
- **A spread with the wrong number of operands is refused naming the operand its operand order
  declares.**
- **A `regime` timeframe reference resolves to the anchor's regime rung** when the request names an
  anchor timeframe. It resolved to `null` before.

A client that reads `sideRequired` or `operandRequired`, or sends a ticker outside the coin-symbol
charset to `get_strategy_column_contract`, breaks at v103 — hence the MAJOR.

## Contract history — v102.1 (your agents' trading record)

**Additive at v102.1: three read tools.** v102.1 is the contract on top of v102. Nothing a client sends
is refused and nothing it reads is reshaped.

### Added tools

All three are `mcp:read` and read your own agents only.

- **`list_agent_open_orders`** — the live orders (`PENDING`, `ACKED`, `WORKING`) of the positions your
  agents hold, newest first, each naming its agent.
- **`list_agent_trades`** — your agents' closed trades, newest close first, paged with `nextCursor` and
  narrowed by `coinTicker` and `agentId`, with a `summary` of the whole filtered scope: trade count, win
  count, win rate and net P&L in USD. Another user's agent reads as an empty scope.
- **`get_agents_portfolio_pnl`** — your agents' combined P&L over `24H`, `7D` or `30D`, as 48 dated
  points ending on the period figure.

## Contract history — v102 (your entry history's facets come with the first page)

**Breaking at v102: `list_my_market_grid_entries` moves its counts, summary and agent options under one
`facets` object, sent with the first page only, and every entry gains a payout state.** v102 is the
contract on top of v101.1.

### Reshaped output — something you read has moved or been added

- **`outcomeCounts`, `summary` and `agentOptions` move under `facets`**, unchanged inside it:
  `facets.outcomeCounts`, `facets.summary`, `facets.agentOptions`.
- **`facets` comes with the first page only.** A page you read with a `cursor` carries `facets: null`.
  Keep the first page's facets for the whole scroll: every page of one read shares the same filters, so
  the first page's counts, summary and agent options describe all of them.
- **Every entry gains `payoutState`**, in `list_my_market_grid_entries` and `get_my_market_grid_entry`:
  `RECORDED` once settlement has recorded both of the entry's payouts, `UNDER_REVIEW` if it left one
  unrecorded, and `null` while the entry is in play or cancelled.
- **`facets.summary` gains `payoutsUnderReviewCount`**: how many settled entries the money figures leave
  out because their payout is under review.

### Behaviour behind unchanged schemas

- **An entry under review has `netPnl: null`.** It is listed under `PLAYED` only, never under `PAID` or
  `NOT_PAID`, and the summary leaves both its fee and its payout out of every money figure, so the totals
  stay consistent. Today no entry is under review: the entries settled before settlement recorded both
  payouts now record `0` for the payout they never received, so their net reads the same as before.
- The five filters (`window`, `outcome`, `source`, `agentId`, `cursor`) accept exactly what they
  accepted before. Only the `agentId` description changes: it now points at `facets.agentOptions`.

A client that reads `outcomeCounts`, `summary` or `agentOptions` at the top level, expects them on every
page, or rejects unknown entry fields, breaks at v102 — hence the MAJOR.

## Contract history — v101.1 (swing highs, swing lows and the structure label)

**Additive at v101.1: the catalog gains three swing-structure metrics.** v101.1 is the contract on top of
v101; nothing you send today is refused and nothing you read is reshaped.

### Widened input — something new you can send

- **`SWING_FRACTAL_HIGH` and `SWING_FRACTAL_LOW`** — the most recent swing high and swing low: a bar
  whose high is at or above the two highs before it and strictly above the two after it (Pine's
  `ta.pivothigh(2, 2)` tie rule), and the mirror on the lows. A swing is published from the bar that
  completes its right side — never under its own bar, never from a forming bar — and held until the
  next swing on its side. They are candle price levels: every transform a candle level takes,
  `levelInteraction` included, and they rank across the board as `dist_fractalHi` / `dist_fractalLo`.
- **`SWING_FRACTAL_LABEL`** — the most recent swing against the previous one on its side: `HH` / `LH` for
  a high (an equal high is `LH`), `HL` / `LL` for a low (an equal low is `HL`), `none` when no comparable
  pair is in reach. A held state, value-only; on too short a history it reads nothing.
- **Break of structure** is `dist_fractalHi crossesAbove 0` / `dist_fractalLo crossesBelow 0`; a step of
  the level onto a newly confirmed swing never fires it.

### Widened output

- The catalog and vocabulary surfaces list the three keys, and the authoring digest's `metricKeys` gains
  them.

### Still refused

- The headers are `fractalHi` / `fractalLo` / `fractalLabel`. The `swingHi` / `swingLo` stems retired at
  v53 (the Donchian channel's old names) stay refused: `dist_swingHi` is still `CONDITION_COLUMN_UNKNOWN`.

A client that treats the metric vocabulary as a closed set re-reads it; no request is refused — hence
the MINOR.

## Contract history — v101 (an agent on a radar cannot be archived)

**Breaking at v101: `archive_intelligence_agent` refuses an agent held in any radar deployment, and its
refusal names a fourth blocker.** v101 is the contract on top of v100.

### Narrowed acceptance — the same request, refused where it was accepted

- **`archive_intelligence_agent` refuses an agent that holds a slot in any radar deployment, paused ones
  included.** The input schema is unchanged: a call that archived such an agent before now gets the
  existing `CONFLICT`. A paused radar still holds its slots, so pausing does not clear it. Find the coins
  with `list_radar_deployments`, then commit a radar draft without the agent or call
  `delete_radar_deployment`, and archive again.

### Widened enum

- **`details.archiveBlockers[].reason` gains `RADAR_DEPLOYED`**, after `DEPLOYED`, `OPEN_TRADES` and
  `ACTIVE_SESSION`. Its `detail` reads `in N radar deployment(s)`, counting every radar deployment that
  holds the agent.

### Behaviour behind unchanged schemas

- An archived agent holds no deployment slot in either venue, so `activate_intelligence_agent` arms
  nothing: the agent trades again only once you deploy it.
- A `commit_radar_deployment_draft` or `commit_deployment_policy_draft` that races an archive of one of its
  agents is refused with the existing `CONFLICT`. Read the draft again; its diagnostics name the archived
  agent.

A client that reads `archiveBlockers[].reason` as a closed set, or expects an archive of a radar-deployed
agent to succeed, breaks at v101 — hence the MAJOR.

## Contract history — v100 (what one bar did: level interaction, candle patterns, gaps, runs)

**Breaking at v100: the `bandTouch` transform is retired and `levelInteraction` takes its place; a column
gains a `buffer` knob; the catalog gains twelve bar-geometry metrics.** v100 is the contract on top of
v99.

### Rejected input — something you send is no longer accepted

- **A column naming `bandTouch` is refused** by every tool that takes a column — `stage_strategy_draft`,
  `preview_strategy_report`, `derive_strategy_rule_view`, `get_strategy_column_contract` and
  `get_metric_construction_hints` — as any unknown transform id is. Where you want "where the close sits
  in the bands", read `BB_TOUCH × value`; where you want "what the bar's range did at a band", use
  `levelInteraction` below.

### Widened input — something new you can send

- **`levelInteraction`** classifies the newest bar of a column against a price level as
  `touch_from_below`, `touch_from_above`, `reject_from_below`, `reject_from_above` or `none`. The side is
  where the prior close stood against the prior bar's level. A reject — the range pierced the level and
  the close came back — reports reject, never touch, so "touched or rejected" is an `in` clause over both
  labels of a side. A close through the level reads `none`: the break is `distance crossesAbove 0` (or
  `crossesBelow 0`) over the same level.
  - It is offered on a level with a value at both bars it reads: a candle-homed level (a band, `VWAP`, a
    moving average, `ST_LINE`, `PSAR`, the Ichimoku lines) or a prior-session level or pivot (`PDH`,
    `PDL`, `PDO`, the floor pivots, `PRIOR_TPO_*`). A prior-session level is a single read and takes no
    hold. It is not offered on a price fact (`CLOSE`, `MARK`, `HLC3`), a developing-session level
    (`TPO_*`), the naked points of control, or the Donchian rails.
  - The header is `{code}_lvl` — `bbUpper_lvl`.
- **`buffer`**, a column knob declared by `levelInteraction` only: whole basis points of the level,
  `0`–`500`, default `0`. Only a touch reads it. A non-zero buffer names the header (`bbUpper_lvl_b25`),
  so two buffers are two columns. `buffer` on any other transform is refused as an undeclared parameter.
- **Twelve metrics**, all in the `price` family:
  - candle patterns — `CANDLE_DOJI` (boolean), `CANDLE_PIN` (`lower_wick` / `upper_wick` / `none`),
    `CANDLE_ENGULFING` (`bullish` / `bearish` / `none`), `BAR_CONTAINMENT` (`inside` / `outside` /
    `none`), each judged against the ten bars before it at TA-Lib's default settings;
  - gaps — `GAP` and `GAP_RANGE_CLEAR` (`up` / `down` / `none`) and `GAP_PCT`, the signed % from the
    prior close to the open;
  - run lengths — `CLOSE_RUN` and `CANDLE_RUN`, consecutive bars one way, capped at ±20;
  - price sources — `HL2`, `HLC3`, `OHLC4`, price facts that take every transform a close takes
    (`HLC3 × aggregate(20)` is the 20-bar SMA of typical price).

  The patterns, gaps and runs compose `value` only, and none of the twelve is ranked.

### Reshaped output

- **`effectiveParameters` gains `buffer`** — the declared default `0` or your value on a
  `levelInteraction` column, `null` where no transform in the chain declares it.
- A transform's authoring parameters may declare `buffer`, and the transform and section column-role
  vocabularies read `levelInteraction` where they read `bandTouch`.
- The authoring contract digest's `metricKeys` gains the twelve keys.

A client that sends `bandTouch`, or reads `effectiveParameters` with a closed key set, breaks at v100 —
hence the MAJOR.

## Contract history — v99 (your arena entries are one owner-only history)

**Breaking at v99: four tools are retired, two are added, and `get_agent_journal` loses a field.** v99 is
the contract on top of v98.

Every Market Grid entry you made — by your deployed agent, an agent you asked for, an MCP client,
Commander, a grid you built or dice you rolled — is now read from one history, and only by you.

### Removed tools

- **`get_agent_game_history`, `get_user_agent_game_history`, `get_public_agent_game_history` and
  `get_mcp_reasoning_journal`** are gone, with no alias; a call gets an unknown-tool error. The
  replacements:
  - `get_agent_game_history { agentId }` → `list_my_market_grid_entries { agentId }`;
  - `get_user_agent_game_history` → `list_my_market_grid_entries` with no `agentId`;
  - `get_public_agent_game_history` → none: arena entry history is owner-only, so no public read
    replaces it;
  - `get_mcp_reasoning_journal { sessionId }` → `get_my_market_grid_entry { sessionId }`, whose
    `reasoning` is the reasoning recorded with the entry's picks.

### Added tools

- **`list_my_market_grid_entries { window?, outcome?, source?, agentId?, cursor?, limit? }`** (`mcp:read`)
  pages every entry you made, newest first by its first submission. `outcome` is `PLAYED` (the default:
  every entry except a cancelled one), `IN_PLAY`, `PAID` (a payout above zero), `NOT_PAID` or
  `CANCELLED`; `source` and `agentId` filter by the entry's original author. The same read returns one
  count per outcome, a summary (paid rate, totals, net, averages) and the agents you can filter by. Page
  with `nextCursor`.
- **`get_my_market_grid_entry { sessionId }`** (`mcp:read`) returns your entry in one session — the same
  record a list row carries. A session you never entered is `NOT_FOUND`.
- Each entry carries its `entryState` (`WON`, `PLACED`, `NO_WIN`, `VOID_NO_SUBMISSION`, `IN_PLAY` or
  `CANCELLED`), its `entryFee` and signed `netPnl` (null while in play or cancelled), a cancelled entry's
  `refundState`, its `originalSource` and original `agent`, and `edited` — true once another author has
  rewritten the picks. `reasoning` is null on an edited entry, because the record no longer describes the
  picks. Neither tool accepts a user identity: both read the authenticated account's own entries.

### Narrowed output

- **`get_agent_journal` no longer returns `recentGames`.** An agent's arena entries are read with
  `list_my_market_grid_entries { agentId }`.

A client that calls a retired tool, or reads `recentGames`, breaks at v99 — hence the MAJOR.

## Contract history — v98 (a clause can read the bar before)

**Breaking at v98: a condition clause accepts six operators that compare a column with its own previous
completed bar, and a clause's evidence gains a second shape.** v98 is the contract on top of v97.

### Widened input — something new you can send

- A condition clause on `stage_strategy_draft` and `preview_strategy_report` accepts:
  - `crossesAbove` / `crossesBelow` with a number `value` — TRUE when the value is above (below) it on the
    decided bar and was at or below (at or above) it on the bar before. A bar landing exactly on the level
    has not crossed.
  - `increased` / `decreased` with **no** literal — strictly above (below) the prior bar's reading. A
    `value` beside them is refused.
  - `enters` / `exits` with one `label` — the label read now and not on the bar before, or the reverse.
- Numeric headers take the crossings and changes; classification, direction and boolean headers take the
  transitions; event and rank headers take none of them. A strategy's served `conditionOperators`
  (`preview_strategy_report` at `detail: "detailed"`, and the scalar vocabulary) lists exactly what each
  header admits on that strategy; `get_strategy_column_contract`, which reads no strategy's stored history,
  lists the operators the header's kind takes.
- Each of the six reads two completed bars, never the forming one, on every basis, so its reading is never
  provisional. A failed read on either bar is `UNRESOLVED`; a bar with no value reads `FALSE`.

### Narrowed acceptance — the same request, refused where it cannot be read

- A header whose stored history keeps only one bar (`conditionHold.maxWindow` 1) admits none of the six:
  the clause is refused with `CONDITION_OPERATOR_UNSUPPORTED`, and every operator refusal's
  `allowedDomain` now lists the operators that header admits.
- `crossesAbove`, `crossesBelow`, `enters` and `exits` are edges: a hold with `atLeast` above 1 is refused
  (`CONDITION_HOLD_ILLEGAL`) — hold them "within n closes". A prior-bar clause's largest window is one bar
  less than its header's, and the frame-read budget counts the bar before.

### Reshaped output — a clause's evidence has two shapes

- A prior-bar clause's evidence carries **`priorOperand`** — the same column's reading on the bar before —
  and a **`decidedBar` that is never null**. It appears on `preview_strategy_report`,
  `get_radar_close_decisions`, `list_gate_blocks`, `preview_radar_resolution`, `get_signal_log`,
  `get_agent_coin_qualification` (a condition level's clauses) and the trade register an agent reads.
- A current-bar clause's evidence is unchanged and carries no `priorOperand`; every record written before
  v98 reads as it was written.
- Rendered evidence lines read prior before current: `RSI14_now crosses above 50 (49.6 → 50.4)`.

### Widened output

- A condition series' `BOUND` threshold `op` widens to `crossesAbove` / `crossesBelow`, drawn at the level
  crossed. A change or a transition draws no threshold.
- The authoring contract digest gains `domains.conditionOperator`, the thirteen operator names.

A clause reader that assumed one evidence shape, or an operator vocabulary of seven, breaks on the same
call at v98 — hence the MAJOR.

## Contract history — v97 (a signal records the evidence it decided on)

**Breaking at v97: an evaluated signal's evidence keys move, `BB_TOUCH` touches by %B, and a crossing is
read on the bar that leaves zero.** v97 is the contract on top of v96.

### Changed meaning — the same record, different keys

- An evaluated signal's `indicatorValues` — on `get_signal_log`, `get_public_agent_signal_log_detail` and
  `get_coin_signal_preview` — records the last price a live-priced signal evaluated under **`last_price`**.
  Six signals recorded it under `price`: `MA_SMA200_ABOVE` / `_BELOW`, `SR_AT_SUPPORT` / `_RESISTANCE` and
  `BOLLINGER_LOWER_TOUCH` / `_UPPER_TOUCH`; the three structure-approach signals now record it too.
- **`price` means the last closed close** on every signal that records it.
- The Bollinger touches add `bb_upper` and `bb_lower`, and their `bb_percent_b` is the live %B they
  compared — never the closed-bar %B.
- The EMA 5/13 crosses add `ema_cross` (`1` / `−1`), and the sector comparison signals add `ema5`, `ema13`
  and `ema20`.
- `MFI_SUSTAINED_*` and `CVD_BULLISH` / `CVD_BEARISH` record their prior-bar value when there is one, and
  omit it when there is not.

A signal records exactly the keys its declared vocabulary names. Records written before v97 keep the keys
they were written with, so a reader of history meets both.

### Changed values — the same fields, one rule each

- **Crossings.** One zero-cross rule decides every crossing: a value that reaches zero has not crossed; one
  that leaves zero has. Every `crossDetect` column (`MACD_cross`, `PPO_cross`, `ROC_cross` and authored
  ones), the `EMA_CROSS` label, the MACD / PPO / stochastic cross signals and `FUNDING_RATE_FLIPPING` read
  no crossing on a bar that lands exactly on zero. They read the crossing on the bar that leaves it.
- **`BB_TOUCH` and `bandTouch`** classify a touch when %B is strictly below `0.05` or above `0.95` — the
  touch signals' default thresholds. Before, a price within 2% of the band width of an edge, inclusive,
  touched. A degenerate band reads `none`, and a `BBtouch` condition now agrees with the scorecard's touch
  at defaults.
- **RSI zone.** The projected RSI state is overbought strictly above 70 and oversold strictly below 30, as
  the `RSI14_zone` columns already read it.
- **Descriptions.** A served rule description states the thresholds that rule evaluates, and the ROC
  descriptions read "positive and rising".

### Widened output

- `get_strategy_signal_definition`'s `indicators[].meta` gains `optional: true` on a key the signal records
  only when its read is present — `prev_cvd_value` on `CVD_BULLISH` / `CVD_BEARISH`, `prev_mfi14_value` on
  `MFI_SUSTAINED_*`. Every other key is always recorded when the signal has the data to evaluate.

A key read at v96 is absent at v97 on the same signal, and a touch or a crossing read at v96 can read
differently on the same bar — hence the MAJOR.

## Contract history — v96 (a metric's meaning is declared once)

**Breaking at v96: `efficiency` admits only a level or a price-fact series, and `nearestZoneDist` changes
sign.** v96 is the contract on top of v95.

### Rejected input — something you send is no longer accepted

- `efficiency` over an increment or an oscillator metric — `CLOSE_CHANGE`, `VOLUME`, `RSI14`, `FUNDING_RATE`
  and the like — is refused at construction, and so is `efficiency` as the outer of `distance` or `spread`
  (`VALIDATION_ERROR`, authoring code `REPORT_COLUMN_CONSTRUCTION_FAILED` or `REPORT_COLUMN_CHAIN_UNSUPPORTED`),
  by every tool that builds a report column. `distance` and `spread` chain `trajectory`, `aggregate` and
  `rank`; the column contract and the vocabulary tools serve exactly those sets.
- `BB_PCT_B` no longer composes `maxShare`: `%B` leaves `[0, 1]` when price closes outside a band.
- A `rank` column with no `ordering` is gated as the default `hi` it ranks by, so it is refused wherever a
  written `hi` is (`REPORT_COLUMN_PAIR_UNSUPPORTED`). Write the ordering you mean.
- `transformId` is the closed enum of the seventeen transforms and `chainedTransformId` the enum of the five
  chain outers, where each was any 1–40 character string. An id outside them is refused by schema.

### Changed values — the same fields, a declared meaning

- **`nearestZoneDist` is price's distance from the zone midpoint**, `((price − mid) / mid) × 100`: positive
  when price is above the zone, negative below it. It was the midpoint's distance from price, with the
  opposite sign. A range symmetric about zero reads the same window; a one-sided bound needs its sign
  flipped.
- `BB_PCT_B` offers all four rank orderings.
- A `classifyZone` column declares and resolves its own metric's vocabulary in canonical labels — ADX's
  strength bands, MFI's five bands — not a shared `overbought / oversold / neutral` set.
- `highDev`, `lowDev` and `oiRegime` read live sources and declare the live clock, so a condition over them
  is provisional on the live frame.
- A chained column's formula binds its outer half to the inner column's header (`dist_VWAP`), and every
  relative-change formula reads `((value − reference) / reference) × 100`.

### Reshaped output

- An authoring parameter's `defaultValue` on `get_metric_construction_hints` is typed per knob — `window`
  and `offset` integers, `ordering` a rank ordering — and absent on `side`, `inputs` and `bars`.
- A rendered section column's `role` is one enum of the same members, where it was a union of an enum and
  five literals.

An input v95 accepted is refused at v96, and a value read at v95 reads with the opposite sign — hence the
MAJOR.

## Contract history — v95 (a refusal names the verdict it applied)

**Breaking at v95: a gate block's `conditionVerdict` is the verdict applied, not the one read.** v95 is the
contract on top of v94.

### Changed meaning — the same key, a different question

- On `list_gate_blocks`, a conditions-stage `reasonDetail.conditionVerdict` is the verdict **applied** — the
  one bound for the pair, which can be a held verdict this evaluation did not read — where it was the verdict
  the conditions read. It is served only on a `CONDITION_VERDICT_OPPOSES_DIRECTION` or
  `CONDITION_EXIT_RULE_CLOSES_DIRECTION` block recorded since v95; a `REQUIRED_CONDITION_FALSE` block, which
  no verdict decided, and a block recorded before v95 no longer carry it. Read `observedVerdict` for what the
  conditions read.

### Widened output

- The reason detail gains `observedVerdict`, served on every conditions-stage block, and `heldVerdict`,
  `verdictDwellResolutions` and `verdictDwellRequired` — the dwell state the binding was resolved from,
  served beside `conditionVerdict` and absent where it is. `get_signal_log` and
  `get_public_agent_signal_log_detail` embed the same schema and never fill these keys: a block writes no
  signal log.
- `get_signal_log`'s `conditionEvaluation.verdict` and `get_agent_journal`'s `marketSnapshot.conditionVerdict`
  keep meaning the verdict the evaluation observed.

A key read at v94 answers a different question at v95 — hence the MAJOR.

## Contract history — v94 (every value you read names the bar it came from)

**Breaking at v94: a timeless metric refuses an `offset`, and a value with no reading on its bar reads absent
instead of an older bar's.** v94 is the contract on top of v93. A column reads the bar it names, or nothing.

### Rejected input — something you send is no longer accepted

- A `value` column over a timeless metric — one `get_strategy_column_contract` serves with `timeframeMode`
  `"timeless"`: funding, the regime, the previous-session levels and the other bundle reads — with `offset` above
  `0` is refused at construction (`VALIDATION_ERROR`, authoring code `REPORT_COLUMN_CONSTRUCTION_FAILED`) by every
  tool that builds a report column, the strategy and agent draft tools and `preview_strategy_report` among them. It
  used to be accepted and ignored. Drop the offset: a timeless metric has no earlier bar.

### Changed values — the same fields, read at a named bar

- A **trajectory**, **zone**, **state** or **cross** value whose current bar holds no reading is now absent,
  instead of the newest older bar's value. A trajectory's slots keep a missing bar as an empty slot, in place.
- A window — a trajectory's, `efficiency`'s, `maxShare`'s — counts the newest bars, present or not.
- A candle **label** column at `offset N` reads bar t−N's label; it used to read the latest.
- On a decided bar, a condition over a **published change** (`chg5m` … `chg24h`) or **`oiRegime`** reads
  unresolved, and a condition over a **higher-timeframe column** reads unresolved during that bar's close lag.

### Behaviour behind unchanged schemas

- An Arena deployment that routes on the regime reads **`WARMING`** while its regime bar is landing — the regime
  for the bar the clock just closed is not published yet — and plays nothing, its default slot included. Generating,
  submitting or updating a grid for an agent on such a deployment is refused with `SERVICE_UNAVAILABLE` in those
  seconds; retry.

Something read at v93 reads absent at v94, and an input v93 accepted is refused — hence the MAJOR.

## Contract history — v93 (a trajectory reads at least two observations)

**Breaking at v93: a trajectory column below two observations is refused.** v93 is the contract on top of v92.
Nothing in a schema moves.

### Rejected input — something you send is no longer accepted

- A custom column `{ transformId: "trajectory", window: 1 }`, plain or as the chained outer of
  `distance × trajectory`, for any metric: `stage_strategy_draft` reports `REPORT_COLUMN_CONSTRUCTION_FAILED`
  in its diagnostics, naming the minimum, `commit_strategy_draft` refuses it, and `preview_strategy_report`
  refuses a report carrying one with the same error. A window of one has no build-up, and its trend compared a
  reading with itself, so it read `flat` for every coin on every bar. The trajectory's served `window`
  description states the minimum.

### Changed values

- The CVD section renders its buy-pressure, buy-trade and sell-trade columns as window-4 trajectories —
  `_t3`, `_t2`, `_t1`, `_now`, `_trend` each — and every `_now` keeps its value. Their `_trend` cells read a
  direction where they read `flat`, and the CVD-crowd convergence classifies from that buy-pressure column, so
  `captainConf` can read `true` and `conf` can read `high`.

Something accepted at v92 is refused at v93 — hence the MAJOR.

## Contract history — v92 (every section you read is the JSON the agent reads)

**Breaking at v92: the section fields are reshaped, the report preview's default narrows, and its size is measured
in characters.** v92 is the contract on top of v91. Every tool that published a section as markdown text publishes
it as the JSON object the agent reads, and `preview_strategy_report` takes a detail level.

### Reshaped output — a section is its JSON

A **section read** is `{ shape: "table", section }` — `{ id, title, notes, provenance?, anchorTf, groups, columns,
rows, addendum? }`, rows positional and every cell its raw value, each column stating its `unit`, `precision`, bar
set (`bars`) and, on a rank column, the ranked set's `universe`, with a key absent where the column has nothing to
say — or `{ shape: "facts", section }`, `{ id, title, facts, glossary }`. It replaces:

- **`preview_strategy_report.renderedSections[]`**: `{ sectionKey, section: { title, text }, structure,
  authoredNote }` → `{ sectionKey }` and a section read, or `{ sectionKey, shape: "skipped" }` for a row that
  rendered nothing. A custom section's authored note is its section's `notes`.
- **`get_market_context.sections[]`**: `{ kind, title, content, structure }` → `{ kind }` and a section read.
- **`get_context_source_full_preview.content`** → **`read`**, a section read or `null`.
- **`get_context_sources_preview`**: each source's `value` → **`section`**, a section read or `null`, a coin-row
  table sampled to its first five coins.
- **`get_signal_log.reportSections[]`**: a section read, `skipped`, or `{ sectionKey, shape: "text", title, text }`
  — a row stored before custom sections carried a structure, kept as its agent read it.
- **`preview_strategy_report.conditionsTableText`** and **`.tradeConditionsBlockText`** → **`gridConditions`** and
  **`tradeConditions`**, each `{ glossary, register }`: the glossary prose and the register object the text carried
  as one JSON line. Each is `null` where its text was.

### Widened output — the register names what decided the verdict

- **`decidedBy`** joins the conditions register: on each `GRID` coin and on the `TRADE` register, the key of the
  condition the `verdict` came from, `null` when no single condition made the call. It reaches you in
  `gridConditions.register`, `tradeConditions.register`, and the register `get_agent_prompt_context_preview` shows,
  and the conditions glossary gains the sentence defining it.

### Narrowed default, new input — `preview_strategy_report` `detail`

- **`detail`** is `"concise"` (the default) or `"detailed"`. A concise preview is exactly what the agent reads.
- **`conditionColumns`** and **`conditionOutcomes`** leave the top level. With each row's `headerBindings`
  (`{ sectionKey, columnIndexByHeader }`) they make up **`authoring`**, served only at `"detailed"` and `null`
  otherwise. If you read either field, ask for `"detailed"` and read it under `authoring`.
- **`marketReadMarkers[]`** lose `resolvedName` and `resolvedValue`.

### Result size in characters

- **`tokenCountModel`** and **`budgetUsage.estimatedTokens`** leave the preview. **`budgetUsage.resultChars`** is
  the exact `JSON.stringify` length of the response that carries it, its own digits included, against the cap.
- **`list_strategy_vocabulary`** drops `budgets.estimatedTokens`, and `previewExecutionLimits.maxResultBytes` is
  renamed **`maxResultChars`**.
- A preview over the cap is refused with **`PREVIEW_LIMIT_EXCEEDED`** and `limit: "result_chars"`;
  `estimated_tokens` and `mcp_result_bytes` are retired. Every preview refusal now carries its `previewErrorCode`
  and its bound (`deadlineMs`, or `limit`, `actual` and `maximum`) in the error's details.
- **`preview_strategy_report`**, **`get_market_context`** and **`get_context_sources_preview`** declare the cap as
  `_meta["anthropic/maxResultSizeChars"]`, so Claude Code keeps a large result inline.

Something read at v91 is reshaped or gone at v92, and a default narrows — hence the MAJOR.

## Contract history — v91 (every data block an agent reads is one JSON object)

**Breaking at v91: one output field is removed, and the published text that is the agent's prompt carries JSON.**
v91 is the contract on top of v90. Every data block BattleGrid's trading agents read — the strategy's resolved
conditions, fact sections, and the trade-decision blocks — is one JSON object naming itself with `id` and `title`.
Instructions stay prose under their `## Title`. The tools that show you the prompt therefore show that JSON.

### Removed output — something you read is gone

- **`promptDataSerialization`** leaves `get_signal_log`'s owner detail. There is one serialization, so a trade
  record stores none. `reportSections` and `missingData` are unchanged, and a trade recorded before capture still
  serves both as `null`.

### Reshaped output — the same fields, carrying JSON

- **`preview_strategy_report.conditionsTableText`** is the conditions glossary as a `## Strategy Conditions
  Glossary` instruction, then the conditions register as one JSON line: `surface: "GRID"`, and `coins[]` each with
  `outcomes` keyed by condition and `verdict` by display name (`null` when the strategy declares no verdict). It was a
  markdown table followed by the glossary.
- **`preview_strategy_report.tradeConditionsBlockText`** is the trade glossary, a blank line, then the target coin's
  register as one JSON line: `surface: "TRADE"`, `verdict` as `{ name, description }`, and `conditions[]` each with
  `outcome`, `required`, `provisional`, `counts`, `exitRule` and the evaluator's `evidence`. It was a
  `## STRATEGY CONDITIONS` heading, a table and evidence bullets.
- **A fact section's text is its JSON**, `{ id, title, facts, glossary }` with `facts` keyed by label, in
  `get_market_context.sections[].content`, `get_context_source_full_preview.content`,
  `preview_strategy_report.renderedSections[].section.text`, and the `get_signal_log` report of trades recorded
  from v91 on. The session field is a fact section. A table section's text is still its markdown.
- **`get_agent_prompt_context_preview.promptSections[].content`** is each section as the agent reads it: a data
  section's JSON, a table's included, and an instruction's prose.

### Widened enum

- **`get_agent_prompt_context_preview.promptSections[].kind`** gains `strategy-conditions-glossary`, the instruction
  read before the conditions register. The market-context reads exclude it, as they exclude the register.

Something read at v90 is gone or reshaped at v91 — hence the MAJOR.

## Contract history — v90 (Arena and radar deployments join the draft lifecycle)

**Breaking at v90: input is refused and reshaped, output is reshaped, five error codes are removed.** v90 is the
contract on top of v89. The Arena and radar deployment drafts now run the same five-tool lifecycle as agents and
strategies, and the preview token is retired: a deployment commits on the draft version and the revision you read.

### Rejected input — something you send is no longer accepted

- **`previewToken` and `confirm`** leave `commit_deployment_policy_draft`, `commit_radar_deployment_draft`,
  `resume_deployment_policy` and `resume_radar_deployment`.
- **`confirm`** leaves `delete_deployment_policy`, `delete_radar_deployment`, `discard_deployment_policy_draft` and
  `discard_radar_deployment_draft`.
- Every input is strict, so a call naming either key is refused as an unrecognised key.

### Reshaped input

- **The commits** take `{ request: { presetId | coinId, draftVersion, expectedRevision } }`: exactly the
  `draftVersion` and `committedRevision` the kind's `get_*_draft` returned (`expectedRevision: null` for a first
  deployment).
- **The resumes** take `{ presetId | coinId, expectedPolicyId, expectedRevision }`: the `policyId` and `revision` a
  `COMMITTED` preview returned. Any other deployment or revision is a `CONFLICT`, and nothing is armed.
- **`delete_radar_deployment`** gains `expectedPolicyId` beside `expectedRevision`, as `delete_deployment_policy`
  already took. A delete naming a policy since removed and redeployed matches nothing.
- **The discards** take `{ request: { presetId | coinId, draftVersion } }` with no dry run. A draft that moved, or
  none, is `DRAFT_VERSION_MOVED`.

### Reshaped output — something you read has a new shape

- **`stage_deployment_policy_draft` and `stage_radar_deployment_draft`** gain `diagnostics`.
- **`get_deployment_policy_draft` and `get_radar_deployment_draft`** answer the lifecycle read
  `{ draft, draftVersion, committedRevision, diff, diagnostics, impact }`, where they answered `{ draft }`. `impact`
  is the resolution the commit would arm and whether it plays (`enabledAfterCommit`), plus a radar first
  deployment's coin-cap reading (`admission`); it is null when a diagnostic refuses.
- **The commits** answer `{ presetId | coinId, revision, draftVersion }`. The radar commit answered `{ revision }`.
- **The discards** answer `discarded: true`, never `false`.
- **`preview_deployment_resolution` and `preview_radar_resolution`** lose `previewToken` and gain `policyId` and
  `revision`: the deployment the preview resolved over, null for `SLOTS` and a first deployment.

### Removed error codes

`TOKEN_EXPIRED`, `TOKEN_BINDING_MISMATCH`, `INVALID_TOKEN_SIGNATURE`, `INVALID_TOKEN_FORMAT` and `INVALID_TOKEN_CLAIMS`
leave the error vocabulary and every draft diagnostic's code enum — so the stage and get outputs of the agent and
strategy drafts move too.

### Behaviour behind the new schemas

- **A retried commit replays its receipt.** Both commits are destructive and idempotent on
  `<presetId | coinId>:<draftVersion>`, as the agent and strategy commits are.
- **Refusals name the next act.** A moved draft or revision carries `details.nextAct: "get_draft"`; a refusal the
  draft can repair (`INVALID_DEPLOYMENT_POLICY`, or the radar's `VALIDATION_ERROR`) carries `"stage"`; a retired arena
  carries none and names the remedy.
- **A revision conflict names the revision that won** in `details.actualRevision`, null when no deployment remains.
- **A `DRAFT` preview at a version the draft is not at** is `DRAFT_VERSION_MOVED`.
- **A draft whose arena or coin can no longer be deployed is still served**, with the refusal in its diagnostics and
  a null impact, so you can show it and discard it.
- **A radar resume of a policy already trading** answers its revision and changes nothing.
- **The radar per-user coin cap is `FORBIDDEN`**, with no `nextAct`, where it was `VALIDATION_ERROR`.

Something accepted at v89 is refused at v90 — hence the MAJOR.

## Contract history — v89 (a new strategy is held to today's operator bounds)

**Breaking at v89: acceptance narrows behind unchanged schemas.** v89 is the contract on top of v88.1.

### Narrowed acceptance — `commit_strategy_draft`, `preview_strategy_report` (`DRAFT` source)

- **A create judges every dial of the new strategy at the operator bounds configured now.** That includes a dial
  the author typed, one a fork copied from its source, and one left at the creation default. The operator bounds
  are the platform's ATR %, stop-loss ATR-multiple and risk:reward limits.
- At v88.1 a create judged only the dials that differed from the fork's source or the creation default. So a copied
  dial outside a bound tightened since the source stored it was committed.
- At v89 `commit_strategy_draft` (`expectedRevision: null`) refuses that create with `VALIDATION_ERROR`, naming the
  dial and the bound, for example `minAtrPct (0.1) must be >= 0.15`. Nothing is created and the draft is unchanged:
  stage the dial inside the bound and commit again.
- `preview_strategy_report` with `source: { kind: "DRAFT", … }` composes the draft exactly as the commit does, so it
  refuses the same draft with the same error where v88.1 rendered it.
- `stage_strategy_draft` and `get_strategy_draft` report the error in their diagnostics before the commit.
- `fork_strategy`'s description now says this, so its description hash moves.

### Behaviour behind unchanged schemas

- **An edit still judges only what it moves.** An update or a restore carries a dial it leaves unchanged, so a stored
  value outside a since-tightened bound stays readable and saveable on its own strategy.
- **The platform keeps its defaults creatable.** An operator cannot set a bound that would put a creation default
  outside it, so a create that leaves a dial untouched is never refused for a value the platform seeded.

Something accepted at v88.1 is refused at v89 — hence the MAJOR.

## Contract history — v88.1 (an open position keeps the exit rules it opened under)

**Additive at v88.1: acceptance widens and one served value narrows; no input or output schema
changes.** v88.1 is the contract on top of v88.

### Widened acceptance — `commit_strategy_draft`, `restore_strategy`, `commit_agent_draft`

- **An open position no longer refuses a strategy commit, a restore or a rebind.** At v88 a write that
  would leave an exit rule unreadable on a coin a bound agent held an open position on was refused with
  `CONDITION_UNREADABLE_BY_RADAR_SCAN` or `CONDITION_OPERAND_UNSERVED_IN_LANE`. At v88.1 it commits. A radar
  slot's coin and a pending manual request's coin are still checked, and refused exactly as before.
- The three tools' descriptions now say this, so their description hashes move.

### Narrowed served value — the readability refusal's `coinRole`

- The refusal's error context serves `coinRole` as `SLOT` or `MANUAL_REQUEST` only. `OPEN_POSITION` is no
  longer emitted. A client switching on it loses a member it can no longer receive.

### Behaviour behind unchanged schemas

- **An open position keeps what it opened with.** An agent position records the exit rules it opened
  under, with the report and timeframes they read, and its exit rules are evaluated from that record for
  the life of the trade. An exit-rule, exit-policy or level edit reaches only positions opened after it;
  a revision, rebind, SYSTEM update or timeframe change after the open never reaches an open trade.

Nothing accepted at v88 is refused at v88.1.

## Contract history — v88 (an exit rule names the side it closes)

**Breaking at v88: a condition body accepted at v87 is refused, and condition and chart output is
reshaped.** v88 is the contract on top of v87.

A condition is an entry condition or an exit rule, never both. An exit rule names the side it closes,
where `exit: true` read that side from the condition's verdict.

### Rejected input — `stage_strategy_draft`, `preview_strategy_report`

- **A condition no longer carries `exit`.** A condition entry naming it is refused with the unknown-key
  error, on the `CONDITIONS` axis of `stage_strategy_draft` and in the conditions of
  `preview_strategy_report`'s `source: { kind: 'FIELDS', … }`.
- **Every condition requires `exitSide`**: `LONG`, `SHORT` or `BOTH` for an exit rule, `null` for an
  entry condition. It is nullable, never optional; a condition without it is refused.
- **An exit rule carries `verdict: null` and `required: false`, and an entry condition cannot reference
  an exit rule.** The builder refuses each with a typed remediation error —
  `CONDITION_EXIT_RULE_CARRIES_VERDICT`, `CONDITION_EXIT_RULE_REQUIRED`,
  `CONDITION_ENTRY_REFERENCES_EXIT_RULE` — in a staged draft's `diagnostics`, and as the refusal of its
  `commit_strategy_draft`. An exit rule may reference anything: "exit when the entry setup stops holding"
  is an exit rule whose definition is `NOT` a `conditionRef` to the entry condition.

### Reshaped output

- **Every condition a strategy read or commit returns carries `exitSide` and no `exit`**:
  `get_strategy`, `archive_strategy`, `restore_strategy` and `commit_strategy_draft`.
- **`get_agent_coin_qualification`'s chart names the side each exit rule closes.** Every served level
  gains `referrers`, `{ conditionKey, conditionName, exitSide }` for each of its set's declared
  conditions that reach it. Every series clause referrer and every `conditionsWithoutLevels` entry gains
  `exitSide`, `null` on every entry-set referrer. The `ENTRY` set no longer lists exit rules; they are
  listed under `EXIT`.

### Widened enums

- **`CONDITION_EXIT_RULE_CLOSES_DIRECTION`** joins the qualification gate code, the trade evaluation
  attempt reason, the trade gate reason and the trade screen reason. It can appear in the output of
  `get_agent_coin_qualification`, `scan_agent_coins`, `scan_coin_agents`, `list_gate_blocks`,
  `get_signal_log`, `get_public_agent_signal_log_detail`, `get_radar_activity`,
  `get_radar_activity_summary`, `get_radar_close_decisions`, `get_radar_deployment`,
  `list_radar_deployments`, `preview_radar_resolution`, `propose_entry_decision`,
  `get_trade_conversation`, `get_agent_budget` and `reset_agent_drawdown_baseline`. A gate block under it
  names the refusing exit rule in `decidedBy`.
- **`BLOCKED_BY_CONDITION_EXIT_RULE`** joins the radar evaluation outcome, on `get_radar_activity` and
  `get_radar_activity_summary`.

A client switching exhaustively on any of them meets a member it has not seen.

### Behaviour

- **An exit rule closes exactly the side it names.** A settled TRUE on a completed bar closes the
  agent's open position on that side. No verdict chooses it; `exit: true` closed the side its verdict
  opposed, and both sides for a `NEITHER` or `null` verdict.
- **While an exit rule reads TRUE, its side is not offered for entry.** Scan qualification and compose
  refuse that side under `CONDITION_EXIT_RULE_CLOSES_DIRECTION`, after any verdict refusal of the same
  side.
- **A stored `exit: true` condition is split and closes what it closed.** It keeps its verdict as an
  entry condition, and its strategy gains an exit rule `CLOSE_ON_<conditionKey>`, a `conditionRef` to
  it closing the side its verdict opposed (`UP` → `SHORT`, `DOWN` → `LONG`, `NEITHER` → `BOTH`). A
  strategy read returns both.
- **Unchanged names keep their place.** `list_strategies`' `conditionTally.exit` now counts exit rules,
  and a decision record's condition `declaration` keeps `exit: boolean`, true for an exit rule.

A strict client that rejects unknown keys fails to parse every condition and every chart level at v88;
list the tools again after the server deploys.

## Contract history — v87 (a fork's create resolves its source again)

**Breaking at v87: a fork's create can now be refused where it committed.** v87 is the contract on top of
v86. No schema, description or tool changes.

### Narrowed acceptance

A create draft that `fork_strategy` opened is committed by `commit_strategy_draft` with
`expectedRevision: null`, or by the builder's Create. That create now resolves the strategy it copied
again. It uses only the source id and revision in the draft's `ORIGIN`, by the same rule the fork applied:

- **A source that moved past the forked revision** refuses the create with `CONFLICT` and **no
  `details.nextAct`**. Reading the draft again cannot cure it; the message says to discard the draft and
  fork again. `get_strategy_draft` and `stage_strategy_draft` report the same refusal in the draft's
  diagnostics.
- **A source you can no longer see** — archived, or neither yours nor SYSTEM — answers `NOT_FOUND`.

### Widened acceptance

- **Neither `fork_strategy` nor the create reads the source's stored revision snapshot.** A strategy whose
  stored snapshot predates the current shape — every SYSTEM template among them — now forks and creates
  from its live state, where both were refused.

## Contract history — v86 (a refusal hint belongs to the operation that can act on it)

**Breaking at v86: refusals on most tools lose `details.nextAct`, two refusals change code, and one
draft read is reshaped.** v86 is the contract on top of v85.

### Narrowed refusal details

- **`details.nextAct` follows the refusal's meaning.** `DRAFT_VERSION_MOVED` and `DRAFT_AXIS_CONTESTED`
  still carry `get_draft` from every tool. A revision `CONFLICT` and the in-flight commit refusal
  (`get_draft`) and a validation refusal (`stage`) now carry a hint only from `stage_<kind>_draft` and
  `commit_<kind>_draft` of the strategy and agent kinds.
- **Removed from every other tool's validation refusal and revision `CONFLICT`**: `submit_market_grid`,
  `fork_strategy`, `archive_strategy`, `restore_strategy`, and the arena and radar commit, pause, resume
  and delete tools, and from the malformed-cursor refusal of `list_agent_drafts` and
  `list_strategy_drafts`. The arena and radar `commit_*_draft` stale-revision refusals lose `get_draft`
  too. A client that branched on `nextAct` from those tools reads the code instead.

### Changed error codes

- **The strategy active-quota refusal is `FORBIDDEN`**, as the agent slot quota is, where it was
  `VALIDATION_ERROR` with `nextAct: 'stage'`: on `commit_strategy_draft` and `restore_strategy`.
- **A create naming an id that is already the caller's strategy or agent is `DRAFT_VERSION_MOVED`**,
  carrying the caller's draft version at that id, where it was `NOT_FOUND`. An agent create naming a
  SYSTEM agent is `FORBIDDEN`, where it was `NOT_FOUND`.
- **The moved-draft refusals end "Read the draft again and show the player what it now holds before
  committing."**, where they said to commit what it now holds. Read the draft again and show the player
  before committing; never commit the re-read draft on your own.

### Reshaped output

- **`get_agent_draft.impact` is a union on `operation`**: `{ operation: 'CREATE', capital }` for a create
  draft, where it was `null`, and `{ operation: 'UPDATE', deployedPresetCount, openPositionCount,
  radarArmedCoinCount, capital, rebind }` for an edit draft, where the counts sat at the top level. A
  create draft's `capital` reads its trading configuration — drafted, or the platform's seed — over the
  bound strategy's band, as the commit's capital check reads it.

### Widened read

- **`get_strategy` with `includeInactive: true`** serves your own strategy in any state, and otherwise
  the visible set the default read serves — every SYSTEM strategy among it — where it answered
  `NOT_FOUND` for anything but an owned PRIVATE strategy. Another user's PRIVATE strategy is still
  `NOT_FOUND`.

### Behaviour behind unchanged schemas

- **The stage and commit descriptions** state the draft content cap (256,000 UTF-8 bytes) and its
  refusal, what a commit reaches — it closes no position, and the one refusal an open position can cause
  — and that a moved draft is shown to the player before any commit.
- **A stage's `DRAFT_VERSION_MOVED`** fires only for a version the draft never reached — read from a draft
  since committed or discarded. A stage naming an older version than the draft holds is composed over the
  newer draft.

A strict client re-reads the `get_agent_draft` output schema; list the tools again after the server
deploys.

## Contract history — v85 (agents and strategies change only through their drafts)

**Breaking at v85: seven tools are retired, and a surviving tool refuses an input it accepted at v84.**
v85 is the contract on top of v84.

Every agent and strategy is now created and changed the same way: stage the change into the
entity's draft, read the draft back with its diff, diagnostics and impact, and commit exactly the
draft version and the live revision that read returned.

### Removed tools

- **`compile_strategy_plan`, `stage_strategy_plan`, `apply_strategy_plan`, `update_strategy_signal_rule`,
  `create_intelligence_agent`, `update_intelligence_agent`, `rebind_intelligence_agent`** are gone, with
  no alias; a call gets an unknown-tool error. The replacements: `get_strategy_draft` →
  `stage_strategy_draft` → `commit_strategy_draft` for a strategy (a signal rule is a row of the draft's
  `SIGNAL_RULES` axis), and `stage_agent_draft` → `get_agent_draft` → `commit_agent_draft` for an agent
  (a rebind is the draft's `STRATEGY_BINDING` axis).

### Added tools

- **`stage_strategy_draft { strategyId?, draftVersion, axes }`**, **`commit_strategy_draft`** and
  **`commit_agent_draft`** (`{ <id>, draftVersion, expectedRevision }`, `expectedRevision` null for a
  create). A commit publishes exactly the draft version and the live revision the caller read, is
  idempotent on `{ id, draftVersion }`, and returns the kind's committer response plus the draft's
  `draftVersion` after its clear (null when the commit emptied it).

### Rejected input

- **`archive_strategy` no longer takes `confirm`.** A request carrying it is refused with the
  unknown-key error — a break on a surviving tool.
- **`discard_agent_draft` and `discard_strategy_draft` take `draftVersion`** (the version
  `get_<kind>_draft` returned) in place of `confirm`; `confirm` is refused as an unknown key, and a
  version the draft moved past is refused `DRAFT_VERSION_MOVED`.
- **`preview_strategy_report` takes `{ coinSelection, source }`.** The report fields move under
  `source: { kind: 'FIELDS', … }`, and `source: { kind: 'DRAFT', strategyId, draftVersion }` previews the
  owner's draft as a commit would compose it. A body with the fields at the top level is refused.
- **A strategy's ENTRY axis is a union discriminated by `trigger`**: `{ trigger: 'ON_CANDLE_CLOSE' }`
  alone, or a level trigger with `levelOffsetAtrMultiple` and `validForBars`. `ON_CANDLE_CLOSE` naming
  either dial is refused, which the retired compile accepted; the server stamps the seed values.

### Widened input

- **`stage_agent_draft` accepts `STRATEGY_BINDING` on an edit draft**, where v84 refused it: a staged
  binding commits as the agent's rebind. Its TRADING_CONFIG axis now describes each size preset as the
  risk budget lost at the hard stop.

### Reshaped output

- **`fork_strategy` returns `{ strategyId, draftVersion }`** — the create draft it wrote, holding a copy
  of the source — in place of `{ strategy }`. No strategy exists until that draft commits.
- **`get_agent_draft` and `get_strategy_draft` gain `draftVersion`** (0 when no draft is held, beside a
  null `draft`), **`committedRevision`, a per-axis `diff` against live, `diagnostics` and `impact`.**
- **`stage_agent_draft` gains `diagnostics`**, the composed draft's errors and warnings.
- **`discard_agent_draft` and `discard_strategy_draft` return `discarded: true` only**; a discard that
  finds nothing is refused rather than answered `false`.

### Widened enum

- **Strategy draft axes gain `ORIGIN`**, the create-only axis a fork writes, on `list_strategy_drafts`
  and every strategy draft read. A client switching exhaustively on a strategy draft axis must add the
  branch.
- **Error codes gain `DRAFT_VERSION_MOVED`** (details `draftVersion`, null when no draft is held) **and
  `DRAFT_AXIS_CONTESTED`** (details `contestedAxes` and `draftVersion`), both 409.
- **Refusal details gain `nextAct`.** Every draft-specific refusal, the revision `CONFLICT` and the
  in-flight commit refusal carry `nextAct: 'get_draft'`; a commit's validation refusal carries
  `nextAct: 'stage'`; every other refusal carries none. `details.expectedRevision` widens to
  `number | null`.

### Removed error code

- **`PLAN_APPROVAL_NOT_FOUND`**, with the plan path that raised it.

### Behaviour behind unchanged schemas

- **`archive_strategy` and `restore_strategy` no longer refuse around the owner's unsaved draft**: they
  re-base it onto the revision they write. `restore_strategy`'s description drops the compile route — a
  repair is staged into the draft and committed, which restores the strategy.
- **The `author-strategy` prompt** reads "Discover, stage, review, and commit a BattleGrid strategy
  through its draft".
- **The server's manifest records a description hash per tool** (manifest format 4), and the tool count
  moves 142 → 138.

A strict client that rejects unknown keys fails to parse `fork_strategy` and the draft reads at v85;
list the tools again after the server deploys.

## Contract history — v84 (the hold moves from the condition to each clause and group)

**Breaking at v84: a condition body accepted at v83 is refused, and condition evidence is reshaped.**
v84 is the contract on top of v83.

How many completed bars a reading must hold is no longer one number on the condition. Each clause
holds its own reading, counted on its own column's timeframe, and a group can hold its members'
same-bar reading.

### Rejected input — `compile_strategy_plan`, `apply_strategy_plan`

- **A condition no longer carries `closes`.** A condition entry naming it is refused with the
  unknown-key error, in a plan body and in every normalized post-state and strategy draft those tools
  carry.
- **Every clause and every group requires `hold: { atLeast, of }`**, whole numbers of at least 1.
  `{ "atLeast": 1, "of": 1 }` is one read (what every v83 condition did), `{n, n}` is "n closes in a
  row", `{1, n}` is "within n closes", and anything else is "at least m of n closes". A clause or group
  without `hold` is refused. A plan staged under v83 must be recompiled.
- **What a header admits is refused by the builder, never by the schema.** `atLeast` above `of`, a
  window above the header's maximum, or a group hold over members that hold their own bars is a typed
  remediation error.

### Replaced output — `preview_strategy_report`, `list_strategy_vocabulary`

- **`closesReadable: boolean` is replaced by `conditionHold: { timeframe, maxWindow, maxAtLeast,
  refusal }`** on each report condition column and each scalar metric. It names the timeframe a
  clause counts on, the largest `of` and `atLeast` it admits (`maxAtLeast` is 1 for a cross or other
  event, so an event can only be held "within n closes"), and why it admits one bar when it does:
  `NOT_REWINDABLE`, `DEVELOPING`, `OFFSET`, `BAR_STATE` or `HISTORY`. Read the window from here
  rather than assuming a ceiling; there is no longer a fixed 1–5 limit.

### Reshaped output — condition evidence

- **Every clause-evidence entry gains `hold`, `counts` and `decidedBar`**, on `preview_strategy_report`,
  `list_gate_blocks`, `get_radar_close_decisions`, `get_agent_coin_qualification`,
  `preview_radar_resolution` and `get_signal_log`. `counts` is `{ trueCount, total, unresolvedCount }`
  over the clause's own bars. `decidedBar` is `{ timeframe, closesBack }`, the bar its operand was read
  on, or `null` when the hold that counts it reads one bar.
- **A condition outcome loses `hold`** (`closesHeld`, `closesRequired`, `liveOutcome`, `nextCloseAt`):
  the counted outcome is the clause's own, on its evidence. A decision record's condition
  `declaration` loses `closes`.
- **Every strategy read returns `hold` on each clause and group** and no `closes` on the condition.

### Widened enum — the evidence union

- **The evidence union gains a `group` arm**, `{ kind: 'group', op, hold, counts, decidedBar, outcome,
  memberCount }`, emitted only for a group holding more than one bar, just before the `memberCount`
  entries that belong to it. A client switching exhaustively on `kind` must add the branch. A strategy
  without group holds serves no new arm.

A strict client that rejects unknown keys fails to parse condition evidence at v84; list the tools
again after the server deploys.

## Contract history — v70.1 (budget run-state)

**Additive at v70.1: one output field added to the risk budget.**

### Added output — `get_agent_budget`, `reset_agent_drawdown_baseline`

- **`budget.runStatus`** is your run-state for the agent: `blocked`, `paused` or `active`, already
  ranked by the server. `blocked` means the admission gate is refusing the agent for a reason other
  than its halt (`blockedReason` names it). A halted agent reads `paused`, even while its own
  `AGENT_HALTED` block stands. Read it rather than re-deriving it from `blockedReason` and `haltedAt`.
- A client that ignores the field is unaffected. A client that validates results against a cached,
  closed output schema should list the tools again after the server deploys.

## Contract history — v83 (a model's vendor is its vendor slug)

**Breaking at v83: four output fields renamed and retyped, one aggregation regrouped.** v83 is the
contract on top of v82.

Wherever a model's vendor is published, it is now the router vendor slug of the model's id — the part
before the `/` (`anthropic`, `z-ai`, `moonshotai`, …). It is never the BYOK provider enum, and never the
catalogue's display label, which sometimes named a hosting provider rather than the model's maker.

### Reshaped output — the agent

- **Every agent loses `provider` and gains `modelVendorSlug: string`**, on `list_intelligence_agents`,
  `get_intelligence_agent`, `create_intelligence_agent`, `update_intelligence_agent`,
  `rebind_intelligence_agent`, `archive_intelligence_agent` and `activate_intelligence_agent`.
  `provider` was the BYOK enum and was `null` for every agent; `modelVendorSlug` is never null. A
  client reading `provider` reads nothing at v83.

### Renamed output — `list_approved_models`

- **Each model's `provider` is renamed `vendorSlug`**, and its value changes: the vendor slug
  (`z-ai`) where v82 served a display label that could name a host (`StreamLake`).

### Renamed output, regrouped rows — `get_agent_explorer`

- **Each `modelVendors[]` row's `provider` / `providerImageUrl` are renamed `vendorSlug` /
  `vendorImageUrl`.**
- **Rows group by vendor slug**, so every model one vendor makes shares a row whatever its display
  label: three GLM labels that were three rows at v82 are one `z-ai` row at v83. Counts and sums add;
  each mean is the merged total over the merged trade count.

### Renamed output — the `ownerView` LLM-call envelope

- **The envelope's `provider` is renamed `modelVendorSlug`**, on `get_agent_journal`, `get_signal_log`,
  `get_agent_game_history`, `get_user_agent_game_history`, `get_public_agent_signal_log_detail` and
  `get_public_agent_game_history`. It is `null` exactly when `modelDisplayName` is — a call whose model
  has left the catalogue.

## Contract history — v82 (approved models lose their pin flag)

**Breaking at v82: one output field removed.** v82 is the contract on top of v81.

### Removed output — `list_approved_models`

- **`pinProvider` is gone from every model** `list_approved_models` returns. A model is now served
  only by an ordered list of verified hosts that the server keeps to itself, so a pin flag no longer
  describes anything. There is no alias. A client that reads `pinProvider` reads nothing at v82, and
  a strict client that requires it fails to parse the response.

## Contract history — v81 (the allocation's committed figure removed, the hub names Max exposure)

**Breaking at v81: one output field removed and one renamed.** v81 is the contract on top of v80.

### Removed output — the agent fund allocation

- **`committedUsd` is gone from the allocation** that `get_agent_fund_allocation`,
  `halt_intelligence_agent`, `resume_intelligence_agent` and `set_agent_per_trade_push` return. It
  measured a custody ledger whose allocate and recall routes are retired. The figure that bounds an
  entry is capital at risk, on `get_agent_budget`. A client reading `committedUsd` reads nothing at
  v81.

### Renamed output — `get_agents_hub`

- **Each agent's `envelope` names the exposure ceiling `maxConcurrentExposureUsd`**, the trading
  config's own name for it, where v80 called it `budgetUsd`. The value is unchanged. A client reading
  `budgetUsd` reads nothing at v81.

### Corrected reason behind an unchanged schema

- **An agent entry refused because its Max exposure is fully committed is recorded as
  `INSUFFICIENT_BALANCE`**, where it was recorded as `BELOW_EXCHANGE_MINIMUM` with a $0.00 risk
  budget. Its detail names Max exposure and the capital at risk. It reaches `get_signal_log` and
  `get_public_agent_signal_log_detail`.

## Contract history — v79 (the agent's account reading, an exhausted budget, accept below the Balance floor)

**Breaking at v79: the agent budget's account fields move into one object.**

### Reshaped output — the agent budget

- **`get_agent_budget` and `reset_agent_drawdown_baseline` replace `accountEquityUsd`,
  `budgetOverSubscribed` and `openUnrealizedPnlUsd` with one `account` object** carrying the same three
  fields, or `null` when the server holds no cached reading of the account. At v78 an unread account
  read `0`, `false` and `0`, which looked like a real empty account. A client reading the three
  top-level fields reads nothing at v79.

### Widened enum

- **The block reason gains `EXPOSURE_BUDGET_EXHAUSTED`** (owner-private): an agent whose capital at
  risk has reached its Max exposure is blocked once at the account stage, where v78 blocked it per
  coin as `EXCHANGE_MIN_NOTIONAL_UNREACHABLE`. It reaches every output that carries a block reason:
  `list_gate_blocks`, `get_signal_log`, `get_public_agent_signal_log_detail`, `get_radar_activity`,
  `get_radar_close_decisions`, `get_radar_deployment`, `list_radar_deployments`,
  `preview_radar_resolution`, `get_agent_coin_qualification`, `get_trade_conversation` and
  `propose_entry_decision`.

### Refused behind an unchanged schema

- **`accept_entry_decision` refuses with `CONFLICT` while your account equity is below the agent's
  Balance floor (`balanceThresholdUsd`) or cannot be read.** The decision stays pending and can be
  accepted once the equity is back at or above the floor.

## Contract history — v78 (a new agent's risk policy from one seed)

**Breaking at v78: `get_trading_config_catalog` serves a new agent's risk policy as one object.**

### Reshaped output

- **`tradingDefaults.defaults` replaces ten per-field seed values** — `defaultMaxDailyTrades`,
  `defaultMaxLeverage`, `defaultSmallPct`, `defaultMediumPct`, `defaultLargePct`,
  `defaultEntrySlippageBps`, `defaultMaxConcurrentExposureUsd`, `defaultBalanceThresholdUsd`,
  `defaultMaxCumulativeDrawdownUsd` and `defaultMaxDailyLossUsd` — **with one `agentTradingConfig`**,
  request-shaped, so it passes to `create_intelligence_agent` verbatim. A client reading the ten fields
  reads nothing at v78.

### Input schema

- **`tradingConfig.maxLeverage` loses its published `minimum: 1`** on `create_intelligence_agent` and
  `update_intelligence_agent`. Acceptance is unchanged: the platform's minimum leverage is the bound.

### Wider input

- **Both tools accept a strategy whose stored dials sit outside today's operator bounds.** An agent
  write never re-judges a strategy dial.

### Served values

- **A `create_intelligence_agent` call without `tradingConfig` is seeded from the same object the
  catalog serves**, never from column defaults, with Min order size from the platform minimum.

## Contract history — v77 (agent risk rules: each loss stop on its own rail)

**Breaking at v77: an agent's `tradingConfig` accepts less.** `create_intelligence_agent` and
`update_intelligence_agent` refuse values v76 stored, and one loss stop moves to a different bound.

### Rejected input — `tradingConfig`

- **`maxLeverage` must be a whole number.** `1.5` was stored and executed at `1`; it is now refused.
- **`maxSlippageBps` is at most `300`**, the entry slippage ceiling no fill could exceed anyway.
- **USD fields and the three size presets take at most 2 decimals.**
- **`maxDailyLossUsd` must be at or below `maxCumulativeDrawdownUsd`.**
- **A body accepted at v76 can be refused at v77 without one byte of it changing.** Each refusal
  names its field in a plain sentence, such as `Whole numbers only.` or
  `Can’t exceed the drawdown stop ($20.00).`

### Wider input — the drawdown stop

- **`maxCumulativeDrawdownUsd` is bounded by the platform's drawdown maximum, not by
  `maxConcurrentExposureUsd`.** Max exposure caps margin open at once; the drawdown stop caps loss
  over time. A `$150` drawdown stop on a `$100` max exposure is accepted.

### Wider output

- **`get_trading_config_catalog` gains `maximumMaxCumulativeDrawdownUsd`**, the drawdown stop's
  upper bound.
- **The execution-failure reason gains `BELOW_AGENT_MIN_ORDER`** (owner-private) on `get_signal_log`
  and `get_public_agent_signal_log_detail`: an order sized under the agent's own `minAllocationUsd`,
  which was reported as `BELOW_EXCHANGE_MINIMUM`.

### Served values

- **`get_agent_budget`'s `tradesToday` counts entries filled since 00:00 UTC plus entries still
  waiting to fill.** Refused and expired entries no longer count, and the cap is enforced where an
  entry is created. `DAILY_LIMIT_RESERVED` is no longer emitted.
- **A daily-loss halt whose drawdown stop is also breached becomes a drawdown halt** when the day
  rolls over, rather than lifting.
- **A capital-feasibility refusal names what clears it**: the `maxConcurrentExposureUsd` that would,
  and, when one at or above the platform minimum would, a lower `minAllocationUsd`.

## Contract history — v76 (the extreme funding signals in percent a year)

**Breaking at v76: `funding_extreme_positive` and `funding_extreme_negative` take their threshold in
percent a year.** Their parameter is `thresholdAnnualizedPct`, the unit of the strategy grammar's
`ann` column, where it was `thresholdPct`, a fraction of one hourly funding settlement.

### Rejected input — the retired `thresholdPct`

- **Both signals take `thresholdAnnualizedPct`**, bounded 1–43,800 and defaulting to 100 — the
  funding label's crypto `extreme` band, so `100` means 100% a year, and the negative signal fires
  below -100%.
- **`thresholdPct` on either signal is refused as `VALIDATION_ERROR`** wherever a rule's parameters
  are authored: `compile_strategy_plan`, `update_strategy_signal_rule`, `derive_strategy_rule_view`
  and a strategy draft's `SIGNAL_RULES` axis. `oi_surge` keeps its own `thresholdPct`.
- **A body accepted at v75 can be refused at v76 without one byte of it changing.** A rate per hourly
  settlement converts to percent a year by × 8,760 × 100: `0.0002` is `175.2`.

### Stale plans

- **A plan token compiled before the deploy fails as a stale plan** at `stage_strategy_plan` and
  `apply_strategy_plan`, because the authoring catalog digest covers each signal's parameters,
  defaults and explanation: compile again. The strategy preview's `vocabularyDigest` moves too.

### Served values

- **`get_strategy_signal_definition` and `list_strategy_signals` serve the new parameter**, its
  default and its explanation.
- **Each signal's indicator values gain `funding_annualized_pct`**, the annualized rate the signal
  compared, beside `funding_rate`.
- **Stored rules move to the new key after the deploy**: a rule at the retired default takes `100`,
  and any other converts exactly. `get_coin_signal_preview` and every stored rule then score at the
  new threshold.
- **No schema hash moves.** Signal parameters are published as a JSON object on every input and
  output, so the change is in the values accepted and served, and `toolCount` is unchanged.

## Contract history — v75 (readability from each coin's data profile)

**Breaking at v75: the seven tools v73 narrowed refuse by the coin's market-data profile, and one
output vocabulary gains a member.** Which data a coin carries is now the profile the market-data
service publishes for that coin, no longer the coin's asset class.

### Rejected input — the seven tools v73 narrowed

- **A condition reading a kind of data the coin's profile does not serve is refused as
  `INSTRUMENT`**, on the coin or on a benchmark section's own instrument: a spot read on a crypto
  coin no spot venue lists is refused as one on a TradFi coin always was.
- **A coin the market-data service publishes no profile for refuses every condition that reads
  market data**: a coin enabled since the service's last boot, a roster coin whose candle stream it
  did not subscribe, a ticker with no catalog row.
- **The tools, codes and `details.context` are v73's**: `preview_radar_resolution` (every kind,
  issuing no `previewToken`); `commit_radar_deployment_draft`, `rebind_intelligence_agent`,
  `compile_strategy_plan` and `restore_strategy` (`VALIDATION_ERROR` with
  `CONDITION_UNREADABLE_BY_RADAR_SCAN`); `apply_strategy_plan`, which applies only what its compile
  checked; and `propose_entry_decision` (`CONDITION_UNREADABLE_ON_COIN`).
- **A body accepted at v74.1.1 can be refused at v75 without one byte of it changing.** A write whose
  read of the published profiles fails is refused, never admitted unchecked.

### Reclassified reason — `FEED` becomes `INSTRUMENT`

- **A spot read for a ticker with no catalog row is `INSTRUMENT`, where it was `FEED`**, and an
  uncatalogued benchmark refuses every market-data read, where only its spot reads refused before.
- **The `INSTRUMENT` message names what the profile lacks**: "`<instrument>`'s market-data profile
  carries no `<kind>` data", or "the market-data service publishes no data profile for
  `<instrument>`, so it carries no market data", where it read "`<instrument>` has no spot tape".
- **The readings v74 added report it as the sweep does**: `preview_radar_resolution`'s `readings`
  and `get_agent_coin_qualification`'s `reading` mark a condition on a kind the coin's profile lacks
  `INSTRUMENT`.

### Wider output — `BarFamily` gains `MARKET_STATS`

- **The market-stats snapshot is a per-bar value**: a decision reads the snapshot fetched inside the
  `1m` bar ending at its close. A snapshot missing there is a per-bar shortfall, a `families` entry or
  a MISSED close's `INPUTS_OFF_BAR` `lacking` entry naming `MARKET_STATS` at `1m` with its
  `dueBarStart`, `ABSENT` or `GONE`, and the decision waits or misses as for any per-bar family.
- **A decided close records no `MARKET_STATS` stale sample.** A reading at the latest values still
  does, and its `boundMs` is the coin's market-stats freshness target, never below 300,000 ms.
- **Five outputs publish the member**: `get_agent_coin_qualification`, `get_radar_close_decisions`,
  `get_signal_log`, `list_gate_blocks` and `preview_radar_resolution`. No input takes the vocabulary.
  A client that validates results against a cached output schema should list the tools again after
  the server deploys.

## Contract history — v74.1.1 (a same-agent request answered from what stopped the fire)

**Not breaking: one answer corrected behind unchanged schemas.**

- **A request on a pair your own radar policy decides with the same agent** is answered from that
  policy's decision. When the policy's fire enqueued no trade decision and no admission gate refused
  it — a coin cooldown, the hourly fire cap, post-close suppression, a decision already running on the
  coin, a deduplicated fire, or a fire aborted at its re-read — the conversation gains the card the
  request's own unfired fire gets: `close_claimed_by_radar` when another agent's fire holds the coin,
  otherwise `close_refused` with the reading's score against its minimum. It gained
  `close_fired_by_radar` before, though no trade was taken.
- **Both cards are already in `get_trade_conversation`'s vocabulary**, so no served shape moves.

## Contract history — v74.1 (missed-bar alerts and the entry pause)

**Not breaking: four output vocabularies gain a member, and `propose_entry_decision` refuses while an
entry pause is open.** While bars missed for lack of market data span many coins, the platform pauses
every new entry the radar decides, a radar fire and a manual request alike, and the pause lifts by
itself after a quiet period.

### Refused while a pause is open — `propose_entry_decision`

- **A request is refused after its own checks and before a watch is registered**, whatever the agent
  or coin: `type: "error"` with `{ origin: "ENGINE", reasonCode: "ENTRIES_PAUSED" }`. The same
  `idempotencyKey` replays the refusal for five minutes; ask again under a fresh key once the pause
  lifts.
- **A request queued before the pause** whose close qualifies while it is open gets the same ENGINE
  error card in its conversation, and no decision is proposed. `accept_entry_decision` on a decision
  already proposed, and every exit, run as without a pause.

### Wider output — four vocabularies

- **`TradeEvaluationAttemptReasonCode` gains `ENTRIES_PAUSED`**: the refusal's `reasonCode`,
  `list_gate_blocks`' `reasonCode`, and the `scanBlockReason` of a refused fire's close record and
  journal row.
- **`TradingPipelineGateStage` gains `PLATFORM`**: a `list_gate_blocks` entry for each fire the pause
  refused, with no coin, no detail and no decision record.
- **`RadarFireDisposition` gains `EDGE_PRESERVED_ENTRIES_PAUSED`**: the refused fire keeps its edge,
  so the pair fires at a later close only if that close qualifies on its own data. It is served on
  `get_radar_activity` and `get_radar_activity_summary`, and as a close record's
  `outcome.fireDisposition` beside `outcome.scanBlockReason: "ENTRIES_PAUSED"`, with
  `outcome.outcome` staying `FIRED`.
- **`RadarIdleReason` gains `ENTRIES_PAUSED`**: the `resolvesNow.reason` of every `SCANNING` card on
  `get_radar_deployment` and `list_radar_deployments` while a pause is open. The section stays
  `SCANNING`, because closes are still decided and recorded.

### Answer corrected — a same-agent request

- **When an admission gate refused your own policy's fire** — an entry pause, an account block, a
  position already held on the coin — the request's conversation gains that block's ENGINE error card
  instead of `close_fired_by_radar`.

## Contract history — v74 (preview `conditionReach` replaced by `readings`)

**Breaking at v74: one required output field replaced on one tool, and an opt-in reading added to
another.** Both now serve what an agent reads on a coin, in the decision-record format v73.3
introduced.

### Reshaped output — `preview_radar_resolution`

- **`conditionReach` is gone, replaced by `readings`**: one entry per on-duty agent, in on-duty order,
  each naming `agentId` and `agentDisplayName`. A `kind: "READ"` entry carries the agent's `reading`,
  the one `get_agent_coin_qualification` serves (below). A `kind: "UNSCORABLE"` entry, an agent whose
  evaluation was rejected, carries `coinDataStopped` instead: the coin's stopped-data reading, or
  null. One agent's rejection is its own entry, never a failed preview. The tool always asks for
  readings, so `readings` is null only under a `simulatedRegime`.
- **`blocksScanGate` has no successor.** Since v73 the preview refuses a slot agent with a condition
  the radar scan cannot read on the coin, so no previewed pair holds a permanently blocking
  condition. Whether the conditions hold the coin is the reading's own gate,
  `reading.live.reading.qualification.gates.requiredConditions`.
- **Read `reachReason` from the reading.** Each `READ` entry's
  `reading.live.reading.conditions.entries[]` lists the conditions: a `kind: "UNEVALUATED"` entry
  carries the condition's `conditionKey`, `name` and `reachReason`, and a `kind: "EVALUATED"` entry,
  the counterpart of a null `reachReason`, carries its outcome with its clause values.
  `declaration.required` marks the required ones, the set `conditionReach` covered.
- **A client that validates results against a cached output schema** fails the call until it lists
  the tools again, because the old schema required `conditionReach`. Reconnect, or re-list, after the
  server deploys.

### Wider input and output — `get_agent_coin_qualification`

- **`reading` (boolean, default false) asks for the pair's reading**, and each verdict gains the
  required-nullable `reading`, null unless asked. A call without the flag is answered as before, with
  `reading: null`.
- **`reading.live`** is the reading the verdict was built from, with `anchorBarStatus` (`live` while
  the anchor bar still forms), `scoredBarStart` (the bar the signals and gates were scored on) and
  `observedAt`. It is what the agent reads now, not a decision: the radar decides at the close.
- **`reading.lastClose`** is the deciding reading of the bar the agent's on-duty row names as its
  last close decision: `state: "RECORDED"` with that bar's close-decision `record`,
  `state: "PENDING"` with its `barStart` while that record is being written, or `state: "NONE"`.
  `get_radar_close_decisions` holds the decisions before it.

## Contract history — v73.3 (decision records)

Purely additive: **one read tool, one evaluation-attempt reason and four output fields added.** What
a decision read is now served: the radar's close decisions on a coin, the report behind a trade, and
the compose decision behind a gate block.

### Wider surface — one tool added

- **`get_radar_close_decisions`** (`coinId`; optional `agentId`, `before`, `limit`; `mcp:read`) — one
  coin's radar close-decision records, newest decided bar first: every bar an agent decided —
  `FIRED`, `CLAIMED`, `NOT_QUALIFIED` or `MISSED` — with the reading it was decided on (a miss's
  answer instead), its fire disposition and its versions. Your own records only: a SYSTEM agent's
  records on a coin belong to every user who deployed it. A page never splits a bar, so it can run
  past `limit`; to page back, pass the oldest record's `bar.barStart` as `before`. `toolCount` goes
  141 → 142.

### Wider output — the risk budget, Radar reads, the trade conversation, gate blocks and signal logs

- **`TradeEvaluationAttemptReasonCode` may read `SCREENED_OUT`** on `get_agent_budget`,
  `reset_agent_drawdown_baseline`, `get_radar_activity`, `get_radar_deployment`,
  `list_radar_deployments`, `preview_radar_resolution`, `get_trade_conversation`,
  `propose_entry_decision`, `list_gate_blocks`, `get_signal_log` and
  `get_public_agent_signal_log_detail`: compose's deterministic pre-model screen found no routable
  direction. That refusal now writes a gate block. It is public: the public profile carries it as is.
  A client holding its own closed copy of the enum rejects the new member; one that renders unknown
  reasons generically is unaffected.
- **`get_signal_log`'s `log` gains `reportSections`** (the report the model read, section by section,
  in the shape of `preview_strategy_report`'s `renderedSections`), **`promptDataSerialization`** (the
  serialization it was rendered under) and **`missingData`** (the data compose lacked), each null for
  a trade recorded before capture. `get_public_agent_signal_log_detail` carries none of them.
- **Each `list_gate_blocks` entry gains `decisionRecord`**: the compose decision record written with
  the block — its outcome, its evidence (the reading compose computed, the per-bar values a refused
  decided bar lacked, or none), its missing data and its versions. It is null for a block written
  before capture and for a block raised before compose.

## Contract history — v73.2 (decided-bar refusal)

**One member added to the evaluation-attempt reason**, published as output only, and two detail
fields added to gate blocks. A confirming-close fire now names the bar it decided, and compose reads
that bar or refuses with the new reason, instead of reading the newest completed bar at its own
instant.

### Wider output — the risk budget, Radar reads, the trade conversation, gate blocks and signal logs

- **`TradeEvaluationAttemptReasonCode` may read `DECIDED_BAR_UNAVAILABLE`** on `get_agent_budget`,
  `reset_agent_drawdown_baseline`, `get_radar_activity`, `get_radar_deployment`,
  `list_radar_deployments`, `preview_radar_resolution`, `get_trade_conversation`,
  `propose_entry_decision`, `list_gate_blocks`, `get_signal_log` and
  `get_public_agent_signal_log_detail`: compose refused a radar fire at the conditions stage, before
  any LLM call, because a per-bar value its conditions gate reads was not on its due bar for the bar
  the radar decided — its entry had not landed, or had gone. It is public: the public profile carries
  it as is. A client holding its own closed copy of the enum rejects the new member; one that renders
  unknown reasons generically is unaffected.
- **`list_gate_blocks`' `reasonDetail` gains `decidedBarStart`** (ISO 8601, the decided bar's open)
  **and `decidedBarTimeframe`** (the strategy timeframe), present on that reason alone.

## Contract history — v73.1 (strategy card fields)

Purely additive: **thirteen read-only fields added to every `list_strategies` row.** The input is
unchanged, and a client that ignores the fields is unaffected.

### Wider output — `list_strategies`

- **The strategy card:** `regimeTimeframe` and `lowerTimeframe` (the derived ladder rungs
  `get_strategy` already serves); `conditionTally`, `signalRuleTally` and `exitTally` (`armed` out of
  `total`, the four exit mechanisms); and `minRequiredCount`, `entryTrigger`, `minRiskRewardRatio` and
  `maxStopLossAtrMultiple`.
- **`forkedFromStrategyName`**, null when the strategy is not a fork or its source is neither yours
  nor a SYSTEM strategy.
- **`viewerBoundAgentCount` and `viewerOpenPositionCount`**, your own agents on the strategy and their
  open positions. `boundAgentCount` still counts every user's agents; read the viewer fields for
  yours.
- **`viewerPerformance`**, your own all-time results on the strategy, null when you never traded it.
  A trade counts toward the strategy recorded on the signal log that opened it, so rebinding an agent
  never moves it.

## Contract history — v73 (unreadable radar conditions refused)

**Breaking at v73: seven tools refuse bodies they used to accept, behind unchanged input schemas.**
A condition the radar acts on — a required one, a direction-setting one (a verdict carrier), an exit
one, and every condition they reference — must be readable by the radar scan on every coin the radar
acts on for its agent: each coin a Radar policy slots it on, enabled or paused; each coin it holds an
open position on, for its exit conditions; and each coin it has a pending manual request on.

### Rejected input — refused behind unchanged schemas

- **`VALIDATION_ERROR` with the authoring code `CONDITION_UNREADABLE_BY_RADAR_SCAN`** from
  `preview_radar_resolution` (every kind, for every slot agent whether on duty now or not, issuing no
  `previewToken`), `commit_radar_deployment_draft`, `rebind_intelligence_agent`, and
  `compile_strategy_plan` and `restore_strategy` on behalf of the bound agents the radar acts on (a
  strategy none of whose agents holds a slot, an open position or a pending request is never
  checked). `details.context.reachReason` says why: `INSTRUMENT` (the coin, or a benchmark section's
  own instrument, has no such data), `AGENT_TIMEFRAME` (the agent has no such rung) or `FEED` (the
  radar scan never reads that data: crowd reads, a spot read for an uncatalogued ticker, a timeframe
  the agent's plan does not load).
- **The message names the first conflicting agent, the condition, the column, the coin and the
  fixes**: stop the radar acting on the condition, make it read a column the scan has on that coin,
  or free the coin — take the agent off that coin's policy, close the position, or cancel the pending
  request. It is a fact about the pair, which no later sweep changes.
- **A refused compile issues no plan token**, so `stage_strategy_plan` cannot stage that content, and
  **`apply_strategy_plan` applies only a plan whose bound agents still hold the radar slot coins its
  compile checked**: a plan compiled before a deploy moved them fails verification. Compile again.
- **A condition reading a Session Field scalar** keeps `CONDITION_OPERAND_UNSERVED_IN_LANE`, now
  refused at the rebind and every strategy revision too, not only at the deploy.
- `stage_radar_deployment_draft` is unchanged: a draft holds no slot, and the preview its commit
  needs refuses. A body accepted under v72 is refused under v73 without one byte of it changing.

### Wider output — `propose_entry_decision`, `get_trade_conversation`

- **`propose_entry_decision` refuses a request whose agent the radar scan cannot read on the
  requested coin**, before its watch is registered, and releases its idempotency claim. It returns
  `type: "error"` with `error: { reasonCode: "CONDITION_UNREADABLE_ON_COIN", unreadable: {
  conditionKey, conditionName, column, coinTicker, reachReason } }`: facts only, no prose. Choose
  another coin, another agent, or a condition reading a column the radar reads on that coin, and
  send it again. `get_trade_conversation`'s error card carries the same `reasonCode` and
  `unreadable`.
- **A client that validates results against a cached output schema** fails a call that returns the
  new error until it lists the tools again, because the old schema has no such member. Reconnect, or
  re-list, after the server deploys.

### Refusals worth knowing before you apply, restore or rebind

- **`CONFLICT` with `details.reason: "RADAR_DEPLOYMENT_MOVED"`** from `apply_strategy_plan`,
  `restore_strategy` and `rebind_intelligence_agent`: the agents' radar slot coins moved after the
  write's check. Re-read and retry, so the retry's check covers the moved deployment; for a plan,
  compile again.
- **`commit_radar_deployment_draft` is a `CONFLICT`** when a slot agent's strategy or timeframes
  changed after its check. Preview again.

## Contract history — v72.0.1 (account read faults withheld on the public profile)

**No schema change: one value reclassified on one public read.**

### Reclassified output — `get_public_agent_signal_log_detail`

- **`pipeline.attempt.reasonCodes` carries `OWNER_PRIVATE`, with its detail omitted, where it would
  have carried `EQUITY_CHECK_UNAVAILABLE`, `ALLOCATION_CHECK_UNAVAILABLE`,
  `DAILY_COUNT_CHECK_UNAVAILABLE` or `APPROVAL_CHECK_UNAVAILABLE`.** Each says the account has an open
  block, which the public profile withholds. This supersedes the v71.1 note below that the public
  detail carries the two faults v71.1 added. `OWNER_PRIVATE` has been in that field's schema since
  v71, so a client validating against a cached output schema accepts it. `get_signal_log` still
  carries every precise code on your own agents.

## Contract history — v72 (public decision `userId` removed)

**Breaking at v72: one output field removed from one public read.**

### Removed output — `get_public_agent_signal_log_detail`

- **`log.linkedEntryDecision.userId` is gone.** It was the user the agent acted for. On a SYSTEM
  agent, which has no author and which any user may deploy, that named whoever deployed it, and the
  public profile deliberately shows no owner for a SYSTEM agent. There is **no replacement path** on
  the public read. A PRIVATE agent's author is `ownerUserId` on the agent's public profile, and the
  owner tool `get_signal_log` still carries `linkedEntryDecision.userId` on your own agents.
- **A client that validates results against a cached output schema** fails the call until it lists
  the tools again, because the old schema required the field. Reconnect, or re-list, after the server
  deploys.

## Contract history — v71.1 (two read-fault refusals)

**Two members added to the evaluation-attempt reason**, published as output only. When the server
cannot read an agent's daily trade count or its trading account's approval, the admission is blocked
with its own reason instead of borrowing the verdict it could not reach.

### Wider output — the risk budget, Radar reads, the trade conversation, gate blocks and signal logs

- **`TradeEvaluationAttemptReasonCode` may read `DAILY_COUNT_CHECK_UNAVAILABLE` or
  `APPROVAL_CHECK_UNAVAILABLE`** on `get_agent_budget`, `reset_agent_drawdown_baseline`,
  `get_radar_activity`, `get_radar_deployment`, `list_radar_deployments`, `preview_radar_resolution`,
  `get_trade_conversation`, `propose_entry_decision`, `list_gate_blocks`, `get_signal_log` and
  `get_public_agent_signal_log_detail`. `DAILY_TRADE_LIMIT_REACHED` and `AGENT_APPROVAL_EXPIRED` still
  mean what they say. A client holding its own closed copy of the enum rejects the new members; one
  that renders unknown reasons generically is unaffected.

## Contract history — v71 (owner-private reasons on the public profile)

**Breaking at v71: two public inputs narrow, and one public output widens.**

### Rejected input — `get_public_agent_signal_logs`, `get_public_agent_realized_trades`

- **`filter.rejectionReason` refuses the six owner-private failure reasons** —
  `BELOW_EXCHANGE_MINIMUM`, `INSUFFICIENT_BALANCE`, `INSUFFICIENT_MARGIN`,
  `AGENT_APPROVAL_EXPIRED`, `SIGNING_KEY_UNAVAILABLE`, `AGENT_HALTED` — with a validation error,
  where they used to filter. These tools read another user's agent, and a private reason answered a
  question about that user's budget, margin, approval, key or halt. No alias exists; filter by a
  public reason. `filter.expiryReason` still accepts every member.

### Wider output — `get_public_agent_signal_log_detail`

- **`pipeline.attempt.reasonCodes`, `pipeline.execution.failureReason` and `.expiryReason` may read
  `OWNER_PRIVATE`** in place of an owner-private reason, whose detail is then omitted. A client
  holding its own closed copy of these enums rejects the new member; one that renders unknown
  reasons generically is unaffected. A failed execution's `executionMessage` is now always null.
- **`get_signal_log` is unchanged**: on your own agents it still carries every precise code, its
  detail and the narrative.

## Contract history — v70.2 (allocation-check refusal)

**One member added to the evaluation-attempt reason**, published as output only. An admission the
server blocked because it could not read the account's allocation now carries
`ALLOCATION_CHECK_UNAVAILABLE`; `NO_AGENT_ALLOCATION` survives only on historical rows.

### Wider output — the risk budget, Radar reads, the trade conversation and gate blocks

- **`TradeEvaluationAttemptReasonCode` may read `ALLOCATION_CHECK_UNAVAILABLE`** on
  `get_agent_budget`, `reset_agent_drawdown_baseline`, `get_radar_activity`, `get_radar_deployment`,
  `list_radar_deployments`, `preview_radar_resolution`, `get_trade_conversation`,
  `propose_entry_decision` and `list_gate_blocks`. A client holding its own closed copy of the enum
  rejects the new member; one that renders unknown reasons generically is unaffected.
- **The reason detail no longer declares `availableUsd` or `requiredUsd`** (`get_signal_log`,
  `get_public_agent_signal_log_detail`). No response ever carried them.

## Contract history — v70 (risk-gauge `configured` removed)

**Breaking at v70: one output field removed from every risk-budget gauge.**

### Reshaped output — `get_agent_budget`, `reset_agent_drawdown_baseline`

- **`budget.gauges.<gauge>.configured` is gone** from all four gauges (`dailyTrades`, `exposure`,
  `drawdown`, `dailyLoss`). It could only read `true`: the daily-trades cap is at least 1, and an
  agent's exposure ceiling, drawdown stop and daily-loss stop are all required and strictly positive.
  Every gauge has a limit, so read `fill`, `remaining` and `breached` and render every meter enabled.
- **A client that validates results against a cached output schema** fails the call until it lists
  the tools again, because the old schema required the field. Reconnect, or re-list, after the server
  deploys.

## Contract history — v69.7 (insufficient-margin refusal)

Purely additive: **one member added to the trade-failure reason**, in both directions. An agent entry
the shared trading account cannot post the isolated margin for is now refused before any order is
sent, with its own reason. The same reason replaces `EXCHANGE_ERROR` when the exchange refuses an
order for margin first.

### Wider input — `get_public_agent_signal_logs`, `get_public_agent_realized_trades`

- **`filter.rejectionReason` accepts `INSUFFICIENT_MARGIN`**, where it used to refuse it.

### Wider output — `get_signal_log`, `get_public_agent_signal_log_detail`

- **`failureReason` may read `INSUFFICIENT_MARGIN`.** A client that switches exhaustively on the
  reason needs one more arm; one that renders unknown reasons generically is unaffected.

## Contract history — v69.5 (liquidation-buffer refusal)

Purely additive: **one member added to the trade-failure reason**, in both directions. An agent entry
whose hard stop no whole leverage can keep clear of liquidation is now refused before any order is
sent, with its own reason. Below that, an agent order's reported effective leverage may sit under the
agent's bound: it is lowered until the isolated liquidation is at least twice as far from the fill as
the hard stop.

### Wider input — `get_public_agent_signal_logs`, `get_public_agent_realized_trades`

- **`filter.rejectionReason` accepts `LIQUIDATION_BUFFER_UNREACHABLE`**, where it used to refuse it.

### Wider output — `get_signal_log`, `get_public_agent_signal_log_detail`

- **`failureReason` may read `LIQUIDATION_BUFFER_UNREACHABLE`.** A client that switches exhaustively on
  the reason needs one more arm; one that renders unknown reasons generically is unaffected.

## Contract history — v69 (Radar multi-agent duty)

**Breaking: one input removed from two tools, three outputs reshaped.** A Radar policy carries no
timeframe. Every rule whose conditions match puts its agent on duty at once, and each rule's regime
condition is read at that agent's own regime timeframe. A coin still holds one position at a time: at
most one fire per coin per pass, offered in rule priority.

### Rejected input — something you send is no longer accepted

- **`preview_radar_resolution`'s `SLOTS` request refuses `deploymentTimeframe`** as an unrecognized key.
  Send `{ kind: "SLOTS", slots }`.
- **`stage_radar_deployment_draft` refuses the `DEPLOYMENT_TIMEFRAME` axis** the same way. Stage only
  `RULES` and `DEFAULT_SLOT`.

### Reshaped output — something you read has a new shape

- **`resolvesNow`** on `get_radar_deployment`, `list_radar_deployments` and `preview_radar_resolution` is
  the coin's state (`section`, `isIdle`, `rotating`, one `reason`, the open-position owner) plus
  **`onDuty`**: one row per agent on duty, in priority order. Each row carries its slot, its regime reading
  at its own regime timeframe, its qualification verdict and gate, cooldown, block, `edgeSpent`, last flip
  and fire, and its own `closeDecision`. The single-winner fields (`onDutyAgentId` and its display pair,
  `matchedSlot*`, `regimeUsed`, and the per-agent fields the rows now carry) are gone. Render every row in
  the order served, and never pick one yourself.
- **`preview_radar_resolution`'s `conditionReach`** is one flat list, each entry naming its `agentId` and
  `agentDisplayName`.
- **Each deployment slot gains `agentRegimeTimeframe`**, the timeframe its rule's regime is read at.

### Removed output — a field you read is gone

- **`deploymentTimeframe`** on a Radar policy, and the **`DEPLOYMENT_TIMEFRAME`** axis in the radar
  draft's `content` and `axesMeta` on `get_radar_deployment_draft`, `list_radar_deployment_drafts` and the
  stage result.

### Wider enums — a value you may now receive

- **`closeDecision.outcome` gains `CLAIMED`**: the agent's close qualified, but a higher-priority agent
  took the coin's one fire that pass. Its edge is preserved, and it fires at a later close only if it
  still qualifies there.
- **`get_radar_activity` and `get_radar_activity_summary`** gain the events `ON_DUTY_JOINED` and
  `ON_DUTY_LEFT` (duty is journaled per agent) and the fire disposition `EDGE_PRESERVED_COIN_CLAIMED`.
  `curveDigest` describes the first agent on duty, named in `curveAgentName`.
- **`get_trade_conversation`** may carry the `close_claimed_by_radar` card.

The exported `battlegrid-radar-deployment` skill describes the v69 flow.

## Contract history — v68.1 (Arena regime sets)

Purely additive in schema, with **one refusal behind unchanged ones.** An Arena rule's regime condition
is a SET in the draft, as it always was in the committed deployment: one rule can fire in several
regimes, instead of one rule per regime.

### Wider input — `stage_deployment_policy_draft`

- **A rule's `regimes` may name several regimes**, where the draft capped it at one. The set is stored in
  the selectable-regime order, so a staged `[VOLATILE, BULL_EXPANSION]` reads back
  `[BULL_EXPANSION, VOLATILE]`. A regime named twice is refused.

### Wider output — `get_deployment_policy_draft`

- **The draft may return such a set.** `get_deployment_policy` has served sets all along, so a client that
  reads a committed deployment already handles them.

### Refusals behind unchanged schemas

- **`preview_deployment_resolution` (SLOTS), `preview_radar_resolution` (SLOTS) and
  `test_generate_deployment_grid` refuse a regime condition naming one regime twice**, as
  `VALIDATION_ERROR` at its `regimes` field, where they used to resolve or generate over it. The stage tools
  already refused a repeat, so no commit changes; a repeated member is a malformed set.

## Contract history — v68 (Arena drafts)

**Breaking: one tool retired, two inputs reshaped.** Arena deployment content now commits only as a
draft the player was shown a live preview of, as radar content has since v66. The player's deploy
editor and every conversation share one unsaved draft per arena.

### Removed tool — something you call no longer exists

- **`upsert_deployment_policy` is retired**, with no alias. Calling it is an unknown-tool error. To
  deploy or change an arena's deployment:
  1. `stage_deployment_policy_draft` the axes you are changing (`RULES`, `DEFAULT_SLOT`,
     `REGIME_ANCHOR`), with the `draftVersion` your last read returned;
  2. `preview_deployment_resolution` with `request: { kind: "DRAFT", draftVersion }` at the version
     staging returned;
  3. show the player the resolution and whether it will play (`enabledAfterCommit`), and on their word
     call `commit_deployment_policy_draft` with the `previewToken` that preview returned and
     `confirm: true`.

  Pausing is no longer a flag on the write: use `pause_deployment_policy`. **A first deployment always
  plays**; a replacement keeps its pause.

### Rejected input — something you send is no longer accepted

- **`preview_deployment_resolution`'s `request` needs a `kind`.** `{ kind: "SLOTS", slots, … }` is the
  old request. `{ kind: "DRAFT", draftVersion }` previews the player's draft of the arena at that
  version, composed over the deployed policy exactly as the commit writes it. `{ kind: "COMMITTED" }`
  previews the deployed policy a resume would arm. A request without `kind` is refused.
- **`delete_deployment_policy` requires `expectedPolicyId`** beside `expectedRevision`: a revision
  restarts at 1 when an arena is redeployed, so only the pair names the deployment you read.
- **A regime anchor override names its coin and timeframe together, or neither**, on every path
  including `test_generate_deployment_grid` and the SLOTS preview.

### Wider surface — eight tools added

- **`stage_deployment_policy_draft`**, **`get_deployment_policy_draft`**,
  **`list_deployment_policy_drafts`** and **`discard_deployment_policy_draft`** (`mcp:read`). None of
  them commits or arms anything.
- **`commit_deployment_policy_draft`** (`presetId`, `previewToken`, `confirm: true`; `mcp:wager`) — the
  only MCP committer of Arena content.
- **`pause_deployment_policy`** (`presetId`; `mcp:wager`) — no revision and no certificate.
- **`resume_deployment_policy`** (`presetId`, `previewToken`, `confirm: true`; `mcp:wager`) — needs the
  certificate a live `COMMITTED` preview returned.
- **`cancel_market_grid_submission`** (`sessionId`, `confirm: true`; `mcp:wager`) — the player's own
  cancellation and refund of one entry.

### Reshaped and wider output

- **`preview_deployment_resolution`** nests the resolution under `resolution` and gains
  **`previewToken`** (the certificate a live DRAFT or COMMITTED preview earns, null otherwise, good for
  five minutes) and **`enabledAfterCommit`**.
- **`pause_deployment_policy` and `delete_deployment_policy` return `openEntries`**: the entries the
  player's agent already made in the arena's pending sessions, each with its lock time and entry fee.
  They play out unless the player cancels them — tell the player and ask, then call
  `cancel_market_grid_submission` only for the entries they pick.
- **`get_deployment_policy`'s `authoringContext`** gains the arena's header facts
  (`regimeReferenceTicker`, `presetBadgeImageUrl`, `entryFee`, and `playerCount` — null when the arena
  has no pending session to count).
- The thought-log **`outcome`** gains **`SKIPPED_DEPLOYMENT_DISARMED`**: an entry job that found its
  deployment withdrawn, paused or no longer slotting its agent stood down before paying.

### Refusals worth knowing before you commit or resume

- **The certificate is bound to what you previewed**: your credential, the player, the arena, the
  subject, the deployment and its revision, the draft version and the composed content. Anything that
  moves is a `CONFLICT` and nothing is written. Preview again; never reuse the old certificate.
- **A commit never withdraws**: a draft with no rule and no catch-all is refused, naming
  `delete_deployment_policy`.
- **Resume is refused on a retired arena and on one the player's access was revoked from**; pausing and
  withdrawing stay open.
- **Deployment refusals answer `INVALID_DEPLOYMENT_POLICY`.**
- **`delete_deployment_policy` also ends the player's draft of the arena.**

### Vocabulary

`toolCount` goes 134 → 141 (eight added, one retired). `preview_deployment_resolution`'s input and
output, `delete_deployment_policy`'s input and output, `get_deployment_policy`'s and
`list_deployment_policies`' outputs, the three journal outputs and `test_generate_deployment_grid`'s
input (a session start now accepts up to 288 times a day) move; `upsert_deployment_policy`'s are
removed.

## Contract history — v66.1 → v67

**Breaking at v67: four output fields removed.** v66.1 and v66.2 were additive and are recorded here
with it.

### Reshaped output — `get_agents_hub` (v67, breaking)

- **`summary` loses `messagesUsedToday`, `dailyLimit`, `messagesUsedPercent` and
  `avgCostPerMessageUsd`.** They reported the in-app arena chat's daily message quota, and that chat
  is retired, so every value would have read zero. A strict client that reads them fails to parse the
  summary. The rest of the summary is unchanged; per-agent spend stays on each row's `cost24hUsd`.

### Wider surface — two tools added (v66.2)

- **`scan_coin_agents`** (`coinTicker`; `mcp:read`) — one coin evaluated against every one of the
  caller's own agents, ranked in four arrays: `qualified` by score, `rejected` with the first failing
  gate, `unscorable`, and `ineligible` with the code `propose_entry_decision` would refuse the agent
  with (`AGENT_NOT_ACTIVE`, `MODEL_INACTIVE`, `AGENT_HALTED`). `rank` is global across the four.
  Rate-limited per user: a refusal is `RATE_LIMITED` with `retryAfterSeconds`.
- **`get_onboarding_requirements`** (no input; `mcp:read`) — the caller's readiness ladder: every
  rung, the ladder's counts and the next rung (counted over three milestones from v120).

### Reshaped output — `get_strategy_draft` (v66.1)

- **`draft` gains `lastSource`** — the surface of the draft's latest write (`form`, `commander`,
  `telegram` or `mcp`), as the agent and radar draft reads already publish. Before v66.1 every read of
  an existing strategy draft failed its output check with `INTERNAL_ERROR`; it now succeeds.

### Vocabulary

`toolCount` goes 132 → 134. The added tools' schemas are new; `get_strategy_draft`'s and
`get_agents_hub`'s output schemas move. Descriptions that named the app's retired Agent Toolbox trade
tab now name Commander.

## Contract history — v66

**Breaking: one tool retired and one input reshaped.** Radar content now commits only as a draft the
player was shown a live preview of. The player's radar builder and every conversation share one
unsaved draft per coin.

### Removed tool — something you call no longer exists

- **`upsert_radar_deployment` is retired**, with no alias. Calling it is an unknown-tool error. To
  deploy or change a coin's Radar policy:
  1. `stage_radar_deployment_draft` the axes you are changing;
  2. `preview_radar_resolution` with `request: { kind: "DRAFT", draftVersion }` at the version staging
     returned;
  3. show the player the resolution, and on their word call `commit_radar_deployment_draft` with the
     `previewToken` that preview returned and `confirm: true`.

  Pausing is no longer a flag on the write: use `pause_radar_deployment`.

### Rejected input — something you send is no longer accepted

- **`preview_radar_resolution`'s `request` needs a `kind`.** `{ kind: "SLOTS", deploymentTimeframe,
  slots, simulatedRegime? }` is the old request. `{ kind: "DRAFT", draftVersion }` previews the
  player's draft of the coin at that version, composed over the deployed policy exactly as the commit
  writes it. `{ kind: "COMMITTED" }` previews the deployed policy a resume would arm. A request
  without `kind` is refused.

### Wider surface — seven tools added

- **`stage_radar_deployment_draft`**, **`get_radar_deployment_draft`**,
  **`list_radar_deployment_drafts`** and **`discard_radar_deployment_draft`** (`mcp:read`). The draft
  axes are `DEPLOYMENT_TIMEFRAME`, `RULES` (the complete ordered rule list, first = highest priority)
  and `DEFAULT_SLOT`, each written whole. None of them commits or arms anything.
- **`commit_radar_deployment_draft`** (`coinId`, `previewToken`, `confirm: true`; `mcp:wager`) — the
  only MCP committer of radar content.
- **`pause_radar_deployment`** (`coinId`; `mcp:wager`) — no revision and no certificate: a disarm never
  waits on a read.
- **`resume_radar_deployment`** (`coinId`, `previewToken`, `confirm: true`; `mcp:wager`) — needs the
  certificate a live `COMMITTED` preview returned.

### Reshaped output — `preview_radar_resolution`

- Gains **`previewToken`**, the certificate a LIVE preview (no `simulatedRegime`) of `DRAFT` or
  `COMMITTED` earns — null otherwise, and good for five minutes. It also gains
  **`enabledAfterCommit`**: whether the policy trades once the previewed write lands. A paused
  policy's draft stays paused.

### Refusals worth knowing before you commit or resume

- **The certificate is bound to what you previewed**: your credential, the player, the coin, the
  subject, the deployment and its revision, the draft version and the composed content. If the
  player edits the draft, another commit lands, the coin is redeployed, or an agent in it is deleted,
  the commit or resume is a `CONFLICT` and nothing is written. Preview again; never reuse the old
  certificate.
- **`commit_radar_deployment_draft` takes only a draft certificate**, and `resume_radar_deployment`
  only a committed-policy one.
- **`discard_radar_deployment_draft` with `confirm: true` requires `expectedVersion`**: the version the
  unconfirmed call named and the player was shown. A draft that moved since is answered again, and
  nothing is removed.
- **`delete_radar_deployment` also ends the player's radar draft of the coin.**

### Vocabulary

`toolCount` goes 126 → 132. `preview_radar_resolution`'s input and output schemas move, and
`upsert_radar_deployment`'s are removed.

## Contract history — v65

**Breaking on one input, and four refusals behind unchanged schemas.** Agent staging now names the
draft version its proposal was read against, and three commits and one stage step aside where they
would otherwise land around the player's open draft or on a strategy that moved.

### Rejected input — something you send is no longer accepted

- **`stage_agent_draft` requires `draftVersion`**, an integer ≥ 0: the `version` the
  `get_agent_draft` read you proposed against returned, or `0` when it returned `{ draft: null }`.
  A call that omits it, or sends a negative or fractional number, is refused at the boundary. On a
  new create draft send `0`, then reuse the `version` each accepted call returns.

### Refusals worth knowing before you stage or commit

- **A `draftVersion` above the draft's own is refused.** A draft's version only grows, so no read
  ever returned it: the draft you read was saved or discarded since. Read again — never raise the
  number to get past the refusal.

- **The contested-axis refusal is measured from your `draftVersion`**, not from a read the call
  makes for itself, so an edit the player made between your read and your stage is refused by name
  rather than silently overwritten.

- **`update_strategy_signal_rule` and `restore_strategy` answer `CONFLICT` while the player holds a
  draft of that strategy.** Compile the tune and stage it with `stage_strategy_plan`; for a restore,
  ask the player to save or discard their draft first. A caller whose player holds no draft is
  unaffected.

- **`stage_strategy_plan` refuses a plan the strategy committed past** after the plan compiled,
  with the same answer `apply_strategy_plan` gives: compile again against what is committed now.

- **Every refusal around an open draft names its version** in `details.draftVersion` — the
  committers above, the agent committers, and a stage refused for a version above the draft's own —
  so you can read the draft the player holds and propose against it.

### Changed meaning, unchanged shape

- **A draft axis's `source` names the door it came through.** A Telegram Commander turn stamps
  `telegram` and a connected client stamps `mcp`, where every staging call used to stamp
  `commander`. Both values were already in the enum.

- **A draft's `version` keeps counting after a save or discard empties it.** The next draft for the
  same agent or strategy starts above the last version rather than at `1`, so a version you read is
  never reissued to a different draft.

### Vocabulary

`toolCount` stays 126. One input schema moves, `stage_agent_draft`'s; no output schema moves.

## Contract history — v64.1

Purely additive in schema, with **one refusal behind an unchanged one.** An agent's unsaved
configuration now has a server home — the same owner-scoped *draft* strategies gained in v63.1 — so
the agent form, Telegram and a connected client all see one set of unsaved values. These tools are
how a conversation reaches it, and the two agent committers now step aside while it is open.

### Wider surface — four tools added

- **`stage_agent_draft({ request: { agentId?, axes } })`** writes proposed axes into the player's
  draft for an agent and commits **nothing**: the values become the agent's configuration only when
  the player saves. Unlike `stage_strategy_plan` it takes the axis *values* — `IDENTITY`,
  `BEHAVIOR`, `MODEL`, `TRADING_CONFIG`, and for an agent not yet created `STRATEGY_BINDING` — each
  written **whole**, so `BEHAVIOR` carries all three of risk, outlook and conviction and
  `TRADING_CONFIG` the complete agent-owned configuration. Axes you omit keep their values.
  Structure is checked on the way in; ranges are checked only when the player saves.

- **Omit `agentId` to open a create draft.** The server mints the id and the response carries it;
  name that id on every later call so one draft accumulates rather than a second opening beside it.

- **`get_agent_draft({ request: { agentId } })`** reads one draft, or answers `{ draft: null }` —
  not part-way through that agent is a value, not an error. `baseRevision` is `null` for an agent not
  yet created, and `baseMoved` reports an agent committed past the revision the draft was written
  against.

- **`list_agent_drafts({ request: { cursor? } })`** answers "what am I part-way through?" for a
  conversation holding no agent id, newest first. Offer to continue one of these before starting a
  second.

- **`discard_agent_draft({ request: { agentId, confirm } })`** destroys one draft on the player's
  word. Called with `confirm: false` it destroys nothing and is refused with when the draft was last
  written and which surface wrote it — tell the player that, then ask.

### Refusals worth knowing before you stage or save

- **A staged proposal refuses the axes the player typed after your call read the draft.** The
  refusal names the axes; read the draft again and propose against what they now have. Another
  surface's write to a *different* axis is retried once for you, then reported as a conflict.

- **`STRATEGY_BINDING` is refused on an agent that exists.** Rebinding replaces an agent's
  configuration and stays its own confirmed call, `rebind_intelligence_agent`.

- **`update_intelligence_agent` and `rebind_intelligence_agent` answer `CONFLICT` while the player
  holds a draft for that agent**, naming staging as the act available. Nothing about their input or
  output changed, and a caller whose player holds no draft is unaffected — this is the one change
  existing code can observe.

### Vocabulary

`toolCount` 122 → 126. No input or output schema of an existing tool moves.

## Contract history — v64

**Breaking, and it is a removal you will feel on two tools.** A vocabulary that never depended on
your draft was being re-serialized into every preview result; it now lives on discovery and the
preview names it.

### Reshaped output — `preview_strategy_report`

- **`conditionColumns` covers only the sections your report RENDERS.** It used to cover every
  section the server's header inventory holds, which meant every report-level scalar on every
  preview whether or not its module was placed — 36,652 bytes of payload, with each metric's gloss
  repeated once per scope (11 market-breadth sentences published as 99). If you read
  `session-field`, `market-breadth` or `reference-pairs` groups off a preview, they are gone.

- **Nothing stopped resolving.** The header inventory is unchanged, so a condition naming
  `mktBreadth_crypto` resolves exactly as it did. What changed is where you read its prose from.

- **`vocabularyDigest` is new** — the sha256 identity of the authoring catalog that render described
  its columns against, and the same digest a plan token binds as `authoringCatalogDigest`. Resolve
  the vocabulary once, cache it against this string, and re-resolve when it moves.

- **`structure.columns[].meaning` is gone.** It was a positional per-header string that neither
  serialization ever rendered — the glossary paragraph in `section.text` is built from
  `spanFragments`, and the structured arm always omitted `meaning`. `spanFragments` is unchanged.

- **`budgetUsage.estimatedTokens` now measures the whole served payload**, not the rendered module
  text inside it. Existing drafts read several times higher against the same cap. That is the fix,
  not a regression: the byte cap is measured on the serialized result and cannot be reported inside
  it, so this is the only meter that can warn you before a refusal — and it was counting about a
  tenth of what actually refuses.

### Wider output — `list_strategy_vocabulary`

- **`scalarFamilies` is where the vocabulary went.** Every report-level scalar family with its
  section, and one entry per METRIC carrying its gloss, legal condition operators, closed label
  vocabulary, read contract (`closesReadable` / `developingRead`; v84 replaces `closesReadable` with
  `conditionHold`) and the scopes it is measured at.
  One gloss per metric with its scopes named against it, never one per pair.

- **Served whole under every category.** A scalar describes the report, not a metric family, so it
  is not filtered by the `category` you asked for. The ambient session family carries
  `moduleKey: null` — it places no module and its operands are nameable all the same.

### Reshaped output — `compile_strategy_plan`

- **`reviewContext.columns` is gone.** It recompiled a full column contract per authored custom
  column — about 2,100 bytes for a five-header trajectory — describing columns the embedded
  `reportPreview.conditionColumns` already describes per rendered header. Ask
  `get_strategy_column_contract` when you want a column's exact normalized contract.

- **`approvedPlan.creationSeed` is gone.** It was the dense 84-rule scorecard *before* the
  overrides, published beside a `postState.signalRules` that is the same list *after* them and an
  `explicitRuleOverrides` naming exactly what differs. Apply never saw it either.

### Wider input acceptance

- **The section array and a custom section's column array lose their `maxItems: 64`.** That bound
  restated a configured cap of 32 as a looser 64 that never refused anything. `budgets.sections` and
  `budgets.sectionColumns` from discovery are the published values, and the server enforces them
  before it reads any market data.

### What to do

Call `list_strategy_vocabulary` once for the scalar vocabulary, key your cache on the preview's
`vocabularyDigest`, and drop any code that reads scalar groups off `conditionColumns`,
`structure.columns[].meaning`, `reviewContext.columns` or `approvedPlan.creationSeed`. A preview's
size now tracks the report and cohort you composed rather than the size of the platform's catalog.

## Contract history — v63.2

Purely additive again, and smaller: **one optional input field.** Drafts now cover a strategy that
does not exist yet, so a playbook you author in chat survives between compiles instead of starting
over each time.

### Wider input — one optional field on one tool

- **`compile_strategy_plan`'s CREATE arm gains an optional `strategyId`**, naming the create draft
  this compile continues. Omit it and the server mints an id exactly as it always has, so nothing
  you send today breaks.

- **Send it to accumulate; omit it to start fresh.** A first CREATE names nothing and mints; stage
  that plan and the draft opens at the minted id, which `list_strategy_drafts` and the plan itself
  both report. Name that id on the next CREATE and the second plan carries the same identity, so the
  one draft accumulates rather than a second opening beside it.

- **WHY YOU HAVE TO SAY IT.** The server will not choose for you. A compile knows only who you are —
  it has no conversation id — and you may hold several create drafts, so picking one could write this
  playbook's values over another's. A compile that names none mints a third id rather than guessing.

- **It names a draft; it does not choose an id.** It is accepted only as the identity of a create
  draft you own. An id naming no such draft is refused, as is one naming a draft for a strategy that
  already exists.

### Behaviour changes behind unchanged schemas

- **`stage_strategy_plan` admits a CREATE plan**, opening the create draft at the plan's own id when
  none exists yet. Its input is still `{ planToken }` alone, and the contested-axis refusal applies
  identically.

- **`list_strategy_drafts` rows gain `baseRevision`.** It is `null` for a create draft — a strategy
  that does not exist has no committed revision to be based on — and that null is the only thing that
  distinguishes one. There is no `kind`, `isNew` or `status` field beside it.

- **A create draft reserves nothing.** It consumes no quota and holds no name, so both are decided
  when the strategy is actually created. Holding drafts past your limit is legal; creating past it is
  not.

### Vocabulary

`axes.create` gains `strategyId`. No domain gains a value, and `toolCount` stays 122.

## Contract history — v63.1

Purely additive: **four new tools, nothing you send today changes.** A strategy now has an
owner-scoped *draft* — the unsaved authored values a player is part-way through — and these are how
an agent reads it, writes a compiled plan into it, and destroys one. The canonical record for every
contract move is `docs/architecture/MCP_CONTRACT_HISTORY.md` in `battlegrid-app`; the served version
is what the handshake announces.

### Wider surface — four tools added

- **`stage_strategy_plan({ request: { planToken } })`** writes a compiled plan's own changed axes
  into the owner's draft. It commits nothing and does **not** spend the plan, so the same token is
  still directly applicable afterwards. `planToken` is the only member the request accepts.

- **`get_strategy_draft({ request: { strategyId } })`** reads one draft, or answers `{ draft: null }`
  — "you are not part-way through this one" is a value, not an error. It reports `baseMoved` when the
  strategy has been committed past the revision the draft was written against.

- **`list_strategy_drafts({ request: { cursor? } })`** answers "what am I part-way through?" for a
  conversation holding no id. It includes a draft whose strategy you can no longer see, marked
  `strategyExists: false`, because that is exactly the work a player has lost track of.

- **`discard_strategy_draft({ request: { strategyId, confirm: true } })`** destroys one draft. The
  confirmation is required and unsaved values have no other copy; the strategy, its revisions and
  your other drafts are untouched.

### Refusals worth knowing before you stage

- **A staged plan refuses the axes you typed after it compiled.** `stage_strategy_plan` answers
  `CONFLICT` naming `contestedAxes`, the version the plan compiled over and the draft's own version
  per axis. Compile again so the plan absorbs those edits, then stage. A *previous staging* on the
  same axis is not a contest — only the owner's own hand is.

- **An apply refuses a plan whose draft has moved since.** Moved, discarded and
  already-committed-by-a-sibling are one answer with one recovery: compile again.

### Vocabulary

`toolCount` 118 → 122. No input or output schema of an existing tool moves — the draft version a
plan was compiled over rides inside the opaque plan token, which no schema declares.

## Contract history — v61

One part to read first: **the per-condition evidence clock is gone**, and what replaced it is not a
rename. Which bar a condition reads is now decided by the surface asking — a decision reads completed
strategy bars, a display read shows the forming one — and by each candle column's own Confirmed /
Developing selector. `closes` survives and changes meaning. The canonical record for every contract
move is `docs/architecture/MCP_CONTRACT_HISTORY.md` in `battlegrid-app`; the served version is what
the handshake announces.

### Rejected input — something you author is no longer accepted

- **A condition entry carrying `clock` is REFUSED** (61.0.0, `read-higher-timeframes-per-column`).
  The authoring schemas are `.strict()`, so `compile_strategy_plan`, `apply_strategy_plan`,
  `fork_strategy` and the HTTP save alike fail the body with the unknown-key error. There is no
  replacement key to send: the decision instant belongs to the caller, not to the condition. Two
  input hashes move, `compile_strategy_plan`'s and `preview_strategy_report`'s — the two tools that
  accept a condition entry.

- **`closes` stays mandatory and means something new.** It is now *held for N completed strategy
  bars* (1–5). Above `1` it is legal only over a header a completed bar actually moves, at or above
  the strategy timeframe, never over a developing read, and only where the condition carries a clause
  of its own — a referenced condition resolves once and contributes the same answer to every bar, so
  a hold reached only through a reference would count reads that never happened.

### Changed shape — what you receive moves

- **`ConditionOutcome.closeClock` becomes `hold`, and it is NON-NULL for every condition.** A
  one-close condition reads `0 or 1 of 1` rather than serving an absence, so a client no longer
  branches on whether the reading exists. The count is taken from completed strategy bars whatever
  basis the surface evaluated on.

- **`ReportConditionColumnDTO.closeClockReadable` becomes `closesReadable`, beside a new
  `developingRead`.** The first answers whether a condition addressing that header may hold more than
  one completed bar; the second states whether the header reads the bar still in progress at the
  decision instant. Both are server-supplied — derive neither. Eight output hashes move, covering
  every tool that serves a strategy's conditions or a report's addressable columns.

### Wider input — nothing you send today breaks

- **The `bars` selector is declared on eleven candle-series transforms, not four.** `value`,
  `classifyZone`, `classifyState`, `distance`, `spread`, `crossDetect` and `bandTouch` join
  `trajectory`, `aggregate`, `efficiency` and `maxShare`. It carries **no default value**, because
  the default is a rule rather than a constant: Confirmed (`"closed"`) above the strategy timeframe,
  and at or below it the series as the frame carries it. The resolved answer is served per column on
  `effectiveParameters.bars` — `null` where discovery has no anchor to resolve a rung against.

- **A higher-timeframe level is measured from the current strategy-bar price.** Distances and the
  candle label classifiers compare against the frame's current price rather than the higher-timeframe
  bar's own close, which could be a full higher-timeframe bar stale. A distance chained into a series
  keeps every slot on its own bar's close.

### Vocabulary

`domains.conditionClock` is removed; `domains.columnBars: ["all", "closed"]` takes its place, and
`axes.condition` loses `clock`. `toolCount` stays 117.

## Contract history — v60

One release train, four numbers, and two parts to read first: **`propose_entry_decision` no longer
decides in the call**, and **a closed trade's `tradeStatus` now follows its net P&L**. v55 through v59 are not written up here; the canonical record for
every contract move is `docs/architecture/MCP_CONTRACT_HISTORY.md` in `battlegrid-app`, and the
served version is what the handshake announces.

### Rejected input — something you author is no longer accepted

- **The entry axis names no bar but the strategy's own, and three of its keys are gone** (60.0.0,
  `decide-entry-on-strategy-close`). The authoring schemas are `.strict()`, so `compile_strategy_plan`,
  `apply_strategy_plan`, `fork_strategy` and `restore_strategy` REFUSE a body carrying
  `entry.confirmTf` (the deciding bar is the strategy's own timeframe, so a required input whose only
  legal value was another field of the same strategy is absent rather than mirrored), `entry.closes`
  and `entry.bandAtrMultiple` (a multi-bar hold is declared on the condition that needs it; the
  displacement band is replaced by the platform's own entry-deviation gate, measured against the
  decided close), and the whole `exit` object (the open-position exit lane judges one closed candle
  of the position's strategy timeframe). Exactly one input hash moves, `compile_strategy_plan`'s.

- **`entry.trigger: AT_SIGNAL` is retired for authoring** (60.0.0, `retire-at-signal-trigger`, riding
  the same number). Refused on every authoring surface and on a RESTORE, which rebuilds a stored
  revision through the same value object. The enum member stays READABLE on every strategy read and
  on a fired decision's provenance, so a pre-retirement revision is still legible — it just cannot be
  re-authored. The three that remain are `ON_CANDLE_CLOSE`, `STOP_THROUGH_LEVEL` and `ON_RETEST`.

### Changed meaning, unchanged shape

- **`tradeStatus` follows NET P&L on every closed trade** (60.3.0, `label-trade-outcome-by-pnl`).
  No schema hash moves for this and the values you receive change anyway. It used to map the close
  REASON onto a verdict — every `TAKE_PROFIT` was `WON`, every `STOP_LOSS` was `LOST`, and a
  `MARKET_CLOSE` of either sign was the neutral `CLOSED` — so a stop that filled after a break-even
  reprice was reported as a loss and a take-profit eaten by fees as a win. `LIQUIDATED` still
  outranks the number, because a force-close is not a verdict about the trade; `CLOSED` now means
  only that there is no outcome row to judge. A client that counted `WON` rows was counting
  take-profits.

- **A proposal is QUEUED, not decided** (60.2.0, `queue-manual-entry-for-close`). This is the entry in
  this section to act on. `propose_entry_decision` registers a request against the agent's next
  strategy-bar close and returns immediately: no model runs, nothing is spent, and the call carries
  `type: "queued"` with `request` — `requestId`, the bar (`barStart`), when the answer is due
  (`decidesBy`) and the last instant that bar may still be decided (`windowEndsAt`). The answer
  arrives later, in the agent's conversation and, when it proposes a trade, in
  `list_pending_approvals`. A close that does not qualify, a window that passes with no sweep, and a
  bar the agent's own radar deployment decided first are each recorded in the conversation instead.

  `recommendation` and `no_trade` REMAIN in the union: the idempotency registrar replays results
  recorded before this release for their TTL, so a client that dropped those members would fail on
  its own retry. **A client written against 60.2 handles `queued` and `error`**; one that must also
  replay handles all four.

### Reshaped output — the same call returns a different shape

- **The four retired entry keys leave every strategy read** (60.0.0) — `get_strategy`,
  `list_strategies`, `fork_strategy` and both plan envelopes — and `confirmTimeframesByMainCandle`
  leaves `list_strategy_vocabulary`, because there is no confirm set left to publish.

- **`entryDiscipline.closes` and `.bandAtrMultiple` go `number` → `number | null`** (60.0.0) on
  `get_trade_outcome_by_decision` and `list_trade_outcomes`. Null on every decision fired after this
  release, which authors neither; a non-null pair dates the row to the arming era.

### Widened enum — new members your own copy rejects

- **`TradeConvErrorCode` gains `REQUEST_PENDING`** (60.2.0), on the SURFACE arm of
  `propose_entry_decision`'s error: one pending request per user and coin, so a second is refused. A
  coin already carrying a pending or live position is refused before anything is queued, as an
  ENGINE-origin `OPEN_POSITION_CONFLICT` — a member that was already published, reaching this surface
  for the first time.

### Additive in the same span

- **The exit names the leg that filled** (60.3.0, `label-trade-outcome-by-pnl`). `TradeOutcomeDTO`
  and the pipeline outcome summary gain `exitRepriceSource`: the reprice that placed the protection
  leg which actually closed the position — `BREAK_EVEN`, `TRAILING`, `TIME_DECAY`,
  `MANUAL_OVERRIDE`, `UPDATED` — or null on every close no protection leg filled and on a leg that
  was never repriced. It is the mechanism behind the verdict above, so read it beside `closeReason`
  before calling a stopped-out trade a failure. The enum is the one `get_position_audit_history`
  already publishes. Four output hashes move; no input schema does.

- **Two tools join the catalog for the request lifecycle** (60.2.0, `queue-manual-entry-for-close`).
  `get_entry_request` (read scope) reads a request that is still pending and is `NOT_FOUND` once it
  has been answered, cancelled or expired — the answer is in the conversation, not there.
  `cancel_entry_request` (`mcp:wager`) withdraws one before its bar is decided. `toolCount` 115 → 117.

- **Three radar reads publish the close decision** (60.1.0, `add-radar-close-decision-state`).
  `get_radar_deployment`, `list_radar_deployments` and `preview_radar_resolution` carry one further
  key on `resolvesNow`: `closeDecision`, non-null whenever an agent is on duty for the pair. It
  carries the deciding `timeframe`, the `nextCloseAt` instant, a `state` of `WAITING` or `DEFERRED`
  (a bar has closed and no sweep has decided it yet), and `last` — the bar, the instant, the outcome
  (`FIRED` / `NOT_QUALIFIED` / `MISSED`), the gate and the closed reading's score against its
  minimum — or null before the pair's first close decision.

  **Read it first on a close-deciding pair.** The sibling `qualified` and `qualificationBlock` fields
  are the per-minute DISPLAY reading there and decide nothing, so an agent ranking them reports
  "qualified — watching for a setup" about a pair whose last three closes were each refused. Neither
  field is removed or reshaped. A `NOT_QUALIFIED` outcome with a NULL gate beside a score at or above
  the minimum is the consumed edge — the close qualified and the baseline was already spent — stated
  by the server so no client compares the two numbers.

## Contract history — v37 → v54

Eleven majors reached authors while this section stopped at v36. That gap is the mechanism, not an
oversight: since v31 a contract move needs no release here, so nothing forced a note to be written —
and the documentation ships inside the tarball, so a note written but unpublished reaches nobody.
Both halves are now closed by a rule keyed to the *served* contract rather than to a release of this
package.

**50.0.0 and 51.0.0 arrived late, and the reason is worth naming.** The re-vendoring errand that
used to carry these notes is now a generated export
(`battlegrid-app/server/scripts/export-mcp-skills.mjs`), and it owns three paths — `skills/`,
`skills/EXPORT.json`, and the vendored digest. It deliberately does not touch this file. So the
digest kept arriving on time while the note stopped travelling with it, and this section sat at
v49.5 against a served contract of 51.0.0. Nothing a client could observe was wrong; what was
missing was the sentence telling them so. **A contract move still needs a human-authored entry
here, and the export lane will not remind you.**

### Accepted again — input that was rejected now compiles

Nothing to migrate. This is the one direction that cannot break a client: a body the server used to
refuse is now stored. Listed because a client that special-cased the refusal can delete that branch.

- **A signal rule patch no longer forces you to restate `allocation` and `required`** (51.0.0,
  `fix-signal-rule-patch-semantics`). On `update_strategy_signal_rule`, and on the `rules` element
  of `compile_strategy_plan`, both fields become optional and join `params` under ONE omission
  rule: **an omitted mutable field preserves the stored value for that signal.** "Raise this
  signal's weight" is now expressible.

  ```jsonc
  { "strategyId": "…", "expectedRevision": 7, "signalId": "volume_surge",
    "allocation": 3 }               // `required` and `params` keep exactly what is stored
  ```

  **Every existing client keeps working** — a complete payload is still a valid patch — so this is
  listed for what you can now STOP sending. Before it, both fields were mandatory on every rule
  surface, so a caller that had not first read the current rule had to invent a value it was never
  asked about. That is not hypothetical: revision 5 of a production strategy flipped `required`
  false → true unasked while moving a weight 2 → 3, turning a scoring signal into a **mandatory
  gate** — which changes whether the agent takes trades at all.

  One boundary on the newly legal ground, and it breaks nothing: a patch carrying **no** mutable
  field is refused — *"A rule patch must change something: supply at least one of allocation,
  required or params."* — rather than minting a no-op revision. Under 50.0.0 that request could not
  be formed at all, so nothing that used to work is now refused.

- **An arming trigger no longer constrains its required conditions' clock** (49.4.0,
  `restore-arming-trigger-authoring`). `compile_strategy_plan`, `apply_strategy_plan` and
  `fork_strategy` accept a strategy whose entry trigger is `ON_CANDLE_CLOSE`, `STOP_THROUGH_LEVEL`
  or `ON_RETEST` **while a required condition reads the `LIVE` clock**. v48.1 announced that pairing
  as rejected, naming the offending condition key on `VALIDATION_ERROR`; that refusal is gone.

  Why it was withdrawn, since the reasoning matters more than the rule: it ran against the whole
  assembled strategy, so it refused *every* edit to a strategy in that shape — a rename, one report
  column, one signal weight — plus restore and fork. For a strategy whose required conditions read
  columns that can never carry a `CLOSE` clock (zone distances, perp/spot flow), there was no legal
  shape to move to at all. And its premise — that the pairing can never fire — was measured before
  the arming lifecycle was corrected, and no longer holds.

  The underlying question, *should an entry that waits for a close be decided on a forming bar*, is
  now settled where the decision is made rather than by refusing the author's declaration.

### Changed meaning, unchanged shape

- **`blocksScanGate` reads `true` for a class it did not** (50.0.0, `own-scan-served-set-once`), on
  `preview_radar_resolution`. Blocking is now derived from the lane's **served set** rather than
  switched over the reach reason, so a `FEED`-reason refusal on an operand no reader in the lane
  serves BLOCKS instead of deferring. No field changes shape, and a client that already renders the
  key renders the new answer — but a client that treated `blocksScanGate: false` as "this will
  resolve once data arrives" now sees a deployment that will not fire. Nothing in the payload tells
  you this moved.

- **Three tools serve different values for identical input** (47.3.0, `derive-scan-fetch-from-report`).
  The radar scan leg now derives its timeframe fetch from the strategy's **report** rather than the
  on-duty agent's three perception rungs, so a required condition addressing an absolute timeframe
  outside those rungs — never evaluated at scan before — now is. No field moves; the values do:

  | Tool | What moves |
  |---|---|
  | `preview_radar_resolution` | `conditionReach[].reachReason` goes `AGENT_TIMEFRAME` → `null` |
  | `get_radar_activity` | `scanReachReason` moves the same way, **on new rows only** — rows already written keep what they were recorded with |
  | `get_agent_coin_qualification` | `reachReason` moves the same way; its sibling `verdict` moves `UNMEASURABLE` → a decided verdict |

  **Read the last one carefully:** a client treating `UNMEASURABLE` as "this gate is switched off"
  will now see that gate **BLOCK**. `AGENT_TIMEFRAME` keeps its member and narrows to the one cause
  no fetch can discharge. Nothing in the payload tells you this moved.

### Rejected input — something you author is no longer accepted

- **A condition naming a `swingHi` / `swingLo` header is refused — the indicator is a Donchian
  channel** (53.0.0, `rename-donchian-channel`). The rolling-window extremes indicator computed the
  highest high and lowest low of the trailing 20 closed bars — a Donchian channel — under a swing
  point's name, and the name asserted a property the value does not have (a swing high survives being
  broken; a channel edge re-anchors the instant it is). Every layer of the vocabulary moves at once,
  with no alias: a clause on `compile_strategy_plan`, `apply_strategy_plan` or `fork_strategy` naming
  a header on the old stems — `dist_swingLo`, `dist_swingHi_4h`, `dist_swingLo_rank_near`, any
  timeframe- or rank-suffixed form — is refused as `CONDITION_COLUMN_UNKNOWN` where 52.0.0 accepted
  it. The same shapes exist on the `donchianHi` / `donchianLo` stems, which
  `get_strategy_column_contract` lists with the labels *20-bar high* / *20-bar low*. Every value is
  the same number under its new name.

  **Rename the stems** (`swingHi` → `donchianHi`, `swingLo` → `donchianLo`, suffixes unchanged) in
  every condition and Market Read marker you author. That is the whole migration for what you send.

- **`entry.levelSource` is refused — the level is derived, never authored** (52.0.0,
  `derive-entry-level`). The strict `entry` object on `compile_strategy_plan`, `apply_strategy_plan`
  and `fork_strategy` is six keys — `trigger`, `confirmTf`, `closes`, `bandAtrMultiple`,
  `levelOffsetAtrMultiple`, `validForBars` — and a body carrying `levelSource` is refused naming
  the key where 51.0.0 accepted it. `STOP_THROUGH_LEVEL` rests a stop past the swing channel's
  CURRENT edge in the trade's direction (the 20-bar high for a long, the 20-bar low for a short);
  `ON_RETEST` rests a limit in front of the edge a close most recently BROKE. Your two dials are the
  unsigned distance from that edge (`levelOffsetAtrMultiple`, 0–2 ATR; a long adds, a short
  subtracts) and the bar validity (`validForBars`, 1–24). A meaningful `validForBars` under
  `AT_SIGNAL` or `ON_CANDLE_CLOSE` is now refused as `PARAMETER_NOT_HONOURED` like the other level
  dials.

  **Drop the key.** That is the whole migration for what you send; the six-key example below is
  the current shape.

- **`update_strategy_signal_rule` requires `confirm: true` when the strategy has bound agents**
  (51.0.0, `fix-signal-rule-patch-semantics`). The write re-materializes scoring configuration onto
  every bound agent immediately — including agents holding open USDC positions — and until now
  nothing on the server asked. A rule edit on a strategy with one or more bound agents is refused
  without the flag, and the message names the count. An edit on a strategy with **nothing bound is
  unaffected**, and so is every path through the web editor.

  **Send `confirm: true`.** That is the whole migration, and `confirm` is published on the input
  schema — but nothing in the schema says WHEN it becomes mandatory, because the condition is the
  bound-agent count rather than the shape of your body. The refusal rides the existing
  `VALIDATION_ERROR` code, so a client that omits it discovers the rule at the refusal.

  Why it moved to the server: the guard existed, but only as served prose the calling model could
  decline — and did, twice in production on 2026-08-24. `archive_strategy` and
  `rebind_intelligence_agent` have taken a server-enforced `confirm` all along; single-rule tuning
  was the outlier among its own siblings, and it is the one that writes to scoring.

- **A radar deployment is refused when its strategy reads a session-field scalar** (50.0.0,
  `own-scan-served-set-once`). `upsert_radar_deployment` refuses a deployment whose slot agents'
  bound strategy carries a condition reading one of five SESSION-FIELD scalars — `fieldPlayers`,
  `fieldUpBias`, `fieldBiasDir`, `captConc`, `picksSpread` — with
  `CONDITION_OPERAND_UNSERVED_IN_LANE`. A body accepted under 49.5.0 is refused under 50.0.0
  without one byte of it changing.

  **Why a refusal and not a warning.** Those five describe a game SESSION, and radar runs outside a
  session at BOTH its stages — so such a condition can never resolve there. The deployment formed
  no fire edge and the agent did nothing on that coin, silently, forever. The refusal converts a
  permanent silence into an error at the moment you author it.

  **Migrate** by moving the clause to a scalar radar reads — the Market Breadth or Reference Pairs
  families, which are market-wide reads with no session dimension — or by binding the strategy to
  an arena agent instead. The error carries both halves: `allowedDomain` enumerates every servable
  header, and the message names the sections.

  **Strategy authoring is untouched by this bump.** The same strategy is legal, and reads those
  scalars correctly, on an arena agent — which is why the refusal is on the DEPLOYMENT and not on
  `compile_strategy_plan` / `apply_strategy_plan`.

- **A benchmark-bound section no longer accepts crowd metrics or rank transforms** (49.0.0,
  `fix-benchmark-legality-save-path`). On a custom section carrying a non-null `benchmarkTicker`, a
  column whose metric is enrichment-stage (the `CROWD_*` family, `FLOW_ALIGN`, `SMART_RETAIL`,
  `CAPTAIN_CONF`, `CONFIDENCE`, `SETTLED_AT`, the `PERP_SPOT_*` trio) is refused with
  `REPORT_COLUMN_BENCHMARK_METRIC_UNSUPPORTED`, and one carrying a `rank` transform in either the
  direct or the chained position with `REPORT_COLUMN_BENCHMARK_TRANSFORM_UNSUPPORTED`. Every tool
  accepting a section array is affected, and no other byte of your body changes.

  **Fix it by moving the column, not by retrying.** Both readings are defined *relative to the
  cohort being evaluated* — a crowd reading is what this session's players did, a rank is a position
  among the coins under evaluation — and a benchmark is deliberately outside that cohort. Neither
  has a value there, which is why such a column could never render. Put it on an ordinary section
  (`benchmarkTicker: null`), or drop it.

  **This is a fix, not a new rule.** The restriction shipped with benchmark sections and was already
  enforced by the column builder, by report materialization, and by `get_strategy_column_contract` —
  so an author who checked a column against discovery first has been seeing this refusal all along.
  What changed is that the SAVE path now asks the same question. Previously it did not, so such a
  section persisted and then failed at every evaluation instead of at authoring.

- **A custom report section no longer accepts `timeframe`** (48.0.0,
  `remove-section-anchor-override`). The per-section anchor override is gone. Every tool accepting a
  section array — `compile_strategy_plan`, `preview_strategy_report`, `derive_strategy_rule_view`,
  and `apply_strategy_plan` — refuses a section carrying it: `sections[N]: Unrecognized key(s)`,
  with no other byte of your body changing. Drop the key. A section's columns resolve against the
  **strategy** timeframe, and a column reaches any other timeframe by pinning it on the column
  (`timeframe: { abs: '4h' }`) — which it could always do. Relative column references
  (`anchor`/`lower`/`regime`) are untouched, and are the point: they track the strategy.

- **A custom report section requires `notes`** (43.0.0, `add-authored-section-notes`). Every tool
  accepting a section array — `compile_strategy_plan`, `preview_strategy_report`,
  `derive_strategy_rule_view` — refuses a section without it: `sections[N].notes: Required`, with no
  byte of your body changing. Send explicit `null` for "no note". It is required rather than optional
  because these payloads are a FULL REPLACE: an omitted key and an explicit `null` would be the same
  request on the wire, so every rebuild site would silently clear a note its author wrote.
  `benchmarkTicker` carries the same required-nullable discipline for the same reason.

- **Every condition requires `clock` and `closes`** (44.0.0, `add-condition-clock`), and **`exit`**
  arrives with them. A condition entry now carries eight keys, not five. `clock` is `"LIVE"` (the
  previous behaviour — the forming bar) or `"CLOSE"` (settled bars); `closes` is how many consecutive
  closed bars must read true, 1–5, and is always `1` under LIVE. No wire default, for the same
  whole-set-replacement reason as `notes`: a defaulted key would let an unrelated re-save silently
  un-clock an enforced money gate back to forming-bar evidence.

  A `CLOSE` clock is accepted only where a closed frame can change the reading — the clause must
  resolve from the coin's own candle series at offset 0. Frame-inert operands (perp-payload scalars,
  published rolling changes, ranks, zone entities, regime labels, enrichment metrics, session
  scalars) are refused with `CONDITION_CLOCK_OPERAND_ILLEGAL` naming the header and the remedy: split
  that clause into its own LIVE condition and `conditionRef` it. `exit: true` is legal only under
  `clock: "CLOSE"` — an exit fired on a forming bar is an intrabar exit.

- **A strategy requires a six-key `entry` object** (44.0.0 for four keys, 47.0.0 for three more —
  `add-entry-on-close`, `add-level-trigger-execution` — and 52.0.0 removed `levelSource`,
  `derive-entry-level`). Required on every CREATE, on `compile_strategy_plan`, `apply_strategy_plan`
  and `update_intelligence_agent`. A client sending 44.0.0's four-key object is refused with
  `entry.levelOffsetAtrMultiple: Required` without one byte of it changing.

  ```jsonc
  "entry": {
    "trigger": "AT_SIGNAL",          // | ON_CANDLE_CLOSE | STOP_THROUGH_LEVEL | ON_RETEST
    "confirmTf": "4h",               // the strategy timeframe or the rung below it — nothing else
    "closes": 1,                     // 1–5; must be 1 unless ON_CANDLE_CLOSE
    "bandAtrMultiple": 1.0,          // > 0, and <= the platform's entry-deviation gate
    "levelOffsetAtrMultiple": 0,     // 0–2, UNSIGNED distance from the derived edge; 0 unless a level trigger
    "validForBars": 4                // 1–24 of the strategy's own bars; 4 unless a level trigger
  }
  ```

  `AT_SIGNAL` with those values is byte-identical to pre-44 behaviour. The legality matrix runs one
  way: all six keys are always present, so a MEANINGFUL value under a trigger that ignores it is
  refused rather than accepted-and-dropped — a dial never silently does nothing.

- **A `strategyTimeframe` the platform does not ingest is refused** (39.0.0,
  `move-renderer-to-rendered-section`) on `get_coin_market_context`, where it was previously
  accepted. The number is the only signal a client gets.

- **`eventType` gains `ENTRY_EXPIRED_UNCONFIRMED`** (48.1.0, `fix-entry-arming-lifecycle`) on
  `get_radar_activity` and `get_radar_activity_summary` — an armed entry that reached its episode
  lifetime without ever receiving a confirming close. A client holding its own closed copy of that
  enum rejects the new member; one that switches exhaustively on it needs the branch.

  `entryVoidCause` is deliberately **unchanged** and still carries exactly `BAND`, `CONDITIONS`,
  `STRUCTURAL`. Each of those is a measurement taken *at* a close, so an episode that reached no
  close gets its own event type rather than a fourth cause — `ENTRY_VOIDED` means "called off at the
  close", a claim this outcome must not make.

  The authoring boundary also gains a refusal with **no schema change**: a strategy declaring an
  arming trigger whose `required` conditions read the `LIVE` clock is rejected on the existing
  `VALIDATION_ERROR` code, naming the offending condition key. Same code, same shape, new reason —
  so nothing in the published schema tells you it can now happen.

### Removed — no alias exists

- **`SWING_LOW` / `SWING_HIGH` leave the stop and take-profit method enums, and the four S/R
  indicator keys leave the signal vocabulary** (53.0.0, `rename-donchian-channel`). `DONCHIAN_LOWER`
  / `DONCHIAN_UPPER` and `donchian_upper` / `donchian_lower` / `prev_donchian_upper` /
  `prev_donchian_lower` carry the same values; nothing answers to the old names.

- **`get_coin_market_context` is REMOVED** (40.0.0, `retire-get-coin-market-context`). Calling it
  returns an unknown-tool error. There is deliberately **no alias**: a silent redirect would hide a
  payload shape change from a client that never asked for one. Use `get_market_context`.

- **`get_macd_heatmap` leaves the published surface** (41.0.0). Same shape of break, same absence of
  an alias.

- **`isPrimary` is removed from every published `EvaluatedSignal`** (38.0.0) — `get_signal_log`,
  `get_public_agent_signal_log_detail`, and every other tool returning a signal scorecard. Reading it
  now finds the key absent rather than false.

### Reshaped output — the same call returns a different shape

- **`scan_agent_coins` returns the ranking, not an explanation of every coin** (54.0.0,
  `fix-mcp-scan-row-altitude`). The scan used to wrap the app's full per-coin qualification verdict
  in every row — two directions with candidate-level construction and a stop-loss policy band, four
  gates each with its own measurement, condition reach reasons, the ATR corridor. For a 78-coin
  catalog that was **82,147 characters, ~1,053 per row**, which is past the tool-result cap of every
  client we know of: the calling model received a file path instead of an answer, so the tool did not
  deliver its result even when the scan succeeded.

  `rows` is gone. Three ranked arrays replace it, and `rank` is **global across all three**, so
  reading them in this order reproduces the server's own sequence:

  ```
  qualified[]   { rank, coinTicker, scorePercent, coinDataStopped }
  rejected[]    { rank, coinTicker, scorePercent, firstFailReason, scoreShortfallPercent }
  unscorable[]  { rank, coinTicker, coinDataStopped }
  ```

  Array membership now carries what the row `kind` discriminator and the `qualifies` flag used to,
  and both are gone with them; `firstFailReason` is non-nullable on a rejected row, because a
  non-qualifying verdict always names the gate that blocked it. Rows also lose `long`, `short`,
  `gates`, `tradeableAtrRange`, `evaluatedAt`, `coinName`, `assetClass` and `category`.

  Two things are new. The agent's `agentId`, `agentName`, `strategyTimeframe` and `minScorePercent`
  move to an `agent` object carried **once** instead of on all 78 rows — `null` when the scan scored
  nothing at all. And `scoreShortfallPercent` is server-computed: how far below the minimum the score
  fell, non-null exactly when the aggregate score is what blocked, so you never subtract a published
  threshold from a published reading yourself.

  `scanStartedAt`, `coinsScanned` and `qualifiedCount` are unchanged, and so is every coin: same
  rows, same order, same ranks, same verdicts, same rate buckets, same evaluator. Only the fields
  moved — about 8.8 KB for the same 78-coin scan.

  **Migration.** Read `qualified` / `rejected` / `unscorable` instead of `rows`, and take the agent's
  thresholds from `agent` rather than from the first row. For a shortlisted coin's full per-direction
  and per-gate detail, call `get_agent_coin_qualification` on up to 12 tickers — it carries every
  dropped field and costs no second scan (the scan is rate-limited to 3 per agent and 10 per user a
  minute; the probe is not).


- **Report headers, glosses and signal indicator keys are renamed for the Donchian channel**
  (53.0.0, `rename-donchian-channel`). Every report surface — `preview_strategy_report`,
  `get_strategy_section_template`, the agent prompt previews — renders `donchianHi` / `donchianLo`
  and their `dist_…` / `…_rank_near` forms where it rendered `swingHi` / `swingLo`, with the labels
  *20-bar high* / *20-bar low* and glosses that say what the number is (the highest high / lowest low
  of the last 20 closed bars — the channel's edges). Signal definitions
  (`get_strategy_signal_definition`, `list_strategy_signals`) and signal-log `indicatorValues`
  carry `donchian_upper` / `donchian_lower` / `prev_donchian_upper` / `prev_donchian_lower` for the
  four S/R signals. Signal ids, the `SUPPORT_RESISTANCE` module and its display names are unchanged.

  **Read the new keys.** A reader keyed on `swing_high` / `swing_low` finds nothing; the values are
  the same numbers under the new keys.

- **The stored entry discipline no longer names a level source** (52.0.0, `derive-entry-level`).
  `StrategyDTO.entry` (`get_strategy`, `list_strategies`, the `fork_strategy` / `archive_strategy` /
  `restore_strategy` envelopes) and the apply envelope's `postState.entry` lose `levelSource`.
  `TradeOutcomeDTO.entryDiscipline` (`get_trade_outcome_by_decision`, `list_trade_outcomes`) loses
  it and gains `levelOffsetAtrMultiple: number | null` — the offset in force at the fire, `null` on
  rows written before its column existed. A reader that rendered the level source renders the
  geometry from `trigger` and the outcome's `direction` instead: which edge and which order shape
  are a pure function of those two fields, so no stored copy is served.

- **`update_strategy_signal_rule` gains its own response envelope** (51.0.0,
  `fix-signal-rule-patch-semantics`). It no longer shares `{ strategy }` with its siblings. The
  response is `{ strategy, ruleChanges }`, where `ruleChanges` is the server's own before/after
  pair for the edited signal — `[{ signalId, before, after }]`, each side a full rule object. It is
  `null` when the mutation changed no rule, **never `[]`**.

  **Report the change from that pair, not from memory.** The planner always computed the diff and
  the tool discarded it, so a caller narrating what it just did had only its own recollection of
  the before-value. One production edit shipped a wrong receipt on top of a wrong write that way,
  and the write was unreconstructable from the audit trail afterwards.

  Additive, but published on a `.strict()` shape — a decoder pinned to the old two-key object
  rejects the new key. `fork_strategy`, `archive_strategy` and `restore_strategy` keep the shared
  `StrategyResponseSchema` and publish exactly what they did; it was deliberately NOT widened for
  them, so this reshape reaches one tool only.

- **An entry void now names the gate that refused it** (49.5.0,
  `fix-arming-trigger-clock-authority`), on `get_radar_activity_summary`. In the cause rollup, the
  `ENTRY_VOID` group's `gateCode` widens from always-`null` to `QualificationGateCode | null`: a
  conditions-side void carries the gate that blocked — `AGGREGATE_BELOW_MIN`,
  `REQUIRED_COUNT_BELOW_MIN`, `REQUIRED_CONDITION_FALSE` — while a band void stays `null`, because
  that void happens on a reading that qualified and has no failing gate to name.

  A client that renders the field through the same enum the response already uses on four other
  cause arms needs no change. One that treated it as a literal `null` — a strict decoder pinning the
  type, or a branch keyed to its absence — sees a value it did not expect. That is the whole
  migration.

  Why it moved: the group previously collapsed every conditions-side void under one label. The
  first 26 in production carried that label while two different gates had produced them, and none of
  them was a required condition being false. The rollup ships counts rather than rows, so the gate
  could not be recovered client-side.

- **The normalized report section loses `timeframe`** (48.0.0, `remove-section-anchor-override`), on
  every tool that publishes a strategy: `get_strategy`, `fork_strategy`, `archive_strategy`,
  `restore_strategy`, `update_strategy_signal_rule`, `apply_strategy_plan`, and
  `compile_strategy_plan`'s post-state. A strict parser rejects the shorter object; a lenient one
  reads a section whose anchor is the strategy timeframe, which it now always is.

- **`get_strategy_column_contract` renames its anchor, both ways** (48.0.0). The request field
  `sectionTimeframe` becomes `anchorTimeframe` — same meaning, and still optional. On the response,
  `timeframe.requiresSectionTimeframe` becomes `requiresAnchorTimeframe`, and
  `timeframe.sectionTimeframeOverrideAllowed` is **removed**: it published whether a column could go
  in an anchor-overridden section, and no section can be overridden. One call also stops being
  refused — a timeframe-inert metric supplied with an anchor now compiles.
  `REPORT_COLUMN_SECTION_TIMEFRAME_UNSUPPORTED` leaves the `authoringCode` vocabulary.

- **`RenderedSection.notes` stops carrying provenance** (42.0.0, `separate-section-facts-from-read`),
  on `preview_strategy_report`, `compile_strategy_plan` and `get_market_context`. A new REQUIRED
  `provenance: string[]` carries it instead. A client reading provenance out of `notes` now reads an
  author's prose, or nothing — which is a silent misread, not an error.

- **`preview_strategy_report.renderedSections[]` gains `authoredNote`** (43.0.0), the author's read
  for a custom row and `null` on a platform row. Additive, but published on a `.strict()` shape.

- **`get_radar_activity` serves its evaluation curve on the FIRST PAGE ONLY** (37.0.0), and
  `get_radar_activity_summary` is added. A client reading the curve off a later page finds it absent.

### Widened enum — new members your own copy rejects

- **The stop and take-profit method enums gain `DONCHIAN_LOWER` / `DONCHIAN_UPPER`** (53.0.0,
  `rename-donchian-channel`), replacing `SWING_LOW` / `SWING_HIGH` on the signal-pipeline detail
  schemas — trade-setup options, R:R-rejected pairs and candidate levels. A copy of either enum that
  rejects unknown members must add the two new ones; the two old ones never appear again.

- **`TradeExecutionFailureReason` gains `LEVEL_NOT_RESTABLE`** (52.0.0, `derive-entry-level`): a
  level entry refused at placement because its resting price sat on the wrong side of the exchange
  mid — a buy stop at or below it, a buy limit at or above it, and the mirror for a sell. It appears
  on the `list_signal_logs` failure-reason filter input and on the signal-pipeline execution
  summary's `failureReason`, with origin `CLIENT_GATE`. There is no distance limit: a level far from
  the mark rests until its bar validity expires.

- **The authorable metric vocabulary widens by 29 keys** (46.1.0, `add-indicator-catalog-coverage`):
  Keltner (`KC_UPPER`/`KC_MID`/`KC_LOWER`), Supertrend (`ST_LINE`/`ST_DIR`), Hull (`HMA20`),
  WaveTrend (`WT1`/`WT2`), QQE (`QQE_RSI_MA`/`QQE_STOP`), Parabolic SAR (`PSAR`), Ichimoku
  (`ICHI_CONV`/`ICHI_BASE`/`ICHI_SPAN_A`/`ICHI_SPAN_B`/`ICHI_LAG`), Williams %R (`WILLR14`),
  Stochastic RSI (`STOCH_RSI14`), session pivots (`PIVOT_P`/`PIVOT_R1`–`R3`/`PIVOT_S1`–`S3`), plus
  four already-published fields that became addressable: `BB_UPPER`, `BB_LOWER`, `DI_PLUS`,
  `DI_MINUS`.

  Additive on the wire — every request you can send today is still accepted. It is called out here
  because a client holding its own closed copy of the metric enum rejects the new members, and
  because **an agent holding a cached belief that these are inexpressible will substitute for a
  primitive the platform now serves**. That failure raises no error at all: the author is simply told
  a strategy cannot be built.

- **`EntryTrigger` gains `STOP_THROUGH_LEVEL` and `ON_RETEST`, and `EntryLevelSource` is published
  for the first time** with four members (47.0.0). Additive on their own; the required keys above are
  what make that bump a major.

- **Each signal-checklist item's `measured` object gains a required `triggered` boolean** (47.2.0,
  `fix-entry-prompt-signal-evidence`) on `get_signal_log` and `get_public_agent_signal_log_detail`,
  on the `numeric` and `categorical` arms. Additive and MINOR — a client ignoring it is unaffected —
  but it is named here because a client parsing that output strictly rejects the new key, and because
  leaving 47.2 unlisted would make a reader wonder what happened to it.

  The `unavailable` arm deliberately does **not** carry `triggered`: "the claim could not be joined to
  a stored result" and "the signal did not fire" are different states, and leaving the key off that
  arm makes conflating them a type error rather than a convention.

### Additive in the same span

- **Two tools join the catalog for the agent trade flow** (52.1.0, `add-mcp-agent-trade-flow`).
  `scan_agent_coins` evaluates every active coin against one of your agents in a single call and
  returns them server-ranked, on the same use case, buckets and ranking the app's own TRADE-tab scan
  serves. `propose_entry_decision` runs the conversational trade turn headlessly for one (agent,
  coin) and returns its terminal in the stream's own vocabulary: `type: recommendation` carrying the
  PROPOSED `TradingEntryDecisionDTO` row that `get_entry_decision` and `list_pending_approvals`
  already publish, `type: no_trade`, or `type: error` carrying the turn's `TradeConvError` verbatim.
  Nothing narrows and no existing schema hash moves; the 12-ticker `get_agent_coin_qualification`
  stays as the spot-check probe.

  **`idempotencyKey` is REQUIRED on `propose_entry_decision`** — it is the turn's own key, and a
  same-key retry replays the recorded terminal rather than paying for a second inference. That
  includes a post-billing `LLM_FAILURE`, which is returned as a value for precisely that reason.
  Pre-engine faults are typed errors instead: `RATE_LIMITED`, `NOT_FOUND`, `CONFLICT` for a same-key
  call still in flight, and `SERVICE_UNAVAILABLE` when the surface is switched off. Both tools
  refuse with `RATE_LIMITED` carrying `retryAfterSeconds` under the same per-(user, agent) limit the
  app itself enforces, so a scan is never served stale or partial.

- **`get_regime_snapshot` publishes the evidence behind the verdict** (47.1.0,
  `publish-regime-classification-evidence`). The snapshot gains `evidence`: the quantities the
  classifier read, the gates it tested them against, the signed margin to the gate deciding whether
  the current label survives, and the two decision facts only the classifier holds — `gateState`
  (`cleared` / `held` / `dropped`) and `directionSource` (`di` / `ema`). Nothing narrows; a client
  that ignores the field is unaffected.

  Read `gateState` before you trust a trend label: **`held` means the ADX hysteresis buffer is
  carrying the PREVIOUS bar's label rather than this bar re-confirming it** — a materially weaker
  claim wearing the same word, and one no client could previously detect. `directionSource: 'ema'`
  is the same shape of warning: the direction came from the fallback that fires precisely when the
  DI spread is indecisive. The margin is signed so **positive always means "the current label
  survives by this much"**, in every gate state, so it is safe to branch on its sign.

  `conviction` is a BRANCH DISCRIMINATOR, not a confidence: it encodes *which* rule in the priority
  ladder matched, not how comfortably it matched. The margins carry comfort. A client reading
  conviction as a strength score is reading it wrong, and always was — this release just makes the
  alternative available.

- **Thirteen metric keys join the catalog** (47.1.0) — the `regime` family gains `REGIME_STATE`,
  `REGIME_CONVICTION`, `REGIME_RUN_BARS`, `REGIME_TREND_GATE`, `REGIME_TREND_MARGIN`,
  `REGIME_TREND_SOURCE`, `REGIME_DI_SPREAD`, `REGIME_VOL_ATR_RATIO`, `REGIME_VOL_BBW_RATIO`,
  `REGIME_MOM_BULL_VOTES`, `REGIME_MOM_BEAR_VOTES`, `REGIME_CRASH_MARGIN` and `REGIME_CRASH_LATCH`,
  making the composite regime and its evidence addressable in a report column or condition for the
  first time. Only a client that switches exhaustively on `MetricKey` needs new branches.

  Not a contract change, but worth knowing if you author conditions: the report grammar's regime
  metrics now resolve from the **confirmed close** on every path. They previously resolved from the
  forming bar when a report was rendered and the confirmed close when the scan swept, so the same
  condition could read differently in preview than in production. Same wire shape; same bar
  everywhere now.

## Contract history — v12 → v36

> **The number in this heading is a CONTRACT version, not this package's version.** The npm badge at the top
> tracks the proxy's own code; this section tracks the server's wire contract. They move independently **by
> design**: a contract move needs no release here, because a connected proxy relays the contract out of the
> upstream handshake rather than declaring it. So a package on `31.x` listing contract history up to `36.x` is
> correct — not a version someone forgot to bump. Read the live pair from the startup stderr lines or
> `GET /mcp/version`; see [Rediscovery & versioning](#rediscovery--versioning) for why.

These are the server contract breaks between contract 12 and contract 36. Most of the span shipped while the package sat at `11.0.0`; contract 31 landed after this package reached `31.0.0`, and the two numbers matching is coincidence — since v31 the announced contract is relayed from the server, so a package version says nothing about a contract version. They are **contract** history, not package releases: from v31 the announced contract is relayed live and a contract move is no longer a release here. Grouped by what a client observes, with the contract version that introduced each.

**The proxy itself is unchanged.** It embeds no schemas, pins no contract version, and forwards `{ request }` verbatim. Every break below lands on whatever *authors* the payload or *reads* the result, never on the proxy.

### Changed meaning, unchanged shape — the one to read first

- **`compile_strategy_plan` is no longer read-only or idempotent** (33.0.0, `rehydrate-approved-plan-on-apply`). Its input, its output and its behaviour toward your strategy are unchanged — it still changes no strategy, agent or revision — but it now parks the plan it approved for its own apply to read, and **each call mints a distinct record and a distinct token**. `readOnlyHint` and `idempotentHint` are published as `false` accordingly. A client that retried a compile that had already succeeded, or fanned two out in parallel for one edit, was doing so on the strength of the old annotation: **do neither.** Compile once per reviewed payload. Nothing in the payload tells you this moved.

- **Position-size presets are now a RISK BUDGET** (30.0.0, `split-stop-geometry-from-risk`). `smallPct` / `mediumPct` / `largePct` stop denoting a share of the ORDER (`notional = pct / 100 × headroom × leverage`) and start denoting the share of headroom placed **at risk** (`notional = headroom × riskPct / stopDistancePct`, capped at the margin headroom can post). Same keys, same types, same accepted range: **nothing in the payload tells you the meaning moved.** A client still sending `22.0` for MEDIUM is asking to risk 22% of its budget on one trade rather than roughly 2%. Typical risk budgets are `0.5`–`3`; the platform defaults moved to `1 / 2 / 3`. Leverage stops multiplying order size and becomes a constraint only.

### Rejected input — something you author is no longer accepted

- **`upsert_deployment_policy` requires `enabled`** (35.0.0, `add-arena-deployment-pause`). The arena deployment gains an owner-owned pause, and the flag that carries it is **required, not optional** — a body accepted under contract 34 is refused under 35 without one byte of it changing. Required is the whole point: this call replaces the entire policy, so an omitted key and an explicit `true` would be the same request on the wire, and every client that rebuilt a policy without the flag would silently resume a deployment its owner had paused. Read the value from `get_deployment_policy` and send it back. **There is no separate pause verb** — pausing and resuming are this same call with the flag flipped.

  Do not reach for `enabled: false` to un-deploy. It keeps every slot and stops play, which is the opposite of withdrawing: `delete_deployment_policy` is the withdrawal verb, and it discards the rules permanently. `upsert_deployment_policy` refuses an empty slot set, and its rejection names both routes.

- **A signal rule flagged `required` at allocation Off is rejected** (34.0.0, `enforce-required-allocation-invariant`). `required` and `allocation` are two independently editable fields encoding one thing — whether and how a signal participates — so `{ required: true, allocation: 0 }` was representable and meant nothing: the scorecard's triggered set already excludes Off, so such a rule could neither satisfy `minRequiredCount` nor block a trade. It is now refused on **every** rule-writing surface — `compile_strategy_plan`, `apply_strategy_plan` and `update_strategy_signal_rule` alike.

  Three things make this one easy to trip over. It is an **input-acceptance narrowing**: a payload accepted under contract 33 is refused under 34 without one byte of it changing. It is **invisible in the published schema** — `zod-to-json-schema` drops effects by construction — so you cannot pre-validate it from `tools/list`, and the typed error IS the contract: read `details.inertRequiredSignalIds`, which carries the complete sorted list of offending signals, rather than the message, which names a bounded prefix. And **nothing is repaired for you**: the server will not raise the allocation (that would invent a scoring weight you never chose) nor clear the flag (that would discard your intent silently). Pick one and resend; either satisfies the boundary.

- **`apply_strategy_plan` no longer accepts the plan** (33.0.0, `rehydrate-approved-plan-on-apply`). Its input narrows to `{ planToken, confirm }`. A `plan` member is **rejected as an unknown key** — not accepted, not ignored, and with no transitional dual shape — so every client that built the payload breaks on the next connection, which before this is what every published surface told it to do. The server keeps the plan its own compile approved and reads it back, so **you copy nothing out of the compile response**: forward `planToken` byte-for-byte and confirm.

  Three consequences worth knowing. The 256,000-byte cap on the apply payload is **gone with the payload**, so a large authored surface no longer becomes impossible to apply through a conversational client; the compiled plan is still capped and compile still enforces it. `PLAN_APPROVAL_NOT_FOUND` joins the error vocabulary for a token no approved plan answers to — already applied, lapsed, or never issued, all one code, because the recovery is the same in each case: compile again. And a validation refusal (a quota, a name collision, a bound agent that changed, a moved catalog) now **leaves the approved plan applicable** — clear the cause and confirm again with the same token while it lives, rather than recompiling.

- **The agent brain is no longer a preset union** (32.0.0, `remove-agent-presets`). `create_intelligence_agent` stops taking the `brain` discriminated union: `modelId` and `behavior` become required top-level fields and the `{ kind: 'PRESET' | 'CUSTOM' }` wrapper is gone, so the old shape fails on the unknown key **and** on two now-missing required fields. `update_intelligence_agent` drops `brainPreset`; `modelId` and `behavior` stay independently optional and are now **always honoured**, closing an accept-and-ignore where a named preset silently discarded a model sent beside it.

- **`apply_strategy_plan` now publishes the same bounds as `compile_strategy_plan`** (31.0.0, resolving #4495). Eleven position-management dials were declared three times server-side and two copies had drifted, so apply advertised `trailingGivebackPct` as a bare number where compile advertised 25–55, and dropped `trailingTriggerR`'s `multipleOf 0.01` — the constraint pinning storage precision so a sub-precision value is rejected rather than rounded onto the trail-from-entry sentinel `0`. Nothing bad could ever commit (the digest would not match), but the refusal you got was a binding mismatch, which arrived as a bare `INTERNAL_ERROR`. Apply's published bounds only **narrow** to compile's; a client that copies values from `approvedPlan.postState`, as it should, is unaffected. Separately the trio `minStopLossAtrMultiple` / `maxStopLossAtrMultiple` / `minRiskRewardRatio` is published as a bare declaration by both tools, its real bounds being runtime-tunable and inexpressible in JSON Schema.

- **The stop-loss ceiling changed unit** (30.0.0). `maxStopLossPct` (a percent of entry) becomes `maxStopLossAtrMultiple` (a multiple of ATR), and the accepted range narrows from `(0, 100]` to `(0, 3]`. It is a rename **and** a re-denomination — mapping the old value onto the new key sends a number one to two orders of magnitude too large. The objects are `.strict()`, so a 29.x client sending `maxStopLossPct` is rejected with an unknown-key error. A new cross-field rule comes with it: `minStopLossAtrMultiple < maxStopLossAtrMultiple` is now a real comparison and is enforced.
- **The grid-confidence and trade-conviction bars left the agent** (28.0.0, `remove-agent-rule-defaults`). `tradingConfig.gridMinConfidence` and `minTradeConviction` are removed from the shared `.strict()` config; a bar is declared on the arena slot or radar slot that fires.
- **The agent no longer carries either entry guard** (26.0.0). `create_agent` and `update_agent` stop
  accepting `tradingConfig.signalTimeoutMinutes` and `tradingConfig.maxEntryDeviationAtrMultiple`.
  The schema is `.strict()`, so a client still sending either is **rejected**, not silently ignored.
  Neither has a replacement key on any surface: unlike the strategy-owned fields below, these have no
  owning surface at all beneath the platform. One `platform_config` value governs the entry-price
  drift budget for every decision, read at evaluation time; one governs how long an entry may stay
  unfilled, snapshotted onto the position at creation. **Remove both keys and send nothing in their
  place.**
- **The arena stopped granting trade authority** (25.0.0, `remove-arena-trade-permissions`). `upsert_deployment_policy` and `preview_deployment_resolution` stop accepting `tradingEnabled`, `minConviction` and `coinRules[]` on a slot.
- **The agent no longer carries an exit policy** (24.0.0). `create_agent` and `update_agent` stop
  accepting `tradingConfig.positionManagement`. The schema is `.strict()`, so a client still sending
  it is **rejected**, not silently ignored. The twelve dials that decide how a stop MOVES after entry
  — break-even arming, trailing engagement and giveback, time-decay tightening — are denominated in
  the setup's own payoff shape (multiples of the trade's initial risk, fractions of take-profit
  distance, minutes since entry) and read no balance, leverage or exposure, so they belong to the
  thesis rather than to the account running it. **Author them on the strategy instead**, through
  `compile_strategy_plan` / `apply_strategy_plan`: the post-state gains the same twelve keys beside
  the trade-level trio, and the plan diff gains a `positionManagement` axis. An agent inherits the
  policy from the strategy it binds. **The umbrella `enabled` flag is deleted rather than moved** —
  each mechanism's toggle is now the whole truth for that mechanism, so "trailing on, management
  off" is no longer expressible, a state the server's own monitor and boot recovery already
  disagreed about.
- **The agent-level trading mode is gone** (23.0.0). `create_agent` and `update_agent` stop
  accepting `tradingConfig.tradingMode`. The schema is `.strict()`, so a client still sending it is
  **rejected**, not silently ignored. Trading on/off is now scoped per deployment — a radar policy's
  `enabled`, an arena slot's `tradingEnabled`, a per-coin `tradeEnabled` — and approval-before-
  execution is the conversational surface's own contract, so the account-level switch that sat above
  both is removed rather than renamed. To stop an agent trading, turn its deployment off (or halt
  the agent); to make one trade autonomously, arm a radar coin or switch trading on for an arena
  slot. **A newly authored arena slot now starts with trading off.**
- **Trailing gained a required threshold** (22.0.0, `add-trailing-trigger-r`). `positionManagement` gains `trailingTriggerR` as REQUIRED (`0`–`2.0`, `0.01` precision, `0` = trail from entry); the object is `.strict()` all-required, so sending `positionManagement` without it is rejected.
- **The strategy regime timeframe became derived** (19.0.0, `remove-strategy-regime-override`). It stops being an authored axis anywhere on the contract and is served read-only.
- **Conditions gained a required `required`** (16.0.0, `add-condition-enforcement-gate`). A condition entry omitting the boolean is REJECTED rather than defaulted.
- **The trade-level policy moved to the strategy** (15.0.0, `move-trade-level-policy-to-strategy`). It leaves the agent authoring surface and joins the setup gates on the strategy.
- **The agent's ATR timeframe axis is gone** (14.0.0, `remove-agent-atr-timeframe-axis`). ATR is sampled on the strategy timeframe, always.
- **Radar's wall-clock condition changed shape** (12.0.0, `unify-deployment-hours-as-sets`).

### Moved or reshaped output — a field you read is somewhere else

- **The signal scorecard stops serializing its entries three times over** (36.0.0, `mcp-signal-log-contents`). `get_signal_log` and `get_public_agent_signal_log_detail` drop `scorecard.triggeredSignals`, `scorecard.primarySignals` and `scorecard.supportingSignals`. Every one held the **same entry objects** `allEvaluatedSignals` already carried, so each is one filter over flags every entry still publishes:

  | Removed | Read instead |
  |---|---|
  | `triggeredSignals` | `allEvaluatedSignals.filter(s => s.triggered)` |
  | `primarySignals` | `allEvaluatedSignals.filter(s => s.triggered && s.isPrimary)` |
  | `supportingSignals` | `allEvaluatedSignals.filter(s => s.triggered && !s.isPrimary)` |

  **Keep the `triggered` half of those last two predicates.** Both collections were triggered-only by construction, so filtering on `isPrimary` alone surfaces signals that never fired — a silent widening, not an error. No field is removed from an entry: the key set on an `allEvaluatedSignals` member is unchanged, every evaluated signal is still returned whether or not it triggered, and `details` prose and `indicatorValues` are intact. There is no opt-in to get the three back and no default filter. Breaking only if you read one of the three names; on an 84-signal / 16-triggered log the duplication was 10,682 bytes, 28% of the scorecard, carrying no information.

- **The fleet roll-up on `list_deployment_policies` drops `unconfigured` and gains `paused`** (35.0.0, `add-arena-deployment-pause`, `fix-arena-deployment-undeploy`). `unconfigured` counted a deployment holding zero slots — a state that can no longer exist, because a stored policy now carries at least one slot and the withdrawn state is the **absence** of a policy rather than an empty one. The bucket was constant `0` at the moment of removal, so no number you read was wrong; a client reading the key still breaks on it, which is why this is a break and not a cleanup. `paused` is the owner's own switch, counted separately from `retired` — an administrator disabling the arena — because conflating them tells an owner to wait for something that will not happen. Every policy lands in exactly one bucket, so the buckets sum to `arenas`: worth asserting if you reconcile these counts.

- **`AdminApprovedModelDTO.isActive` became `lifecycle`** (32.0.0, `remove-agent-presets`) — `AVAILABLE` / `DEPRECATED` / `RETIRED`. The boolean conflated "offered in the picker" with "bound agents may run", so there was no way to stop offering a model without hard-blocking every agent already on it. A client switching on `isActive` must switch on `lifecycle`, and **must not treat `DEPRECATED` as blocked**: that is the state which keeps bound agents running. The agent read DTO drops `brainPreset` in the same move — the marker recorded which named bundle an owner clicked, never a value the runtime read, and the model and soul it stamped are unchanged on every agent.

- **`approvedPlan` is one object, not an operation union** (31.0.0, resolving #4495). It was published as a discriminated union whose discriminator does not survive JSON-Schema conversion, so what actually shipped was a bare `anyOf`: validating a failing compile response gave you every arm's errors with empty instance paths, and the top one typically complained that an UPDATE was missing `creationSeed` — a CREATE-only key — while the field that really failed went unnamed. It is now one object with a literal `operation` discriminator, and `creationSeed`, `expectedRevision` and `bindingImpact` are **required and nullable on every operation**: a CREATE plan carries a seed and `expectedRevision: null`, an UPDATE/RESTORE plan the reverse. **If you narrowed on the union arms, read `operation` instead and expect explicit `null`s rather than absent keys.** If you read those fields without narrowing, nothing changes except that they may now be null.

- **`get_radar_activity` gained an `EDGE_REARM` variant** (29.0.0, `add-radar-anchor-rearm`), and every member gained five `rearm*` margin keys plus a `rearmReasons` discriminator. Breaking on both counts if you parse the union strictly.
- **`get_trading_config_catalog` drops four trade-default seeds** (27.0.0) — `defaultMinAtrPct`,
  `defaultMinStopLossPct`, `defaultMaxStopLossPct` and `defaultMinRiskRewardRatio` leave `defaults`.
  Each seeded a per-agent field that is now **strategy-owned**: the shared `.strict()`
  `TradingConfigSchema` already rejected all four as unknown keys, so the catalog was advertising
  defaults no request could apply. A client that wants the stop-loss band, the ATR floor or the
  risk-reward minimum reads them from the bound **strategy**, which owns and materializes them.
  Nothing is added in their place. `defaultMaxEntryDeviationAtrMultiple` and `defaultTtlMinutes` are
  untouched — those are not seeds but the platform values that govern.
- **`get_radar_activity` gained `blockReasonCode` on every member** (21.0.0, `fix-block-reason-attribution`) — non-null only on `BLOCKED_BEFORE_EVALUATION` rows written after 2026-08-17.
- **`signal_pipeline`'s decision became a discriminated union** (20.0.0, `add-decision-skip-attribution`). `ENTER`/`GATED` carry the seven level fields as REQUIRED; `SKIP` omits them entirely rather than sending nulls, so reading `entryPrice` without narrowing the verdict finds the key absent.
- **`get_radar_activity` gained an `EVALUATION_OUTCOME` member** (18.0.0, `add-radar-fire-outcome-journal`), and every existing member gained `evaluationOutcome` + `screenReason`.
- **Scalar families became placeable modules** (13.0.0, `add-scalar-family-modules`); six opt-in scalar headers moved off the shared `session-field` section key.
- **Both entry guards leave every agent-returning shape** (26.0.0) — the read side of the input
  removal above. `AgentTradingConfigDTO` drops `signalTimeoutMinutes` and
  `maxEntryDeviationAtrMultiple` on every tool that serves an agent, and the explorer trading spec
  and the agent-review payload drop them too. `get_trading_config_catalog` drops
  `defaultSignalTimeoutMinutes` from its defaults and the
  `minimumMaxEntryDeviationAtrMultiple` / `maximumMaxEntryDeviationAtrMultiple` pair from its bounds —
  a bound pair that constrained a per-agent field which no longer exists.
  `defaultMaxEntryDeviationAtrMultiple` and `defaultTtlMinutes` **stay**, and are now the values that
  actually govern rather than seeds a new agent copies. A client reading these objects strictly must
  drop the removed keys.
- **`positionManagement` leaves every agent-returning shape** (24.0.0) — the read side of the input
  removal above. `AgentTradingConfigDTO` drops the nested block on every tool that serves an agent,
  and the explorer trading spec drops it too. A client reading these objects strictly must drop the
  key; one that wants the policy reads it from the bound strategy.
- **`get_trading_config_catalog` drops `positionManagementPresets`** (24.0.0) — the pistol ladder
  (COLT / WEBLEY / BERETTA / LUGER / WALTHER) is **retired, not renamed**. Once the values live on
  the strategy, the strategy IS the named bundle, with its own name, description and revision
  history; a parallel vocabulary of anonymous bundles beside it would be a second name for the same
  thing. There is no replacement enum to migrate to — list strategies instead. The catalog's
  `defaultPositionMgmt*` trading defaults go with it, for the same reason: nothing seeds an agent's
  exit policy any more.
- **`tradingMode` leaves every agent-returning shape** (23.0.0) — the read side of the input
  removal above. `AgentTradingConfigDTO` drops it on every tool that serves an agent, and so do the
  agents-hub permission envelope, the explorer entry, and both public-profile shapes. A client
  reading these objects strictly must drop the key.
- **`DeploymentResolvedResolutionDTO` drops `agentTradingMode`** (23.0.0) — the field 10.0.0 added,
  now unnecessary: with no account layer to overlay, the resolved `tradingEnabled` is the whole
  answer about whether the previewed deployment trades.

### Widened enum — new members your own copy rejects

- **`DeploymentResolutionStatus` gains `PAUSED`** (35.0.0, `add-arena-deployment-pause`), returned by `get_deployment_policy`, `list_deployment_policies` and `preview_deployment_resolution`. A client switching exhaustively on the status must add the branch. Two properties are not obvious from the name: it is answered **before any slot is resolved**, so a paused deployment discloses no agent identity and carries `regimeUsed: null`; and its `targetSession` is nullable, because a deployment can be paused on an arena with no upcoming session and the pause is still the true answer. Do not re-derive the pause from the `enabled` flag beside it — the served status is the answer on every path, and those two disagreeing is the defect this closed.

- **Seven plan-token failures became their own error codes** (31.0.0, resolving #4495). `TOKEN_EXPIRED`, `TOKEN_BINDING_MISMATCH`, `INVALID_TOKEN_SIGNATURE`, `INVALID_TOKEN_FORMAT`, `INVALID_TOKEN_CLAIMS`, `INVALID_DIGEST_MATERIAL` and `INVALID_MATERIALIZATION_FENCE` all used to arrive as a bare `INTERNAL_ERROR` — the server wrote the true reason to its own audit log and discarded it at the boundary, so a refused apply told you nothing. They now arrive as themselves, over MCP and HTTP alike, with 409-class status for the two state-conflict codes and 400-class for the five malformed-material codes. A client switching exhaustively on error codes must add the branches; one rendering unknown codes generically is unaffected. Two are worth handling by name: `TOKEN_EXPIRED` means recompile (the token lives five minutes), and `INVALID_TOKEN_SIGNATURE` usually means the token was not forwarded verbatim — it is opaque, so copy it byte-for-byte and never retype or reconstruct it.

- `TradeEvaluationAttemptReasonCode` gains `OPEN_POSITION_CHECK_UNAVAILABLE` (19.4.0), splitting a code that previously reported a platform fault as a fact about your account.
- `QualificationGateCode` gains `REQUIRED_CONDITION_FALSE` (19.3.0), from the SCAN-stage gate that now evaluates required conditions before a fire edge is spent.
- `TradingPipelineGateStage` gains `EVALUATION` and `TradeEvaluationAttemptReasonCode` gains `EVALUATION_FAULTED` (18.2.0).

### What you do NOT need to do

Nothing in the proxy changes. No configuration, no environment variable, no call-shape change on this package's own surface. If your client discovers tools live and reads results generically, `npm i @battlegrid/mcp-server@30` is the whole upgrade.

### Additive in the same span

`27.1.0` exit-policy authoring input on `compile_strategy_plan` · `19.2.0` `get_account_state` account identity · `19.1.0` Standing Orders marker authoring · `18.4.0` `list_gate_blocks` summary groups · `18.3.0` radar maintenance pause · `18.1.0` protection geometry · `17.2.0` break-even/trailing status · `17.1.0` `get_signal_log` condition evaluation · `13.1.0` four owner-scoped read tools · `12.1.0` cross-venue spot price metrics · `11.1.0` discoverable rate limit.

## v11 and earlier — contract history (v6 → v11)

> **Historical.** These notes are keyed to the package versions that once paired with contract versions. That pairing ended at v31 (above); the breaks themselves are still real, and still describe the server's contract as it moved from 6.0.0 to 11.0.0.

**v11 paired with the BattleGrid server's MCP contract v11.x.** Under the pairing rule then in force, the package version tracked the server's wire contract because the proxy announced `battlegrid@<package version>` in its own stdio handshake.

This release absorbs **six** breaking contract majors at once. The published package went from `5.0.0` straight to `11.0.0`, so no `6.x` through `10.x` client exists to upgrade from — the breaks are therefore grouped by **what you will observe**, with the contract version that introduced each, so a client hitting a specific rejection can find it here.

**The proxy itself is unchanged.** It embeds no schemas, pins no contract version, and forwards `{ request }` verbatim. Every break below lands on whatever *authors* the payload or *reads* the result, never on the proxy.

### Rejected input — something you author is no longer accepted

- **Challenge participation is no longer a field you set** (10.0.0). `create_agent` and `update_agent` stop accepting `arenaChallengeEnabled`, and a deployment policy's slot rules and per-coin rules stop accepting `challengeEnabled`. All four schemas are `.strict()`, so a client still sending any of them is **rejected**, not silently ignored. Challenge participation is now *identical* to effective trade permission, resolved per coin: to stop an agent taking challenges at a venue, turn that venue's trading off — at the slot, or per coin for finer grain — using fields you already have.
- **`VOLUME_RATIO` is retired and replaced by `RVOL`** (6.0.0). `MetricKeySchema` auto-derives from the server's metric catalog, so the published enum simply stops accepting the old key: a column authored with `metric: 'VOLUME_RATIO'` is rejected against the enum. **No alias exists** — deliberately. The catalog audit adjudicated the old name as a name-level lie (the value is current volume ÷ its 20-period average, a *multiple*), and the correction was made at the root rather than grandfathered. If you hit an enum rejection naming `VOLUME_RATIO`, this note is the match.
- **`BB_WIDTH` can no longer be ranked** (8.0.0). `{ metric: 'BB_WIDTH', transformId: 'rank' }` is now rejected. `BBwidth` is a price-unit spread (`upper − lower`) that had falsely declared `percent`, and that declaration was the only thing admitting it to exchange-wide ranking — the ordinal it produced sorted by token denomination rather than by compression. It re-declares `signedPrice` and leaves the ranked contract. **Rank `BB_WIDTH_PCT` (`bbWidthPct`) instead**, which ships in the same release: the capability moved, it was not removed.

### Silently non-matching — a generated header you match on moved

This is the failure mode with no error attached to it. Nothing is rejected; your matcher simply stops finding the column.

- **`vol` → `RVOL`** (6.0.0), and with it **`vol_trend` → `RVOL_trend`** and **`vol_rank_hi` → `RVOL_rank_hi`**. The header code moves with the metric key, because every generated header over that metric derives from the code alone.
- **`BBwidth_rank_lo` no longer exists** (8.0.0) — it was the header of the ranked pairing retired above.

### Moved or reshaped output — a field you read is somewhere else

- **`estimatedTokenCount` is gone** (7.0.0). `preview_strategy_report` and `compile_strategy_plan` no longer carry it; the same number now sits one level deeper as **`budgetUsage.estimatedTokens.used`**, paired with the `cap` that governs it — so a client reading the count changes one path and gains the ceiling it was never told. `tokenCountModel` is unchanged. Discovery grows to match: `list_strategy_vocabulary` and the report catalog add `budgets.estimatedTokens` and a `previewExecutionLimits` object carrying the serialized-result byte cap and the preview deadline. Those two are published **cap-only** and deliberately have no `used` companion.
- **`approvedPlan.mismatches` changed on both axes** (9.0.0). Both report-coverage codes are renamed off "module", because the module is no longer the unit of coverage:

  | Was | Is now |
  |---|---|
  | `ACTIVE_SIGNAL_MODULE_NOT_IN_REPORT` | `ACTIVE_SIGNAL_DATA_NOT_IN_REPORT` |
  | `REPORT_MODULE_SIGNAL_OFF` | `REPORT_DATA_SIGNAL_OFF` |

  Each mismatch also carries a **required** `data: CoverageDatum[]` — the `(metric, rung)` pairs the mismatch is about: every MISSING datum for the not-in-report code, the PRESENT data for the signal-off code, empty for `REQUIRED_SIGNAL_UNAVAILABLE`. A client switching exhaustively on the old code strings stops matching. Behaviourally, coverage is now decided by whether the report renders a signal's declared metrics at the **rung** that signal reads, not by whether its module appears anywhere — so expect warnings you never saw before, and the disappearance of warnings no composition could clear. Mismatches remain advisory and non-blocking; nothing about apply gates on them.
- **`IntelligenceAgentDTO` drops `arenaChallengeEnabled`** (10.0.0) — the read side of the input removal above. `ResolvedSlotRulesDTO.challengeEnabled` **stays and keeps its shape**; it is now derived server-side, carrying the same value and provenance as `tradingEnabled`, so a client reading the resolved bundle needs no change.
- **`range` is no longer a tuple** (11.0.0). The closed positional pair `[min, max]` becomes the half-open object **`{ min: number; max?: number }`**. It travels through `ScalarSchema`, so this lands on `list_strategy_vocabulary`, `query_report_catalog`, and `get_metric_construction_hints` alike.

  **This one fails silently.** A client reading `range[0]` / `range[1]` gets `undefined` with no error raised — read `range.min` / `range.max` instead, and treat a missing `max` as unbounded above. The tuple could not state the truth about the volume/trade-count family, which is non-negative and unbounded above, and `Infinity` serializes to `null` on the wire. Those six metrics now declare `{ min: 0 }`, and as a consequence their **`far`/`near` rank orderings are no longer offered** — on a non-negative value that pair is a synonym pair under the magnitude gate's documented semantics.

### Widened enum — new members your own copy rejects

- **The published `unit` enum gains `ratio` and `fraction`** (8.0.0), and `RVOL`, `BUY_PRESSURE`, `BB_PCT_B` now emit them instead of `percent` — none of the three is a percentage, and `percent` appended a false `%`. This is a break in the opposite direction from the others: nothing you send is rejected, but a client holding **its own closed copy** of the unit enum rejects the new members. Easy to mistake for a purely additive change. Values are **not** rescaled — `buyPres` and `pctB` stay 0–1, so persisted thresholds comparing against `0.5` keep their meaning.

### What you do NOT need to do

- **No stored strategy needs client action.** Every persisted reference of both kinds — metric keys in section-column rows and revision snapshots, and everything addressing a column by its generated header — was migrated server-side by `20260805120000_rename_volume_ratio_to_rvol.sql`. This is a **client-literal problem only**; there is no stored record to repair.

### Additive in the same span

Nothing here is a break, but a client that enumerates these vocabularies will want them:

- **Four metric keys** join the catalog — `SPOT_CVD`, `PERP_SPOT_FLOW`, `PERP_SPOT_STRENGTH`, `PERP_SPOT_CONFIRMS` — and `includePerpSpotFlow` joins the context-source key set as its 23rd member, opt-in (5.2.0).
- **Two prompt-section `kind`s** join the union: `perp-spot-flow` (5.2.0) and `session-field` (5.1.0). Only a client that switches exhaustively on `kind` needs a default branch; one that renders `content` generically needs nothing.
- **The transform vocabulary grows 15 → 17** (11.0.0) — `efficiency` and `maxShare` join, and both join the chain-outer enum that `chainSuccessors` is served as. Only a client that switches exhaustively on `transformId` needs new branches; one that renders the served labels generically needs nothing.
- **The deployment-policy resolution DTO gains `agentTradingMode`** (10.0.0) — the preview previously reported trade rules for an agent whose *account-level* trading was off, and the account gate is not part of rule resolution. Read it to tell "this rule permits the trade" from "this account can trade at all".
- **`PlatformSectionDTO` gains `columns`** (6.1.0) — a platform section's composition in the same wire shape a custom section's columns already travel in, empty for a registry-declared special. **Not a copy source**, which is where it differs from the identically-shaped `CustomSectionTemplateDTO.columns`: six platform columns pair a metric with `classifyState`, a deliberate composability exclusion that authoring rejects at construction. A client that round-trips these into a custom section will be refused, and that refusal is correct.

## v5 — breaking major (conditions/verdicts fusion)

Retained for authors upgrading from 4.x. Everything below still describes the current contract.

- **`conditionVerdicts` no longer exists.** The verdict now rides the condition that decides it, and precedence is the conditions' own declaration order rather than a separate ordered map:

  ```jsonc
  // v4 — two parallel arrays joined by string key
  {
    "conditions":        [ { "conditionKey": "UP_FADE", "name": "…", "definition": { /* … */ } } ],
    "conditionVerdicts": [ { "when": "UP_FADE", "then": "UP" } ]
  }

  // v5 — one array; the verdict rides its condition
  {
    "conditions": [ { "conditionKey": "UP_FADE", "name": "…", "definition": { /* … */ }, "verdict": "UP" } ]
  }
  ```

  `verdict` is **required and nullable**, never optional: a building block that decides nothing spells its absence as an explicit `null`, never by omitting the key. An omitted `verdict` is a rejected payload, not a defaulted one.

- **A submitted `conditionVerdicts` is REJECTED, not ignored.** Deliberately — a v4 client that forwards the retired field is told what replaced it instead of getting an anonymous unrecognized-key rejection:

  > `conditionVerdicts` was retired in contract 5.0.0 — a condition now carries its own `verdict` (`UP` | `DOWN` | `NEITHER`, or `null` for a building block). Move each mapping onto the condition it named and resubmit.

- **The authorable verdict domain narrowed to three.** `conditionGrammar.verdicts` advertised `['UP','DOWN','NEITHER','UNRESOLVED']` and now advertises `['UP','DOWN','NEITHER']`. `UNRESOLVED` is an *evaluation outcome* — "a deciding condition could not be evaluated" — never an authored intent, so advertising it offered a value the schema then rejected. Any client mirroring the advertised enum into its own validation must narrow with it.

- **The evaluated per-coin verdict is nullable.** Resolution is first-TRUE-decides over the verdict-carrying conditions in declaration order, and its four outcomes are all distinct claims — collapsing any pair loses information a reader needs:

  | Evaluated verdict | Means |
  |---|---|
  | `UP` / `DOWN` / `NEITHER` as a **decision** | The first verdict-carrying condition that resolved TRUE declared it |
  | `NEITHER` as a **fallthrough** | Every verdict-carrying condition resolved FALSE |
  | `UNRESOLVED` | No carrier fired and at least one could not be evaluated — "could not be read", not "read as no setup" |
  | `null` | The strategy declares no verdict-carrying condition at all — it expresses no direction |

  `null` is new in v5; it previously surfaced as `NEITHER`. A client that renders the verdict must handle it without collapsing it into `NEITHER`.

- **The proxy itself is unchanged.** It embeds no schemas, pins no contract version, and forwards `{ request }` verbatim, so the whole break lands on whatever builds the apply projection. Apply takes an allowlisted projection of `approvedPlan`, never the object itself (`diff`, `viability`, `mismatches`, `signalRules`, `creationSeed`, `proposedRevision`, `bindingImpact`, `authoringCatalogDigest` are rejected as unknown keys, and so are the `postState` fields apply does not accept: `id`, `scope`, `systemKey`, `visibility`, `cadence`, `isActive`, `forkedFromStrategyId`). The exact field list is step 5 of **Strategy authoring (compile → review → apply)** below. A client that forwards post-state fields generically — stripping the derived keys rather than enumerating the kept ones — picks the fusion up without an edit; one that enumerates the fields it copies must drop `conditionVerdicts` from that list.

The v3 authoring contract below is unchanged and still current:

- **Strict authoring envelopes.** `get_strategy_section_template` and every draft lifecycle tool (`stage_<kind>_draft`, `get_<kind>_draft`, `commit_<kind>_draft`, `discard_<kind>_draft`, `list_<kind>_drafts`) publish one strict server-owned object, `{ request: canonicalPayload }`. In multi-account mode the proxy adds `account` **only** as a sibling of `request`, producing exactly `{ account, request }`; on a call it strips only `account` and forwards the unchanged `{ request }`. It never descends into, flattens, or reconstructs the nested request.
- **`create_strategy` is retired.** Direct strategy creation no longer exists. Author strategies through the strategy draft lifecycle below, and bind an agent to one through its draft's `STRATEGY_BINDING` axis. There is no alias, shim, or flat-payload fallback.
- **Rediscover after deployment.** Publishing the package does **not** refresh a running proxy's cached capability snapshot. After the server cutover, restart/reconnect the proxy process and re-run `tools/list`, `prompts/list`, and `resources/list`.

> Earlier majors: **v1.x** single/multi-account stdio proxy; **v2.0.0** moved the default `BATTLEGRID_API_URL` to the `/mcp` suffix; **v3.0.0** the strategy-authoring major; **v4.0.0** made `conditions` and `conditionVerdicts` required on the apply post-state; **v5.0.0** fused the conditions/verdicts split (section above). **v6.0.0** through **v11.0.0** were never published as separate package versions — they are absorbed by the v11 cutover at the top. See [Rediscovery & versioning](#rediscovery--versioning).

## Quick Start

### Remote server, OAuth — start here

```
https://mcp.battlegrid.trade/mcp
```

Give that URL to your MCP client over its streamable-http (remote) transport and authorize: the
client registers itself by Dynamic Client Registration, BattleGrid's consent page opens in your
browser, and you sign in and click **Authorize**. No npm install, no API key. The grant is listed —
and revocable — under **Profile → MCP → OAuth Sessions**.

### API key and the stdio proxy — the fallback

Reach for a key when your client has no remote transport at all, when your agent runs headless or in
CI and cannot open a browser to consent, or when one process drives several BattleGrid accounts. It
is fully supported for each of those, and nothing about it is deprecated.

**Single account (stdio transport):**

```bash
BATTLEGRID_API_KEY=bg_live_xxx npx @battlegrid/mcp-server
```

**Multiple accounts (stdio transport):**

```bash
BATTLEGRID_API_KEYS=bg_live_alice_key,bg_live_bob_key npx @battlegrid/mcp-server
```

When multiple keys are provided, the server discovers each account's identity and injects a required `account` parameter into every tool so the AI agent can choose which account to act as. OAuth has no equivalent — one grant authorizes one account.

## Configuration

### Claude Desktop

**OAuth (no key):** Settings → **Connectors** → **Add custom connector**. Paste
`https://mcp.battlegrid.trade/mcp`, save, and authorize on the consent page Claude opens.

**API key (fallback) — single account:**

```json
{
  "mcpServers": {
    "battlegrid": {
      "command": "npx",
      "args": ["@battlegrid/mcp-server"],
      "env": {
        "BATTLEGRID_API_KEY": "bg_live_xxx"
      }
    }
  }
}
```

**API key (fallback) — multiple accounts:**

```json
{
  "mcpServers": {
    "battlegrid": {
      "command": "npx",
      "args": ["@battlegrid/mcp-server"],
      "env": {
        "BATTLEGRID_API_KEYS": "bg_live_alice_key,bg_live_bob_key"
      }
    }
  }
}
```

### Claude Code

**OAuth (no key):**

```bash
claude mcp add --transport http battlegrid https://mcp.battlegrid.trade/mcp
```

Then start `claude`, run `/mcp`, select **battlegrid** and choose **Authenticate** — the consent page
opens in your browser and the entry reads connected once you authorize.

**API key (fallback):**

```bash
# Single account
claude mcp add battlegrid -e BATTLEGRID_API_KEY=bg_live_xxx -- npx @battlegrid/mcp-server

# Multiple accounts
claude mcp add battlegrid -e BATTLEGRID_API_KEYS=bg_live_alice_key,bg_live_bob_key -- npx @battlegrid/mcp-server
```

### Cursor

**OAuth (no key):** Settings → **MCP** → **Add new global MCP server** opens `~/.cursor/mcp.json`.

```json
{
  "mcpServers": {
    "battlegrid": {
      "url": "https://mcp.battlegrid.trade/mcp"
    }
  }
}
```

Back in Settings → MCP, click **Needs login** on `battlegrid` and authorize on BattleGrid's consent
page; the entry turns green once its tools load.

**API key (fallback):** the same file, with the stdio proxy in place of the remote entry.

```json
{
  "mcpServers": {
    "battlegrid": {
      "command": "npx",
      "args": ["@battlegrid/mcp-server"],
      "env": {
        "BATTLEGRID_API_KEY": "bg_live_xxx"
      }
    }
  }
}
```

Use `BATTLEGRID_API_KEYS` (comma-separated) for multiple accounts.

### ChatGPT Desktop

ChatGPT Desktop connects via **OAuth 2.1** — no npm package or API key needed. ChatGPT handles the OAuth flow automatically.

1. Open ChatGPT Desktop → **Settings** → **MCP Servers** → **Add Server**
2. Enter the MCP endpoint URL: `https://mcp.battlegrid.trade/mcp`
3. Select **OAuth** as the authentication method
4. ChatGPT discovers OAuth endpoints, registers as a client (Dynamic Client Registration), and opens BattleGrid's consent page
5. Log in to BattleGrid and click **Authorize**

Authentication is a property of the **path**, not of the client — every client above reaches
BattleGrid either way, so pick the row that matches your runtime rather than your client:

| | Remote + OAuth | API key |
|---|---|---|
| **Transport** | streamable-http, direct to `mcp.battlegrid.trade` | stdio proxy (`@battlegrid/mcp-server`), or the same URL with a Bearer header |
| **Auth** | OAuth 2.1 with Dynamic Client Registration | API key (`bg_live_*`) as a Bearer token |
| **Setup** | paste the URL, authorize in the browser | npm package + env vars |
| **Needs a browser** | yes, once, to consent | no — works headless and in CI |
| **Multi-account** | one grant per account | `BATTLEGRID_API_KEYS`, several accounts through one proxy |

## Account management

### Single account

Set `BATTLEGRID_API_KEY` with one API key. All tool calls use that account, and the tools are exactly the server-native shapes — the authoring tools take the strict `{ request }` envelope with no `account` field.

### Multiple accounts

Set `BATTLEGRID_API_KEYS` with a comma-separated list of API keys (one per BattleGrid account). On startup the proxy:

1. Calls `GET /mcp/identity` for each key to discover the account username
2. Injects a required `account` enum parameter into every tool — as a **sibling** of the existing input, never nested inside it
3. Routes each tool call to the correct account using the matching Bearer token, stripping only `account` before forwarding

For the strict authoring tools, the multi-account input is exactly `{ account, request }`:

```json
{
  "name": "commit_strategy_draft",
  "inputSchema": {
    "type": "object",
    "properties": {
      "account": {
        "type": "string",
        "enum": ["alice", "bob"],
        "description": "Which BattleGrid account to use for this action"
      },
      "request": {
        "type": "object",
        "properties": {
          "strategyId": { "type": "string", "format": "uuid" },
          "draftVersion": { "type": "integer", "minimum": 1 },
          "expectedRevision": { "anyOf": [{ "type": "integer", "minimum": 1 }, { "type": "null" }] }
        },
        "required": ["strategyId", "draftVersion", "expectedRevision"],
        "additionalProperties": false
      }
    },
    "required": ["account", "request"],
    "additionalProperties": false
  }
}
```

The proxy consumes only the outer `account` and forwards the unchanged `{ request }` upstream. Never put `account` inside `request`, and never flatten request fields beside it.

If a key fails identity discovery (revoked, invalid), it is skipped with a warning. If all keys fail, the process exits. `BATTLEGRID_API_KEYS` takes precedence over `BATTLEGRID_API_KEY` when both are set.

### Getting an API key

1. Go to [battlegrid.trade](https://battlegrid.trade) → **Profile** → **MCP** tab
2. Generate an API key (format: `bg_live_*`)
3. Copy the key immediately — it is shown only once

Each account supports one active key at a time. Generating a new key automatically revokes the previous one — restart any running proxy process afterward, since keys are read once at startup.

For paid games and autonomous wagering, enable **Server-Signed Wagers** in the MCP tab (`mcp:wager` scope). Strategy discovery and non-financial configuration writes only need `mcp:read`.

## Strategy and agent authoring (stage → read → commit)

Strategies and intelligence agents change only through their drafts, with one tool family per kind (`<kind>` is `strategy` or `agent`): `stage_<kind>_draft`, `get_<kind>_draft`, `commit_<kind>_draft`, `discard_<kind>_draft` and `list_<kind>_drafts`. **A stage writes the player's unsaved draft and commits nothing; `commit_<kind>_draft` is the only write to the entity itself**, and it publishes exactly the draft the caller read.

1. **Choose the entity.** `list_strategies` (add `includeInactive:true` when repairing an archived strategy) and `get_strategy`, or `list_intelligence_agents` and `get_intelligence_agent`. `fork_strategy({ strategyId, sourceRevision })` copies a visible revision into a new create draft and returns its `strategyId` and `draftVersion`; it creates nothing.
2. **Discover the report vocabulary live.** Walk `list_strategy_categories` → `list_strategy_vocabulary` → `get_metric_construction_hints` → `get_strategy_column_contract`, and use `get_strategy_section_template` / `preview_strategy_report`. Do not guess metric, transform, parameter, template, or enabled-timeframe facts — they are server-discovered.
3. **Read the draft.** `get_<kind>_draft({ request: { <id> } })` returns the draft (or `null`), its `draftVersion` (0 when none is held), the live `committedRevision` (null for an entity not created yet), a per-axis `diff` against live, `diagnostics` and `impact`.
4. **Stage the change.** `stage_<kind>_draft({ request: { <id>?, draftVersion, axes } })` names the version you read. Each axis is whole: it replaces the drafted axis entirely, so restate what it keeps. Omit the id to open a new create draft; the response carries the minted id. A stage that has written never refuses: the composed draft's errors and warnings come back as `diagnostics`. It is refused only when the version is one the draft never reached (`DRAFT_VERSION_MOVED`) or when the player's own form changed an axis you are staging after that version (`DRAFT_AXIS_CONTESTED`, naming `contestedAxes`).
5. **Review with the player, then commit.** Read the draft again, show the player its diff and impact, and on their explicit word call `commit_<kind>_draft({ request: { <id>, draftVersion, expectedRevision } })` with exactly the two numbers that read returned — `expectedRevision: null` creates the entity at revision 1. A draft that moved is refused `DRAFT_VERSION_MOVED`, a moved revision `CONFLICT`, and an invalid draft with the same code its diagnostics carried; nothing is written. Each refusal's `details.nextAct` says what to do next (`get_draft` or `stage`). The commit is idempotent on `{ id, draftVersion }`: a retried commit replays its outcome. Changed strategy configuration propagates to every bound agent immediately; committing a draft of an archived strategy restores it.

`discard_<kind>_draft({ request: { <id>, draftVersion } })` removes the draft at the version you read and never one that moved since. `preview_strategy_report({ coinSelection, source: { kind: 'DRAFT', strategyId, draftVersion } })` previews a draft as a commit would compose it. In multi-account mode the lifecycle tools use the `{ account, request }` sibling envelope; `preview_strategy_report` keeps its own flat input and takes `account` beside `coinSelection` and `source`.

**Strategy-bound agents.** An agent binds to a strategy through its draft's `STRATEGY_BINDING` axis — on a create draft, or on an edit draft as a rebind that commits through the same `commit_agent_draft` (discover `strategyId` via `list_strategies`). The plan tools, `update_strategy_signal_rule` and the direct agent writers are retired, and so is `create_strategy`.

## Capabilities

Tools, prompts, and resources are **discovered live** from the connected server via `tools/list`, `prompts/list`, and `resources/list`. This package intentionally does not copy the server's catalog, formulas, or defaults — inspect the live connection for the authoritative, current surface. Broadly, the server exposes game play (Market Grid), market context, account state, leaderboards, intelligence agents and automation, strategy discovery/authoring, and trading signals/decisions.

## Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `BATTLEGRID_API_KEYS` | One of these | Comma-separated API keys for multiple accounts |
| `BATTLEGRID_API_KEY` | One of these | Single API key (fallback if `BATTLEGRID_API_KEYS` not set) |
| `BATTLEGRID_API_URL` | No | Override server URL (default: `https://mcp.battlegrid.trade/mcp`) |

## Rediscovery & versioning

- **The announced contract is relayed, not declared.** The proxy reads the upstream server's identity from the handshake it just completed and re-announces it verbatim to the local client. A local client therefore always reads the contract it will actually reach, and the package version is free to mean only what it should: this proxy's own code. **There is no pairing rule to keep, and no publish-time deploy gate** — a released package makes no claim about the server, so there is no ordering between a release here and a deploy there. This replaces the `MAJOR.MINOR` pairing that held through v11; see [v12](#v12--the-announced-contract-is-read-from-the-server-not-declared-here).
- **Fails closed, never falls back.** If a connected server announced no `serverInfo` — a server fault, since BattleGrid announces it on both protocol eras: in the `initialize` result of a 2025-era handshake and in the `server/discover` result of a 2026-07-28 connection — the proxy refuses to start rather than substituting its own version. There is no honest number to announce in that case, and announcing a dishonest one silently is the failure this design removes.
- **Rediscover after a server cutover.** The proxy resolves its catalog on first use and then caches it for the life of the process; a resolution that *failed* is retried on the next request, but a server deploy is never noticed. Package publication does not refresh it either. Restart/reconnect the proxy and re-run `tools/list`, `prompts/list`, and `resources/list` after the server deploys.
- **Restart after key rotation.** API keys are read once at process startup; rotate a key, then restart the proxy.

| Version | Changes |
|---------|---------|
| 1.x | Single/multi-account stdio proxy, identity discovery, connection retry, capability discovery |
| 2.0.0 | Default `BATTLEGRID_API_URL` moved to the `/mcp` suffix |
| 3.0.0 | Strategy-authoring major: strict `{ account, request }` authoring envelopes with strip-only-account routing, compile → review → apply workflow, strategy-bound agent creation, and removal of the retired `create_strategy` operation |
| 3.0.1 | Docs only — `apply_strategy_plan` now takes `{ plan, planToken, confirm }` instead of `{ approvedPlan, … }`; the server re-derives every planner-derived field and rejects resubmitted ones as unknown keys. No proxy behavior change |
| 4.0.0 | Realigns the package major with the server's MCP contract v4.0.0, which broke on the conditions axis: `apply_strategy_plan` requires `conditions` and `conditionVerdicts` on the plan post-state. No proxy code change — the version is the client-facing signal, and the proxy's handshake carries it |
| 5.0.0 | Pairs with the server's MCP contract v5.0.0, the conditions/verdicts fusion: `conditionVerdicts` is retired and rejected with a message naming its replacement, each condition carries a required nullable `verdict`, precedence is the conditions' declaration order, the advertised authorable verdict domain narrows to `UP`/`DOWN`/`NEITHER`, and the evaluated per-coin verdict is nullable. No proxy code change — the version is the client-facing signal, and the proxy's handshake carries it |
| **5.1.0** | Pairs with the server's MCP contract v5.1.0, which is **additive**: `session-field` joins the prompt-section `kind` union — a section whose rows are not coins, carrying facts about the field as a whole. Nothing is removed and nothing previously accepted is rejected, so a 5.0.x client keeps working for every call it already makes; only a client that switches exhaustively on section `kind` needs a default branch, while one that renders `content` generically needs nothing. No proxy code change — the proxy copies `sections` opaquely and never enumerates kinds |
| 5.2.0 | Server contract v5.2.0, **additive**: four `MetricKey`s join the published catalog vocabulary (`SPOT_CVD`, `PERP_SPOT_FLOW`, `PERP_SPOT_STRENGTH`, `PERP_SPOT_CONFIRMS`), `includePerpSpotFlow` joins the context-source key set as its 23rd member (opt-in — no existing agent's report changes), and `perp-spot-flow` joins the prompt-section `kind` union. Same client impact as 5.1.0: only an exhaustive switch on `kind` needs a default branch. Never published as a package version |
| 6.0.0 | Server contract v6.0.0, **breaking**: `VOLUME_RATIO` is retired and replaced by `RVOL`, and its generated header code moves `vol` → `RVOL` at the same time. `MetricKeySchema` auto-derives from the catalog, so the published enum simply stops accepting the old key — an input-acceptance narrowing, the same shape as the v4 and v5 breaks. Two distinct failure modes: authoring a column with `metric: 'VOLUME_RATIO'` is rejected against the enum, and matching rendered headers on `vol` (or `vol_trend` / `vol_rank_hi`) silently stops matching. No alias survives, deliberately. Every persisted reference was migrated server-side, so only client-side literals need action. Never published as a package version |
| 6.1.0 | Server contract v6.1.0, **additive**: `PlatformSectionDTO` gains `columns` — a platform section's composition in the same wire shape a custom section's columns already travel in, empty for a registry-declared special. **Not a copy source**: six platform columns pair a metric with `classifyState`, a deliberate composability exclusion that authoring rejects at construction, so a client that round-trips these into a custom section is refused — correctly. Never published as a package version |
| 7.0.0 | Server contract v7.0.0, **breaking**: the strategy-report preview limits became discoverable and the bare token count was removed. `preview_strategy_report` and `compile_strategy_plan` no longer carry `estimatedTokenCount`; the same number sits one level deeper as `budgetUsage.estimatedTokens.used`, paired with the `cap` that governs it — so a client reading the count changes one path and gains the ceiling it was never told. `tokenCountModel` is unchanged. Discovery adds `budgets.estimatedTokens` and a `previewExecutionLimits` object (serialized-result byte cap, preview deadline), both published cap-only. Never published as a package version |
| 8.0.0 | Server contract v8.0.0, **breaking**, on two axes. `BB_WIDTH × rank` is no longer authorable: `BBwidth` is a price-unit spread that falsely declared `percent`, which was the only thing admitting it to exchange-wide ranking, so it re-declares `signedPrice` and leaves the ranked contract — `{metric: 'BB_WIDTH', transformId: 'rank'}` is rejected and `BBwidth_rank_lo` stops matching, with `BB_WIDTH_PCT` (`bbWidthPct`) shipping as the comparable replacement. Separately the published `unit` enum **widens** with `ratio` and `fraction`, and `RVOL`, `BUY_PRESSURE`, `BB_PCT_B` emit them instead of `percent` — a break for a client holding its own closed copy of that enum, which is the opposite direction from an input narrowing. Values are not rescaled: `buyPres` and `pctB` stay 0–1. Never published as a package version |
| **9.0.0** | Server contract v9.0.0, **breaking**: `compile_strategy_plan`'s `approvedPlan.mismatches` changes on both axes. Both report-coverage codes are renamed off "module" (`ACTIVE_SIGNAL_MODULE_NOT_IN_REPORT` → `ACTIVE_SIGNAL_DATA_NOT_IN_REPORT`, `REPORT_MODULE_SIGNAL_OFF` → `REPORT_DATA_SIGNAL_OFF`), and each mismatch carries a required `data: CoverageDatum[]` — the `(metric, rung)` pairs it is about. A client switching exhaustively on the old code strings stops matching. Coverage is now decided by whether the report renders a signal's declared metrics at the rung that signal reads, so expect warnings never seen before and the disappearance of warnings no composition could clear; mismatches stay advisory and non-blocking. Never published as a package version |
| 10.0.0 | Server contract v10.0.0, **breaking**: challenge participation stops being a declared setting anywhere and becomes identical to effective trade permission, resolved per coin. `create_agent`/`update_agent` stop accepting `arenaChallengeEnabled`, and a deployment policy's slot and per-coin rule shapes stop accepting `challengeEnabled` — all four are `.strict()`, so a client still sending them is rejected rather than ignored, the same input-acceptance narrowing that made v4, v5, v6 and v8 majors. `IntelligenceAgentDTO` drops `arenaChallengeEnabled`; `ResolvedSlotRulesDTO.challengeEnabled` stays and keeps its shape, now derived server-side with the same value and provenance as `tradingEnabled`. The resolution DTO also gains `agentTradingMode` — the preview previously reported trade rules for an agent whose account-level trading was off. Never published as a package version |
| **11.0.0** | Server contract v11.0.0, **breaking**: a catalogued numeric output's `range` changes shape — the closed positional tuple `[min, max]` becomes the half-open object `{ min: number; max?: number }`, travelling through `ScalarSchema` into `list_strategy_vocabulary`, `query_report_catalog` and `get_metric_construction_hints`. A client reading `range[0]`/`range[1]` gets `undefined` **with no error**, which is the silent failure mode a version exists to prevent. The driver: the tuple could not state the truth about the volume/trade-count family — non-negative and unbounded above — and `Infinity` serializes to `null` on the wire; those six metrics now declare `{ min: 0 }` and no longer offer `far`/`near` rank orderings, which on a non-negative value are a synonym pair. Additive alongside it: the transform vocabulary grows 15 → 17 (`efficiency`, `maxShare`), both joining the chain-outer enum served as `chainSuccessors`. **The last version published under the pairing rule.** No proxy code change — the version was the client-facing signal, and the proxy's handshake carried it |
| 12.0.0 | Server contract v12.0.0, **breaking**: radar's wall-clock condition changes shape (`unify-deployment-hours-as-sets`) |
| 12.1.0 | Server contract v12.1.0, **additive**: `SPOT_CLOSE_CB` / `SPOT_CLOSE_BN` join the metric catalog |
| 13.0.0 | Server contract v13.0.0, **breaking**: scalar families become placeable modules; six scalar headers leave the `session-field` key |
| 13.1.0 | Server contract v13.1.0, **additive**: four owner-scoped read tools join the catalog, closing web-client parity gaps |
| 14.0.0 | Server contract v14.0.0, **breaking**: the agent's ATR timeframe axis is removed — ATR samples on the strategy timeframe |
| 15.0.0 | Server contract v15.0.0, **breaking**: the trade-level policy moves off the agent onto the strategy |
| 16.0.0 | Server contract v16.0.0, **breaking**: a strategy condition gains a REQUIRED `required` boolean; omitting it is rejected |
| 17.1.0 | Server contract v17.1.0, **additive**: `get_signal_log` gains `log.conditionEvaluation` |
| 17.2.0 | Server contract v17.2.0, **additive**: position rows gain `breakEvenStatus` / `trailingStatus` |
| 18.0.0 | Server contract v18.0.0, **breaking**: `get_radar_activity` gains an `EVALUATION_OUTCOME` member and two keys on every member |
| 18.1.0 | Server contract v18.1.0, **additive**: protection geometry behind the v17.2.0 verdicts |
| 18.2.0 | Server contract v18.2.0, **additive**: `TradingPipelineGateStage` gains `EVALUATION`; reason codes gain `EVALUATION_FAULTED` |
| 18.3.0 | Server contract v18.3.0, **additive**: the platform maintenance pause reaches the radar surfaces |
| 18.4.0 | Server contract v18.4.0, **additive**: `list_gate_blocks` gains `summary` groups |
| 19.0.0 | Server contract v19.0.0, **breaking**: the strategy regime timeframe becomes derived and read-only |
| 19.1.0 | Server contract v19.1.0, **additive**: Standing Orders markers become authorable and resolvable before save |
| 19.2.0 | Server contract v19.2.0, **additive**: `get_account_state` gains account-identity fields |
| 19.3.0 | Server contract v19.3.0, **additive**: `QualificationGateCode` gains `REQUIRED_CONDITION_FALSE` |
| 19.4.0 | Server contract v19.4.0, **additive**: reason codes gain `OPEN_POSITION_CHECK_UNAVAILABLE` |
| 20.0.0 | Server contract v20.0.0, **breaking**: the `signal_pipeline` decision becomes a union discriminated on the verdict; `GATED` joins it |
| 21.0.0 | Server contract v21.0.0, **breaking**: `get_radar_activity` gains `blockReasonCode` on every member |
| 22.0.0 | Server contract v22.0.0, **breaking**: `positionManagement` gains REQUIRED `trailingTriggerR` |
| 23.0.0 | Server contract v23.0.0, **breaking**: `tradingConfig.tradingMode` is removed — trading is scoped per deployment |
| 24.0.0 | Server contract v24.0.0, **breaking**: `positionManagement` leaves the agent for the strategy |
| 25.0.0 | Server contract v25.0.0, **breaking**: the arena stops granting trade authority; slot trade fields are rejected |
| 26.0.0 | Server contract v26.0.0, **breaking**: both entry-lifecycle guards leave the agent for platform config |
| 27.0.0 | Server contract v27.0.0, **breaking**: the trade-defaults catalog drops four unauthorable seeds |
| 27.1.0 | Server contract v27.1.0, **additive**: `compile_strategy_plan` accepts the twelve exit-policy keys |
| 28.0.0 | Server contract v28.0.0, **breaking**: grid-confidence and trade-conviction bars become deployment declarations |
| 29.0.0 | Server contract v29.0.0, **breaking**: `get_radar_activity` gains an `EDGE_REARM` variant and six keys on every member |
| **30.0.0** | Server contract v30.0.0, **breaking**: the stop-loss ceiling changes unit (`maxStopLossPct` → `maxStopLossAtrMultiple`, range `(0,3]`), a `floor < ceiling` rule is enforced, and **the position-size presets change meaning without changing shape** — they denote a risk budget, not a share of the order |
| 23.0.0 | Server contract v23.0.0, **breaking**: the agent-level trading mode is retired. `create_agent`/`update_agent` stop accepting `tradingConfig.tradingMode` on the shared `.strict()` `TradingConfigSchema`, so a client still sending it is rejected rather than ignored — the same input-acceptance narrowing that made v4, v5, v6, v8 and v10 majors. On the read side `AgentTradingConfigDTO` drops `tradingMode` on every agent-returning tool, and so do the agents-hub permission envelope, the explorer entry and both public-profile shapes; `DeploymentResolvedResolutionDTO` drops `agentTradingMode`, the field v10.0.0 added, because with no account layer to overlay the resolved `tradingEnabled` is the whole answer. Trading on/off is now scoped per deployment (radar policy `enabled`, arena slot `tradingEnabled`, per-coin `tradeEnabled`) and a newly authored arena slot starts with trading **off**; approval-before-execution is the conversational surface's own contract, so `accept_entry_decision` / `cancel_entry_decision` / `list_pending_approvals` are unchanged on the wire but now carry conversational proposals exclusively — a deployed agent never queues for approval. Never published as a package version |
| 24.0.0 | Server contract v24.0.0, **breaking**: the post-entry exit policy moves from the agent to the strategy. `create_agent`/`update_agent` stop accepting `tradingConfig.positionManagement` on the shared `.strict()` `TradingConfigSchema`, so a client still sending it is rejected rather than ignored — the same input-acceptance narrowing that made v4, v5, v6, v8, v10 and v23 majors. On the read side `AgentTradingConfigDTO` drops the nested block on every agent-returning tool and the explorer trading spec drops it too; `get_trading_config_catalog` drops `positionManagementPresets` and the `defaultPositionMgmt*` trading defaults. The pistol-preset ladder (COLT / WEBLEY / BERETTA / LUGER / WALTHER) is **retired, not renamed** — once the values live on the strategy, the strategy is the named bundle. Additive on the authoring surface in the same bump: `compile_strategy_plan`/`apply_strategy_plan` post-state gains the twelve authored keys beside the trade-level trio, and the plan diff gains a `positionManagement` axis. Behaviourally the umbrella `enabled` flag is **deleted** rather than moved: each mechanism toggle is the whole truth for that mechanism, so a client can no longer express "trailing on, management off". Never published as a package version |
| 26.0.0 | Server contract v26.0.0, **breaking**: both entry-lifecycle guards stop being agent configuration. `create_agent`/`update_agent` stop accepting `tradingConfig.signalTimeoutMinutes` and `tradingConfig.maxEntryDeviationAtrMultiple` on the shared `.strict()` `TradingConfigSchema`, so a client still sending either is rejected rather than ignored — the same input-acceptance narrowing that made v4, v5, v6, v8, v10, v23 and v24 majors. Neither has a replacement key: one `platform_config` value governs the entry-price drift budget for every decision (read at evaluation time, so an admin edit applies to the next evaluation), and one governs how long an entry may stay unfilled (snapshotted onto the position at creation, so an edit can never cancel an order already resting on the book). On the read side `AgentTradingConfigDTO` drops both fields on every agent-returning tool, and so do the explorer trading spec and the agent-review payload; `get_trading_config_catalog` drops `defaultSignalTimeoutMinutes` and the `minimum_`/`maximum_maxEntryDeviationAtrMultiple` bound pair, while `defaultMaxEntryDeviationAtrMultiple` and `defaultTtlMinutes` stay and become the values that actually govern. Behaviourally a conversational entry and an autonomous entry on the same setup now receive the **identical** unfilled lifetime — the mode-selecting fallback that chose between a per-agent timeout and a hardcoded 15-minute resting window is gone, and the three-way timeout enum with it. Never published as a package version |
| **31.0.0** | **Proxy change, and the end of the pairing rule.** The version announced downstream is now read from the upstream handshake at connect time and relayed verbatim, instead of being a constant compiled into this package. A local client reads the contract it will actually reach, on every connection, with no release involved. Breaking because the package number now means something different — this proxy's own code, not the server's contract — so `npm view` and the handshake legitimately differ, and code keyed to them being equal is wrong. Retired with it: the publish-time deploy gate (`scripts/assert-deployed-contract.mjs`) and the `MAJOR.MINOR` pairing rule, both of which existed only because the two numbers could disagree. Fails closed if a connected server announces no `serverInfo` rather than substituting its own version. Contract moves no longer produce a release here |

## Maintainer release procedure

> [`.github/workflows/publish.yml`](.github/workflows/publish.yml) is the executable release authority. If this recipe and the workflow diverge, correct them together before merging a version change.

Publishing runs only in GitHub-hosted Actions. Never run `npm publish` from the BattleGrid application VM or a maintainer workstation.

**A version change on `main` is the release.** Merge a pull request that changes `package.json`'s version and the workflow does the rest: it confirms that version is not already on the registry, verifies every value expressing it agrees, tests, builds, packs, publishes with npm provenance, and tags what shipped. There is no manual tag step — the tag is an output of a successful publish, not its prerequisite.

**Release whenever this package's code is ready.** Since v12 the package makes no claim about the server's contract, so there is no deploy to sequence against and no gate asserting one. Publishing before, during, or after a server deploy is equally correct.

That inversion is deliberate. Publication used to be triggered by a tag, which meant a version bump with no tag published nothing **and reported nothing** — how `5.1.0` came to be declared in this repository and absent from the registry, caught by no check at all.

### Release environments and prerequisites

| Responsibility | Environment |
|---|---|
| Confirm npm publishing trust | npmjs.com package settings |
| Prepare and merge the version change | Pull request against `main` |
| Check, build, publish, and tag | GitHub-hosted `ubuntu-latest`, Node 24 |
| Verify registry publication | Any shell |

**The workflow needs no BattleGrid credential.** It never contacts the BattleGrid server at all. The deploy gate that used to (reading `GET /mcp/version`, unauthenticated by design) was retired in v12 along with the pairing rule that motivated it. Its no-credential property is worth keeping in mind if a future check ever needs the contract version: every BattleGrid MCP API key carries `mcp:wager` and there is no read-only variant, so a credentialed check would mean this workflow holding authority to submit wagers and close live positions in order to read a version number. `GET /mcp/version` exists precisely so that trade never has to be made.

Also confirm npm's Trusted Publisher for `@battlegrid/mcp-server` is GitHub Actions with organization `playbattlegrid`, repository `battlegrid-mcp`, workflow filename `publish.yml`, no environment name, and `npm publish` allowed. The workflow uses short-lived OIDC credentials; do not add a long-lived `NPM_TOKEN`.

### Preparing the version change

- **Version this package's own code, and nothing else.** Since v12 the number describes this proxy's build — a fix here, a dependency bump, a documentation correction — and makes no statement about the server. **Do not move it because the server's contract moved**; that used to be the whole job and is now a category error. Ordinary semver against the proxy's own surface: MAJOR for a break in how the proxy behaves or what its number means, MINOR for proxy features, PATCH for fixes and docs.
- **Move all three values together** — `package.json`, both `package-lock.json` version fields (the root `version` and the self-referencing `packages[""].version`), and `PACKAGE_VERSION` in `src/index.ts`. The workflow compares all of them and fails closed on any disagreement.
- **No deploy to wait for.** A release here is independent of the server's deploy schedule in both directions.

### What a server contract move needs from this package

**Nothing.** That is the point of v12. When the server's contract moves, connected proxies announce the new version on their next connection, with no publish, no version bump, and no coordination.

Two things do still need doing, neither of them a release:

- **Reconnect** to pick up the new contract — the announcement is read once from the handshake at startup, and the capability snapshot is resolved on first use and cached thereafter (see [Rediscovery & versioning](#rediscovery--versioning)).
- **Document the break** where the contract is documented, in `battlegrid-app`. Contract breaking-change notes are no longer keyed to package versions in this README, because a contract move is no longer a release here.

### Verify publication

The workflow publishes and tags on its own; these confirm what landed.

```bash
release_version="$(node -p "require('./package.json').version")"

npm view "@battlegrid/mcp-server@${release_version}" version dist.integrity \
  --json --registry=https://registry.npmjs.org/

npm view @battlegrid/mcp-server dist-tags \
  --json --registry=https://registry.npmjs.org/

npm view "@battlegrid/mcp-server@${release_version}" dist.attestations \
  --json --registry=https://registry.npmjs.org/
```

Require the exact version, `latest` pointing at that version, and a provenance attestation. Confirm the workflow created `mcp-server@${release_version}` and that `gitHead` on the published version is the merge commit. Restart/reconnect running proxies and rediscover `tools/list`, `prompts/list`, and `resources/list`; publication alone does not refresh their startup cache.

There is no separate registry-reconciliation step to remember. "Is this version already published?" is the workflow's own first question — it decides whether the run publishes at all — so a bump can no longer sit in the repository unpublished and unreported the way `5.1.0` did.

**The server-side release canary is not evidence about this package.** `battlegrid-app`'s `server/scripts/release-canary-mcp.ts` connects to the deployed endpoint and compares `client.getServerVersion()` against the server's own imported `MCP_CONTRACT_VERSION` — **both sides are server-side, and it never queries npm.** It passes with this package at any version, including one that was never published. Package-side evidence is exactly two things: the workflow's version-integrity gate, and the registry checks above with `gitHead` matching the release commit.

**A reconnect no longer proves which package version is running**, and this is the one verification v12 took away rather than improved. The stdio handshake now shows `battlegrid@<contract>` — the *server's* number — so it is identical whether the local proxy is 12.0.0 or a stale 11.0.0 from a cached `npx`. Read `PACKAGE_VERSION` from the installed `dist/index.js`, or the trailing `proxy <version>` field in the startup stderr line, to confirm which build is running.

If a run fails, inspect it before taking action. An `ENEEDAUTH` failure means the npm Trusted Publisher fields do not match the workflow — fix the publisher configuration and re-run the job; nothing was published and no tag was created, so there is nothing to move or reuse. Never mutate a published release with `npm audit fix`; dependency remediation goes through a new reviewed commit and version.

## Skills

Install the BattleGrid skills for AI agent instructions:

```bash
npx skills add playbattlegrid/battlegrid-mcp
```

The skills ship from this repo, all inside the npm tarball (`SKILL.md`, `skills/`).

**`battlegrid`** (repo root) is the connection skill and is authored here: how to connect, the
`{ account, request }` envelope, the two scopes, and where to go for everything else.

The `skills/battlegrid-*` are **exported from BattleGrid's server repository** — they are the
same instructions BattleGrid's own in-app Commander runs on, which is why they name the same tools
you reach over MCP:

| Skill | Teaches |
|---|---|
| `battlegrid-agent-management` | Commission and govern intelligence agents: interview and create one against a committed strategy and an approved model, change configuration and risk limits, rebind, halt, resume, archive, and act on live positions |
| `battlegrid-arena-play` | Enter Market Grid sessions: find an open session, read its coin pool and live market context, compose a grid with real per-coin reasoning or have an agent generate it, submit, then read results and the reasoning journal |
| `battlegrid-officers` | Set up and govern Strategy Officers: create or change one through its draft, run one now, read when each runs and what is waiting, and apply, push or dismiss the proposals its reviews carry — never writing a review |
| `battlegrid-market-analysis` | Read the current crypto market — regime, funding and open interest, leaders and laggards, a deep-dive on any named coin — and close with the levels worth watching |
| `battlegrid-radar-deployment` | Put agents on standing duty: per-coin Radar policies that fire on confirmed regime flips, and per-preset Arena deployment policies, previewed before they are written and un-deployed with the blast radius stated |
| `battlegrid-strategy-authoring` | Build a strategy from a plain-English idea: gather evidence, lock the spec, stage it into the strategy's draft, review the diff, diagnostics and impact, commit only on confirmation. Also fork, tune, restore, archive, preview |
| `battlegrid-strategy-doctor` | Diagnose an agent that is not doing what was expected — why it has not traded, why it stopped, whether it is healthy — from typed fields, then rank the fixes with the exact lever each needs |
| `battlegrid-strategy-examples` | Full-surface composition patterns: custom report sections and header grammar, benchmark sections, condition trees with verdicts and enforcement gates, tiered signal weights and the aggregate gate math, routing gates, ATR trade levels, position management, plus validated desk-grade playbooks and TradingView process ports |
| `battlegrid-trade-analysis` | Read your own trading position: where the money is, whether each agent is doing its job, what is open and how close it sits to its protections, and whether the automation is actually running |
| `battlegrid-trade-proposal` | Find and stage a trade for one of your agents: check what is already held, scan every active coin against the agent's own gates, propose on one through the agent's own conversational turn, present the outcome with its conviction, and approve or decline only on your word |

> **`skills/battlegrid-*` is generated — do not edit it here.** It is written by
> `server/scripts/export-mcp-skills.mjs` in `playbattlegrid/battlegrid-app` and arrives by pull
> request; `skills/EXPORT.json` records a hash per file and `src/__tests__/skill-provenance.test.ts`
> fails CI on a hand edit. Change the skill upstream and let the export lane bring it here.

A client connected to BattleGrid's remote server directly receives its instructions in the handshake — the
`server/discover` result on protocol 2026-07-28, the `initialize` result on a 2025 revision:
the rules that span tools and one routing line per workflow, each naming the `battlegrid-*` skill
above that holds the full procedure, with the workflow cards in the `battlegrid://guide/workflows`
resource. This proxy does not relay those instructions; the skills
installed beside it carry the same workflows.

## License

[MIT](LICENSE)
