---
name: ship-swarm
description: >-
  Cross-agent workflow: plan a task first, then ship the approved plan with
  parallel workers after the user confirms worker count, model(s), and
  review/TDD gates. Supports Antigravity (swarm), Claude Code (Agent Teams /
  worktree subagents), and Codex (multi-agent / git worktrees). Use when the
  user asks to plan and execute with a swarm or parallel agents, requests
  ship-swarm, or wants to approve a plan and choose worker counts and models
  before implementation begins.
---

# Ship Swarm Workflow

Execute complex tasks in four gated phases: **Plan → Configure → Parallel Execute → Integrate & Review**.
You act as the **coordinator**. Stay read-only until the user approves the plan and confirms the worker configuration.

## Runtime Adaptation

Detect your current agent runtime and use its native orchestration mechanism (never call tools that do not exist in your environment):

| Runtime | Model Options | Parallel Workers & Isolation | Cleanup |
| :--- | :--- | :--- | :--- |
| **Antigravity** (`swarm` tool available) | Call `swarm` (`action: "models"`) for the live list | `swarm` (`title`, `add`, `model`). Use `workspace: "share"` for concurrent writers, `"inherit"` for read-only reviewers/external repos, `"branch"` for isolated clones. Use `n`/`tasks` for homogeneous batches. | `swarm` (`action: "kill"`) after verification |
| **Claude Code** (`Agent` tool / Agent Teams) | Offer Claude tiers (`opus`, `sonnet`, `haiku`) or inherit current model | Use **Agent Teams** if enabled, otherwise spawn parallel `Agent` subagents in one turn with `isolation: "worktree"` for concurrent writers and default workspace for read-only reviewers. | Remove temporary worktrees after merging & verification |
| **Codex** (multi-agent / subagents) | Offer available Codex model(s) / reasoning effort, or inherit current config | Spawn parallel subagents with disjoint file ownership; if subagents share one working tree, isolate concurrent writers in separate `git worktree` checkouts. | Remove temporary worktrees after merging & verification |
| **Fallback** (no subagent/swarm tool) | Current session model | Tell the user parallel workers are unavailable in this runtime and offer to execute the approved workstreams sequentially under the same Shared Contract and review gates. | — |

## Phase 1: Plan (Read-Only)

1. Inspect the relevant codebase(s), docs, and constraints to understand the full scope.
2. Break the work into parallel **workstreams** with disjoint ownership:
   - Assign explicit owned files/modules so concurrent writers stay collision-free.
   - Mark each workstream's isolation mode: **isolated writer** (`share`/`branch` in Antigravity, `worktree` in Claude Code/Codex) vs. **read-only** (`inherit`/shared workspace for reviewers, verifiers, or external repos).
   - When workstreams interact across layers (e.g., backend + frontend, API + UI), define an explicit **Shared Contract** (endpoints, schemas, exported types, function signatures) so parallel workers integrate cleanly.
   - Note any ordering dependencies (e.g., core schema before dependents, implementation before final review).
3. Present the plan to the user (using a plan artifact / plan mode if supported, or concise markdown inline) containing:
   - **Goal & checkable acceptance criteria**
   - **Shared Contract** (when workstreams depend on a common interface)
   - **Workstreams** (worker name, responsibility, owned files, isolation mode)
   - **Proposed worker count** (e.g., 1 per workstream, or `N` sharded workers for homogeneous tasks)
   - **Verification plan** (exact test, typecheck, lint, and build commands)

**Gate:** Stop and wait for the user to approve or revise the plan. Revise until every criterion and ownership boundary is approved.

## Phase 2: Configure Workers, Models & Quality Gates

Once the plan is approved, collect the configuration (skip asking for anything the user already specified):

1. Gather available model choices using your runtime's method (see **Runtime Adaptation** above).
2. Ask the user (using your runtime's interactive question tool if available, otherwise a concise prompt) to confirm:
   - **Worker count & layout:** Keep the planned workstreams, adjust count, or shard a role across `N` workers.
   - **Model assignment:**
     - **Single model for all workers** (inherit coordinator's model, or one chosen model).
     - **Split models by role** (e.g., a faster/economical model for implementation workers, and a stronger model for review/verification or complex workstreams).
   - **Quality gates (optional, with sensible defaults):**
     - **Review:** Coordinator performs Two-Stage Review inline *(Recommended)*, or spawn a dedicated read-only `reviewer` worker (optionally on a stronger model).
     - **TDD:** Standard implementation + unit tests *(Recommended)*, or strict red-green-refactor per worker.

**Gate:** Wait for the user's confirmation before spawning any worker.

## Phase 3: Launch & Coordinate Parallel Workers

This skill explicitly authorizes invoking your runtime's swarm or parallel subagent mechanism once Phases 1 and 2 are confirmed.

1. Initialize the run if your runtime supports it (e.g., in Antigravity, call `swarm` with `action: "title"`).
2. Spawn the confirmed implementation workers using your runtime's adapter:
   - Use clear, lowercase kebab-case worker names (up to 24 chars: `a-z`, `0-9`, `-`, `_`; avoid `all`, `coordinator`, `coordinator-*`).
   - Apply the user-confirmed model and workspace isolation per workstream.
   - Make every worker **brief/prompt self-contained** (workers start with a fresh context): include the approved plan summary, the exact **Shared Contract**, exact owned files, TDD rule (if enabled), worker-level verification commands, and what to report back to the coordinator.
3. Wait for workers to complete and report back (do not poll in a loop if your runtime delivers notifications reactively).
4. **Coordinate actively:**
   - **Rulings, not stalls:** When a worker hits a minor implementation ambiguity within the approved spec, issue a clear ruling so work keeps moving. Escalate to the user only for scope or architectural changes.
   - **Quota/model changes:** If a worker hits quota or needs a stronger model, switch models in place if supported (e.g., Antigravity `swarm` `action: "model"`), or re-dispatch that workstream on the replacement model.

## Phase 4: Integrate, Two-Stage Review & Verify

1. **Integrate:** Inspect every worker's `git status` and diff, then land all changes from isolated workspaces/worktrees into the main working copy (keep changes local; push only when the user asks).
2. **Two-Stage Review** (run by the coordinator inline, or by spawning the dedicated read-only `reviewer` worker on the integrated workspace if selected in Phase 2):
   - **Stage 1 — Spec Compliance:** Verify every acceptance criterion and Shared Contract detail (fields, types, auth/role guards, validation, empty/error states, edge cases).
   - **Stage 2 — Code Quality:** Check readability, maintainability, security/input handling, dead code, and UI/UX edge cases.
   - Resolve every blocking or polish finding directly (or dispatch a targeted fix to the owning worker) before final verification.
3. **End-to-End Verification:** Run the full planned verification suite (tests, typecheck, lint, build) on the integrated workspace(s). Confirm every check passes green.
4. **Clean Up:** Only after all changes are landed, reviewed, and verified green, terminate completed workers and remove temporary worktrees/workspaces.
5. **Final Report:** Summarize completed changes (with file links), review findings addressed, verification results, and which workers/models ran each part.
