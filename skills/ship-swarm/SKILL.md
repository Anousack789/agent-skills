---
name: ship-swarm
description: >-
  Cross-agent workflow: plan a task first, then ship the approved plan with
  parallel workers. Default workers to one available model tier below Main
  without asking. Main handles work when no lower tier can be confirmed.
  Verify runtime evidence. Supports Antigravity (swarm), Claude Code (Agent Teams /
  worktree subagents), and Codex (multi-agent / git worktrees). Use when the
  user asks to plan and execute with a swarm or parallel agents, requests
  ship-swarm, or wants to approve a plan and choose worker counts and models
  before implementation begins.
---

# Ship Swarm Workflow

Execute complex tasks in four gated phases: **Plan → Configure → Parallel Execute → Integrate & Review**.
You act as **Main** (coordinator). Stay read-only until the plan and worker configuration are approved. Combine the gates when possible and honor prior approvals for unchanged decisions.

## Runtime Adaptation

Detect your current agent runtime and use its native orchestration mechanism (never call tools that do not exist in your environment):

| Runtime | Model Options | Parallel Workers & Isolation | Cleanup |
| :--- | :--- | :--- | :--- |
| **Antigravity** (`swarm` tool available) | Call `swarm` (`action: "models"`) for the live list | `swarm` (`title`, `add`, `model`). Use `workspace: "share"` for concurrent writers, `"inherit"` for read-only reviewers/external repos, `"branch"` for isolated clones. Use `n`/`tasks` for homogeneous batches. | `swarm` (`action: "kill"`) after verification |
| **Claude Code** (`Agent` tool / Agent Teams) | Check available Claude tiers (`opus` > `sonnet` > `haiku`) | Use **Agent Teams** if enabled, otherwise spawn parallel `Agent` subagents in one turn with `isolation: "worktree"` for concurrent writers and default workspace for read-only reviewers. | Remove temporary worktrees after merging & verification |
| **Codex** (multi-agent / subagents) | Check available models and effort via `list_agent_models` when exposed | Spawn parallel subagents with disjoint file ownership; if subagents share one working tree, isolate concurrent writers in separate `git worktree` checkouts. | Remove temporary worktrees after merging & verification |
| **Fallback** (no subagent/swarm tool) | Current session model | Tell the user parallel workers are unavailable in this runtime and execute the approved workstreams sequentially under the same Shared Contract and review gates. | — |

## Phase 1: Plan (Read-Only)

1. Inspect the relevant codebase(s), docs, and constraints. Check current Main model/effort and available worker overrides. Always read [Model selection and verification](references/models.md) before proposing assignments.
2. Break the work into parallel **workstreams** with disjoint ownership:
   - Assign explicit owned files/modules so concurrent writers stay collision-free.
   - Mark each workstream's isolation mode: **isolated writer** (`share`/`branch` in Antigravity, `worktree` in Claude Code/Codex) vs. **read-only** (`inherit`/shared workspace for reviewers, verifiers, or external repos).
   - When workstreams interact across layers (e.g., backend + frontend, API + UI), define an explicit **Shared Contract** (endpoints, schemas, exported types, function signatures) so parallel workers integrate cleanly.
   - Note any ordering dependencies (e.g., core schema before dependents, implementation before final review).
3. Present the plan to the user (using a plan artifact / plan mode if supported, or concise markdown inline) containing:
   - **Goal & checkable acceptance criteria**
   - **Shared Contract** (when workstreams depend on a common interface)
   - **Workstreams** (worker name, responsibility, owned files, isolation mode)
   - **Allocation** table: Agent | Requested model | Planned setting | Effort | Responsibility. Include Main and every worker, including any reviewer. Show Main's observed model and preflight limitations separately.
   - **Proposed worker count** (e.g., 1 per workstream, or `N` sharded workers for homogeneous tasks)
   - **Verification plan** (exact test, typecheck, lint, and build commands)

**Gate:** Obtain approval for the plan, acceptance criteria and ownership. Ask only about outstanding decisions or changes.

## Phase 2: Configure Workers, Models & Quality Gates

Once the plan is approved, collect the configuration (skip asking for anything the user already specified):

1. Use the [preflight allocation](references/models.md#preflight) for every worker, including reviewers and replacements. Apply individual choices, then user-specified worker defaults, then one available tier below Main. Show automatic assignments in the plan without asking for model selection or separate confirmation. Resolve requested reasoning effort independently. Never change global configuration.
2. Ask the user (using your runtime's interactive question tool if available, otherwise a concise prompt) to confirm:
   - **Worker count & layout:** Keep the planned workstreams, adjust count, or shard a role across `N` workers.
   - **Quality gates (optional, with sensible defaults):**
     - **Review:** Coordinator performs Two-Stage Review inline *(Recommended)*, or spawn a dedicated read-only `reviewer` worker.
     - **TDD:** Standard implementation + unit tests *(Recommended)*, or strict red-green-refactor per worker.

**Gate:** Before spawning, confirm approval and recheck Main and worker availability. Stop on unresolved explicit requirements per [preflight](references/models.md). If automatic selection fails, Main takes the affected work without a model prompt. If no workers remain, skip Phase 3, execute the approved work sequentially and continue to Phase 4.

## Phase 3: Launch & Coordinate Parallel Workers

This skill explicitly authorizes invoking your runtime's swarm or parallel subagent mechanism once Phases 1 and 2 are confirmed.

1. Initialize the run if your runtime supports it (e.g., in Antigravity, call `swarm` with `action: "title"`).
2. Spawn the confirmed implementation workers using your runtime's adapter:
   - Use clear lowercase names within the runtime's limits (up to 24 chars, letters, digits and underscores on Codex, kebab-case where supported). Avoid `all`, `coordinator` and reserved prefixes.
   - Apply approved isolation and pass each resolved model explicitly unless inheritance was requested, checking the live schema. On Codex use `fork_turns: "none"` when required for overrides. Give every worker a [self-contained brief](references/models.md#worker-brief).
   - For explicit worker model or effort requirements, start on hold where supported. [Verify and report](references/models.md#runtime-check) each agent before releasing work. Stop mismatches and seek approval for unverified requirements. Never infer a match from spawn arguments or inheritance. Apply the same process to late reviewers and replacements.
3. Main executes any fallback assignments in dependency order, respecting file ownership and isolation. Wait for released workers to complete and report back (do not poll in a loop if your runtime delivers notifications reactively).
4. **Coordinate actively:**
   - **Rulings, not stalls:** When a worker hits a minor implementation ambiguity within the approved spec, issue a clear ruling so work keeps moving. Escalate to the user only for scope or architectural changes.
   - **Quota/model changes:** For failed automatic selections, use Main fallback. For explicit requirements, pause affected work. Explain the impact and obtain approval before switching models in place or re-dispatching on another model. Recheck runtime evidence before resuming.

## Phase 4: Integrate, Two-Stage Review & Verify

1. **Integrate:** Recheck constrained workers before accepting their output. Inspect every worker's `git status` and diff, resolve conflicts against the approved ownership and Shared Contract, then land verified changes from isolated workspaces/worktrees into the main working copy (keep changes local; push only when the user asks).
2. **Two-Stage Review** (run by the coordinator inline, or by spawning the dedicated read-only `reviewer` worker on the integrated workspace if selected in Phase 2):
   - **Stage 1 — Spec Compliance:** Verify every acceptance criterion and Shared Contract detail (fields, types, auth/role guards, validation, empty/error states, edge cases).
   - **Stage 2 — Code Quality:** Check readability, maintainability, security/input handling, dead code, and UI/UX edge cases.
   - Resolve every blocking or polish finding directly (or dispatch a targeted fix to the owning worker) before final verification.
3. **End-to-End Verification:** Run the full planned verification suite (tests, typecheck, lint, build) on the integrated workspace(s). Confirm every check passes green.
4. **Clean Up:** Recheck available model evidence before teardown. Resolve any new discrepancies before accepting affected work. Only after all changes are landed, reviewed, and verified green, terminate completed workers and remove temporary worktrees/workspaces.
5. **Final Report:** Summarize completed changes (with file links), review findings addressed, verification results and work by agent. Include a **Model Verification Summary** for Main and each worker with requested/configured/observed models, effort, status, sources, limitations, mismatches, changes and any approved exceptions or fallbacks. Use `NOT_REQUESTED` for unspecified models.
