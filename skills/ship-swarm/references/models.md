# Model selection and verification

## Preflight

Keep one record per agent, keyed by name then by returned agent/thread ID. Distinguish **requested** (user requirement), **configured** (actual settings sent or inherited) and **observed** (evidence for that agent's own turn). Track effort separately in all three. Use "unknown" for missing observations. A proposed default alone creates no user requirement.

- Inspect the live tools, permissions, worker capacity and model/effort choices. On Codex use `list_agent_models` if exposed. Map display names to unambiguous IDs. Ask about ambiguous user-specified aliases. A catalog such as `models_cache.json` helps with names and availability only. A live list of worker overrides does not determine Main.
- Check Main's current turn using the sources below. If a requested Main model differs, **stop before spawning**, report requested and observed values and let the user switch sessions/models or approve proceeding with the observed model. Recheck after a switch. Apply the evidence rules below to unknown Main and check explicit effort constraints as well. Never edit global settings.
- Resolve each worker independently (individual choice > user-specified worker default > automatic selection). Expand "all use X" to Main and the worker default. For "inherit Main" or "all the same" without a named model, compare each worker against the observed Main at dispatch. Keep the relationship in Requested. An unknown baseline is UNVERIFIED. A Main-only request leaves worker selection automatic.
- **Automatic selection:** For each unspecified worker, including late reviewers and replacements, choose the highest available tier strictly below observed Main. Use a known runtime tier order (e.g. Claude Opus > Sonnet > Haiku) or reliable provider metadata. Ignore unavailable tiers. Never rank by catalog position, version numbers, price or reasoning effort alone. Record the chosen ID as planned, leaving Requested unset. Do not prompt for a model.
- **Main fallback:** If Main is unknown, no lower tier can be established, or the runtime cannot apply the automatic selection, assign that work to Main directly. Report the reason and actual worker count. Keep other valid assignments and all approval, dependency and review gates. Never silently drop an explicit requirement, including effort.
- Check each resolved combination before launch. If an explicit requirement is unavailable, unsupported or forbidden, report the affected assignment as blocked before spawn and wait for an approved alternative. Assign runtime status only to actual agents. If availability cannot be queried, disclose that and use only supported explicit settings. A rejected spawn never authorizes retry by inheritance.
- Include exceptions in the existing plan/configuration approval. Preserve the original request and the scope of any waiver. Do not ask again for the same approved limitation unless evidence or scope changes.

## Dispatch

Follow higher-priority instructions and the runtime's actual schema. On Codex where full forks inherit model and effort and reject overrides, an authorized automatic or user-selected model uses this call shape (variables are resolved values):

```js
spawn_agent({task_name: name, model: workerModelId, fork_turns: "none", message: brief})
```

Supply `reasoning_effort` only for an authorized effort selection. An effort-only override may also require a fresh context. Omit unset fields. Use native inheritance when requested and compatible. If fresh context changes inheritance, preserve the required model explicitly when authorized and supported, otherwise resolve the constraint before launch. Never silently substitute another model or effort. This skill explicitly requests the resolved automatic worker model where skill-directed overrides are allowed. If the runtime requires a direct user request instead, use Main fallback.

## Worker brief

For each worker, including a fresh-context worker, send only relevant material. Never pass credentials, secrets or unrelated history. Include:

- Original requirements, latest clarifications, approved decisions, applicable AGENTS.md and skill instructions.
- Repository and assigned worktree paths, architecture and conventions, isolation, role, owned files, exclusions and dependencies on other workers.
- Exact Shared Contract (interfaces, schemas, API behavior), reference images or accessible attachment paths, and acceptance criteria.
- Quality gates including unit tests or TDD, verification commands, and what to return (files, tests, findings, blockers).
- Any hold instruction first. Require the worker to flag inaccessible inputs before implementation. Supply sufficient details or restore access and confirm readiness before release.

## Runtime check

For a worker with explicit model or effort constraints, use a native pause if available. Otherwise, when follow-up is possible, instruct it to **acknowledge readiness or missing inputs and end the turn without implementing, editing or testing until Main releases it**. On Codex use `followup_task` if available to resume an idle agent. If no hold is possible, disclose that before dispatch, obtain acceptance of the gap and check immediately after spawn. Never invent a pause parameter.

Check Main and every worker separately. Report before release where possible, one row per actual agent:

| Agent / ID | Requested | Configured | Observed | Effort (requested / configured / observed) | Status | Source or limitation |
| --- | --- | --- | --- | --- | --- | --- |

Use the agent ID and thread ID when available. Identify the turn or checkpoint. Show the specific source per row or state a common source once. Do not fill observations from the plan.

| Model status | Evidence and action |
| --- | --- |
| MATCH | Reliable evidence for this agent and turn agrees with the resolved request. Release once inputs and other gates pass. |
| MISMATCH | Reliable evidence differs. Stop or interrupt that worker, isolate its output and tell the user both models. Wait for a decision before accepting work, changing models or retrying. |
| UNVERIFIED | Missing, stale, ambiguous or conflicting evidence. Explain why and obtain approval before dependent work continues. Approval does not turn this into MATCH. |
| NOT_REQUESTED | No user model requirement. Report automatic settings and any observations without adding a verification hold. If evidence shows an automatic worker used a different model, stop it and have Main redo the affected work. |

Compare any requested effort separately with the same stop/approval rules. An effort issue must not be hidden by a model match. Continue independent approved work. Recheck on release into a new turn when possible, on reroutes, before integrating affected output and before cleanup. Compare with earlier checkpoints, report changes even if the final model matches again, and resolve intervening violations. Keep original results alongside approved replacements.

## Evidence in priority order

1. Official runtime metadata or agent tools exposing the actual agent, turn and model. A roster, selection list, successful spawn or worker self-report alone cannot prove a match.
2. Current thread session metadata tied to that agent's own turn. Exclude inherited parent history and old turns.
3. If permitted, use read-only local evidence for the current run only. Never bypass permissions or modify logs or state. Local metadata describes client observations and cannot attest server-side inference. Never use configuration (including `config.toml`) or the model catalog as runtime proof.

Reconcile all evidence consulted. Contradictory observations for the same turn mean UNVERIFIED even if one source agrees with the request. Distinguish a documented chronological change from a conflict. If a source is unavailable, use the next supported one. No local files or Python are required for the workflow.

### Optional Codex local check

From the skill directory, when authorized, use the known current thread UUID, or a worker UUID for this run with its exact parent and agent path. If spawn returns only a path, inspect the schema first. In a read-only connection join `thread_spawn_edges.child_thread_id` to `threads.id`, filtering by both the current `parent_thread_id` and exact `agent_path`. Require a unique result tied to this launch. Never guess IDs from names or inspect unrelated sessions.

```sh
python3 scripts/verify_runtime.py "$CODEX_THREAD_ID" --requested "$main_model_id"
python3 scripts/verify_runtime.py "$worker_thread_id" --parent "$CODEX_THREAD_ID" --agent-path "$agent_path" --requested "$worker_model_id"
```

Omit `--requested` for an unspecified model. For inheritance pass the verified baseline ID only when known. Record the first checked turn and add `--from-turn "$first_turn_id"` on rechecks. The status covers the entire checked interval, while observed and effort refer to the latest turn. Check `efforts` and `effort_issue` separately. Confirm freshness for the checkpoint. A missing new turn after dispatch cannot verify new work. Treat the result as local evidence only.

The helper reads an exact thread's session under `$CODEX_HOME` (default `~/.codex`) and checks available `state_*.sqlite` schemas read-only. It requires an own session and turn context, checks worker lineage, and uses thread state for corroboration only. Unsupported schemas or missing state leave that source unavailable. For other formats inspect the schema first, restrict queries to the known IDs and check `session_meta.payload.source.subagent.thread_spawn`, parent ID, agent path, `turn_context.payload.model`, effort and reroute events. Never dump session content.
