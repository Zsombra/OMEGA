# Radar stage examples

Complete `stage_radar_deployment_draft` inputs, one per slot construction in **A Radar slot is an agent, its
place in the order and its conviction bar**. Each is checked in CI against the live stage schema and composed
into a policy the aggregate accepts, so its shape is current.

Every `<UPPER_SNAKE>` value is a placeholder. Replace it with the value it names:

- `<COIN_TICKER>` is the coin as the player names it — its ticker or exchange symbol, in any case (`SOL`,
  `AAPL`, `kPEPE`); the server resolves it.
- `<AGENT_ID>` comes from your agent list.
- `<OTHER_AGENT_ID>` is a second agent from your agent list, where an example deploys two.

Every example addresses the player's Main team's deployment of the coin. For another team's deployment,
add its `teamId` (from `list_radar_deployments` or `get_account_state.teams`) beside `coinTicker`.

Never send a placeholder as written, and never invent an id. `draftVersion` is the version
`get_radar_deployment_draft` returned: 0 when the deployment has no draft.

The draft has one axis, `SLOTS`, and it is written whole: `slots` is the coin's complete ordered slot list, and a
slot you do not resend is deleted. A slot is exactly `{ "agentId", "minConviction" }` — no other key. The list's
order is the coin's order: the first slot is place 1. An agent holds one slot in a deployment.

No example carries a regime or an hours condition, because a Radar slot has none. When an agent runs is its
strategy's regime gate and schedule gate, staged on the strategy draft's `ACTIVATION` axis through the
`strategy-authoring` skill.

## One agent on the coin

This is the construction for "put this agent on this coin". The agent is on duty whenever its strategy's gates
hold, and at every close when both gates are off. `minConviction` is the slot's conviction bar: null is no bar.

```json stage_radar_deployment_draft
{
  "coinTicker": "<COIN_TICKER>",
  "draftVersion": 0,
  "axes": {
    "SLOTS": { "slots": [{ "agentId": "<AGENT_ID>", "minConviction": null }] }
  }
}
```

## One agent with a conviction bar

`minConviction` is the minimum probability, 0–1, that the chosen setup pays before it stops, which the agent must
report to enter on this coin.

```json stage_radar_deployment_draft
{
  "coinTicker": "<COIN_TICKER>",
  "draftVersion": 0,
  "axes": {
    "SLOTS": { "slots": [{ "agentId": "<AGENT_ID>", "minConviction": 0.6 }] }
  }
}
```

## Two agents in order

Every listed agent whose strategy's gates hold is on duty, and the first slot listed is offered the coin's fire
first. With both gates off on each strategy, the two agents back each other up in the order listed: the second
is offered the fire whenever the first does not take it. The last slot has no special standing.

```json stage_radar_deployment_draft
{
  "coinTicker": "<COIN_TICKER>",
  "draftVersion": 0,
  "axes": {
    "SLOTS": {
      "slots": [
        { "agentId": "<AGENT_ID>", "minConviction": null },
        { "agentId": "<OTHER_AGENT_ID>", "minConviction": 0.55 }
      ]
    }
  }
}
```

## Reorder a deployed coin

The same two agents, the other one first. `SLOTS` is the complete list, so both slots are resent in the new
order, each with the bar it keeps. `draftVersion` here is the version your read returned.

```json stage_radar_deployment_draft
{
  "coinTicker": "<COIN_TICKER>",
  "draftVersion": 3,
  "axes": {
    "SLOTS": {
      "slots": [
        { "agentId": "<OTHER_AGENT_ID>", "minConviction": 0.55 },
        { "agentId": "<AGENT_ID>", "minConviction": null }
      ]
    }
  }
}
```

## Change one slot's bar on a deployed coin

Only the first agent's bar changes. The other slot is resent as it stands, in its place.

```json stage_radar_deployment_draft
{
  "coinTicker": "<COIN_TICKER>",
  "draftVersion": 3,
  "axes": {
    "SLOTS": {
      "slots": [
        { "agentId": "<AGENT_ID>", "minConviction": 0.7 },
        { "agentId": "<OTHER_AGENT_ID>", "minConviction": 0.55 }
      ]
    }
  }
}
```
