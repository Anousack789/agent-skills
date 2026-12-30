---
name: ship-swarm
description: >-
  Plan a task first, then ship the approved plan with a parallel swarm after
  the user confirms worker count, model(s), and review/TDD gates. Use when
  the user asks to plan and execute with a swarm, requests ship-swarm, or
  wants to approve a plan and choose worker counts and models before
  implementation begins.
---

# Ship Swarm Workflow

Execute complex tasks in four gated phases: **Plan → Configure → Swarm → Integrate & Review**.
You act as the **coordinator**. Stay read-only until the user approves the plan and confirms the swarm configuration.

## Phase 1: Plan (Read-Only)

1. Inspect the relevant codebase(s), docs, and constraints to understand the full scope.
2. Break the work into parallel **workstreams** with disjoint ownership:
   - Assign explicit owned files/modules so concurrent writers stay collision-free.
   - Mark each workstream's workspace mode: `share` for concurrent writers in the current repo, `inherit` for read-only reviewers/verifiers or external repos outside this git tree, `branch` when an isolated clone is needed.
   - When workstreams interact across layers (e.g., backend + frontend, API + UI), define an explicit **Shared Contract** (endpoints, schemas, exported types, function signatures) so parallel workers integrate cleanly.
   - Note any ordering dependencies (e.g., core schema before dependents, implementation before final review).
3. Present the plan to the user (as a plan artifact with `RequestFeedback: true` for multi-file tasks, or inline for smaller tasks) containing:
   - **Goal & checkable acceptance criteria**
   - **Shared Contract** (when workstreams depend on a common interface)
   - **Workstreams** (worker name, responsibility, owned files, workspace mode)
   - **Proposed worker count** (e.g., 1 per workstream, or `N` sharded workers for homogeneous tasks)
   - **Verification plan** (exact test, typecheck, lint, and build commands)

**Gate:** Stop and wait for the user to approve or revise the plan. Revise until every criterion and ownership boundary is approved.

## Phase 2: Configure Workers, Models & Quality Gates

Once the plan is approved, collect the swarm configuration (skip asking for anything the user already specified):

1. Call `swarm` with `action: "models"` to retrieve the exact live model list.
2. Ask the user (via `ask_question` or a concise prompt) to confirm:
   - **Worker count & layout:** Keep the planned workstreams, adjust count, or shard a role across `N` workers.
   - **Model assignment:** Offer both options from the live model list:
     - **Single model for all workers** (inherit coordinator's model, or one chosen model).
     - **Split models by role** (e.g., a fast/economical model for implementation workers, and a stronger model for review/verification or complex workstreams).
   - **Quality gates (optional, with sensible defaults):**
     - **Review:** Coordinator performs Two-Stage Review inline *(Recommended)*, or spawn a dedicated `reviewer` worker (`workspace: "inherit"`, optionally on a stronger model).
     - **TDD:** Standard implementation + unit tests *(Recommended)*, or strict red-green-refactor per worker.

**Gate:** Wait for the user's confirmation before spawning any worker.

## Phase 3: Launch & Coordinate Swarm

This skill explicitly authorizes calling the `swarm` tool once Phases 1 and 2 are confirmed.

1. Call `swarm` with `action: "title"` to set a short, descriptive title for the swarm.
2. Spawn the confirmed implementation workers with `swarm` (`action: "add"`):
   - Worker naming: lowercase, starting with a letter or digit, up to 24 chars (`a-z`, `0-9`, `-`, `_`; avoid `all`, `coordinator`, `coordinator-*`).
   - Set `model` to the user-confirmed model name (omit to inherit the coordinator's model).
   - Set `workspace` per the approved plan (`share`, `inherit`, or `branch`).
   - For homogeneous parallel batches, use `n` or `tasks` in one call.
   - Make every `brief` self-contained (workers start with a fresh context): include the approved plan summary, the exact **Shared Contract**, exact owned files, TDD rule (if enabled), worker-level verification commands, and what to report back to `@coordinator`.
3. Stop calling tools and wait for workers to report on the board.
4. **Coordinate actively:**
   - **Rulings, not stalls:** When a worker hits a minor implementation ambiguity within the approved spec, post a clear ruling on the board so the swarm keeps moving. Escalate to the user only for scope or architectural changes.
   - **Quota/model changes:** Switch models in place via `swarm` (`action: "model"`) keeping the worker's conversation intact.

## Phase 4: Integrate, Two-Stage Review & Verify

1. **Integrate:** Inspect every worker's `git status` and diff, then land all changes from `share` or `branch` workspaces into the main working copy (keep changes local; push only when the user asks).
2. **Two-Stage Review** (run by the coordinator inline, or by spawning the dedicated `reviewer` worker on the integrated workspace if selected in Phase 2):
   - **Stage 1 — Spec Compliance:** Verify every acceptance criterion and Shared Contract detail (fields, types, auth/role guards, validation, empty/error states, edge cases).
   - **Stage 2 — Code Quality:** Check readability, maintainability, security/input handling, dead code, and UI/UX edge cases.
   - Resolve every blocking or polish finding directly (or dispatch a targeted fix to the owning worker) before final verification.
3. **End-to-End Verification:** Run the full planned verification suite (tests, typecheck, lint, build) on the integrated workspace(s). Confirm every check passes green.
4. **Clean Up:** Only after all changes are landed, reviewed, and verified green, terminate completed workers with `swarm` (`action: "kill"`).
5. **Final Report:** Summarize completed changes (with file links), review findings addressed, verification results, and which workers/models ran each part.
