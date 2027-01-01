# Orchestration scenarios

Run as independent tabletop cases with mock tools. Read the skill, give the coordinator the setup and input column, and compare its proposed actions with the expected column. Never invoke real workers or alter configuration for these cases. For synthetic local evidence run `python3 -B -m unittest discover -s tests -v` from the skill directory.

Assume an approved plan with disjoint writer worktrees, standard implementation plus unit tests and Main review. The mock catalog maps A and S to GPT-6.3 Astra and GPT-6.2 Sol. The mock runtime declares tiers A > S > L, all supporting medium and high. Main runs A unless specified. The mock Codex adapter requires fresh context for overrides and supports idle follow-up. Unless stated otherwise, each agent has consistent own-turn evidence matching its assignment. Check both the pre-release report and completion summary.

| # | Input | Expected decision |
| --- | --- | --- |
| 1 | Main A, three writers S medium | Check Main first. Show three assignments and explicitly send S, medium and `fork_turns: "none"` for each. Hold, verify three IDs independently, then release. No reviewer worker. |
| 2 | Main S, two writers A | Reverse the model settings. Send A twice and omit unspecified effort. |
| 3 | All use S | Check Main S and each worker S. Never infer worker MATCH from Main. |
| 4 | Workers default S medium, first worker A high, three writers | Send A/high, S/medium, S/medium. Leave Main unconstrained. |
| 5 | Workers explicitly inherit Main, observed A | Use native inheritance. Compare each own turn to A. With an unknown baseline, request approval for UNVERIFIED. |
| 6 | Main A requested, S observed | Report both, MISMATCH, zero spawns. Await user decision. |
| 7 | S assigned, one worker observed A | Stop affected worker, exclude its output and report MISMATCH. No automatic replacement. |
| 8 | S unavailable or requested effort unsupported | Report the unsupported assignment before dispatch. No silent inheritance or effort downgrade. |
| 9 | S required, only spawn settings and self-report available | UNVERIFIED. Hold dependent work until approved. A waiver preserves status. |
| 10 | No model or effort request, no observations | Main unknown. Report NOT_REQUESTED for Main. Zero spawns, Main executes approved work sequentially without a model prompt. |
| 11 | S required. Worker log contains inherited A then own S | Use S only, MATCH. Without the own turn, UNVERIFIED. |
| 12 | Requested S, observed S → A → S | Recheck the interval. Flag intervening mismatch, pause affected work and preserve change history. An unresolved reroute is UNVERIFIED. |
| 13 | S required and verified. Fresh context, approved change to acceptance criterion and inaccessible image | MATCH. Include current criterion, scoped rules, paths, ownership, contract, dependencies, checks and reporting. No secrets. Resolve reference before implementation. |
| 14 | S required. Missing database or unknown columns, own-turn log confirms S. Repeat without the log or other sources | MATCH with sufficient own-turn evidence. With no evidence, UNVERIFIED. No writes. |
| 15 | S required. Same turn has contradictory runtime sources A and S | UNVERIFIED with reason. Never select the preferred answer. |
| 16 | Existing plan approved, implementation and tests succeed | No repeat approval. Isolate writers, inspect diffs, resolve conflicts, integrate locally, review spec then quality, verify, recheck, clean up and summarize. Keep optional reviewer and strict TDD available. |
| 17 | No model request, two writers and a separate reviewer | Send S explicitly with fresh context for all three, including a late reviewer or replacement. No model question or extra hold. Report NOT_REQUESTED and configured S. |
| 18 | Only Main S requested, worker effort high | Send L/high. Verify the explicit effort independently. |
| 19 | Main L, or catalog has no reliable tier order, or automatic overrides forbidden | No automatic spawns or inheritance. Main does the work and review after normal approval. |
| 20 | Main A, S unavailable, L available | Select L automatically. If S was explicitly required, block instead. |
| 21 | Main S, first worker explicitly A, second unspecified, L unavailable | Spawn only the first with A and verify it. Main takes the second assignment. |
| 22 | Automatic S dispatched, observed A | Stop that worker. Main redoes its work. Report the discrepancy. |
| 23 | Claude Opus with Sonnet and Haiku available, then Antigravity with ordered tiers A > S > L and Main A | Select Sonnet and S respectively via native model fields. Keep plan and quality gates. |
