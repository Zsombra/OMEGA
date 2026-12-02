# Arena stage examples

Complete `stage_deployment_policy_draft` inputs, one per construction in **An Arena slot states no rule about when its
agent runs**. Each is checked in CI against the live stage schema and composed into a deployment the aggregate accepts,
so its shape is current.

Every `<UPPER_SNAKE>` value is a placeholder. Replace it with the id a read returned:

- `<PRESET_ID>` comes from `list_game_presets`.
- `<AGENT_ID>` comes from your agent list.
- `<OTHER_AGENT_ID>` is a second agent from your agent list, where an example deploys two.

Never send a placeholder as written, and never invent an id. `draftVersion` is the version
`get_deployment_policy_draft` returned: 0 when the arena has no draft. The draft has one axis, `SLOTS`, and it is
written whole: the complete ordered list of agents, the first one first in the order. A slot is an agent and its
grid-confidence bar, and nothing else.

A slot carries no condition. A listed agent is on duty for a session exactly while it is active and its strategy's
activation policy holds at the session's start. To have an agent play only in named regimes, or only at named hours
and weekdays, set the gate on its strategy, on the strategy draft's `ACTIVATION` axis, through the `strategy-authoring` skill; an hour of a schedule
admits every session that starts inside it. The player's own entries are not judged by the policy.

## One agent, at every session its strategy's policy holds

With both of its strategy's gates off, the agent is on duty at every session.

```json stage_deployment_policy_draft
{
  "presetId": "<PRESET_ID>",
  "draftVersion": 0,
  "axes": {
    "SLOTS": {
      "slots": [{ "agentId": "<AGENT_ID>", "minConfidence": null }]
    }
  }
}
```

## One agent with a grid-confidence bar

`minConfidence` is the bar its generated grid must clear, from 0 to 1; `null` is no bar.

```json stage_deployment_policy_draft
{
  "presetId": "<PRESET_ID>",
  "draftVersion": 0,
  "axes": {
    "SLOTS": {
      "slots": [{ "agentId": "<AGENT_ID>", "minConfidence": 0.6 }]
    }
  }
}
```

## Two agents in order — the second backs up the first

Every listed agent whose policy holds is on duty, in this order. At the Opening Bell the first one whose strategy
admits a full grid plays, so the second plays whenever the first is off duty or does not qualify. Nothing stands in
when neither agent's policy holds: the deployment is idle for that session.

```json stage_deployment_policy_draft
{
  "presetId": "<PRESET_ID>",
  "draftVersion": 0,
  "axes": {
    "SLOTS": {
      "slots": [
        { "agentId": "<AGENT_ID>", "minConfidence": 0.6 },
        { "agentId": "<OTHER_AGENT_ID>", "minConfidence": null }
      ]
    }
  }
}
```

## Reorder a deployed arena

The list is the whole order: send every slot the deployment keeps, in its new place. A slot left out is removed.

```json stage_deployment_policy_draft
{
  "presetId": "<PRESET_ID>",
  "draftVersion": 2,
  "axes": {
    "SLOTS": {
      "slots": [
        { "agentId": "<OTHER_AGENT_ID>", "minConfidence": null },
        { "agentId": "<AGENT_ID>", "minConfidence": 0.6 }
      ]
    }
  }
}
```
