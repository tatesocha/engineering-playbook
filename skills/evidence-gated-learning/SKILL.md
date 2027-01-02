---
name: evidence-gated-learning
description: Improve repeated engineering work or agent instructions from observed friction using bounded candidates, fixed held-out comparisons, independent review and versioned evidence, without expanding authority or relaxing release gates.
---

# Evidence-gated learning

Date reflected: 1 January 2027.

Use when the same defect, false hold, excessive review, repeated instruction or avoidable delay appears in routine work. Improve the workflow, not the agent's authority. This skill is optional guidance, not an installed hook, automated policy editor or approval.

## Find the root cause

- Record actual friction by task and revision: reason, occurrence count, elapsed time, review time, cost, escaped defect, and the evidence that changed the decision. Separate legitimate safety holds from needless duplicate work.
- Read the existing instructions, implementation, logs, and decision record before proposing a change. Fix predictable failures in design or code first; enforce repeatable invariants in deterministic checks; use prose only for judgment that cannot be expressed in code.
- Prove one representative task manually at the actual entry point, including the expected outcome and failure control. Turn a confirmed defect into a fail-first regression, property test, and equivalent-path audit under the [bug lifecycle](../../practices/bug-lifecycle.md).
- Define the task, condition, standard, deadline and finite compute budget. Keep ordinary cold-path fixes simple; for hot paths, measure the resource floor, profile, and keep only verified gains.
- For stateful workflows with important ordering or revision invariants, consider a bounded [executable model and actual trace replay](../../practices/testing.md#executable-models-for-stateful-workflows-optional). Model proof is not application proof; retain counterexamples and existing behavior-review requirements.
- Use one owner per task. Assign specialists to separable work, an independent reviewer to the exact candidate, and a grader who cannot see the treatment. Parallelize independent work only. Report checkpoints and blockers through the existing record rather than opening a second queue.

## Compare one candidate

1. Write a small hypothesis and a reversible candidate; freeze baseline revision, inputs, rubric, exact environment and test inventory before running. Keep the prior rule available for rollback.
2. Separate exploratory cases from held-out cases. Include ordinary success, valid hold, missing evidence, changed object, stale receipt, failure recovery and boundary-specific checks. Keep case identity and the expected outcome fixed. Never train or tune on the held-out result.
3. For an instruction-only change, use [blinded paired comparisons](../../practices/testing.md#blinded-paired-instruction-comparisons-optional), with the same tools, code, scope, model, reset conditions and rubric in both arms; use the existing [paired manifest](../../templates/paired-evaluation-manifest.json) and [receipt](../../templates/paired-evaluation-receipt.json). Record held, failed and missing trials in the planned denominator. Run the existing validator from the repository root:
   ```bash
   python3 -I scripts/validate_evaluation.py manifest.json receipt.json --expected-manifest-sha256 <frozen-sha256> --paired-comparison
   ```
4. Predeclare the minimum quality, maximum allowed degradation and zero critical failures; measure cost per accepted task, elapsed time, human review minutes and actual outcome. If behavior or mechanics changed, compare the actual application before and after with equivalent conditions rather than calling it an instruction-only test. Use a feature-to-verification map: entry point, input, expected effect, independent readback, and remaining boundary.
5. Keep negative results. A cheaper or faster candidate with poorer acceptance, unauthorized behavior or missing evidence is held. Stop when the budget ends or evidence stops improving; preserve the current working baseline.

## Status is not authority

| State | Meaning and allowed next step |
|---|---|
| `CHECKS_PENDING` | Required checks are identified but not complete; run only already authorized checks. |
| `HOLD_INCOMPLETE` | Missing, failed, stale, inconsistent or unverified evidence; repair the evidence gap or obtain required authority. No merge or release. |
| `READY_FOR_INDEPENDENT_REVIEW` | Exact candidate and planned evidence are complete and quality criteria met; a separate reviewer must assess them. Not authority to merge, publish or deploy. |
| `APPROVED_CHANGE` | Independent review, exact revision and all required checks meet the repository policy; any required owner authorization is separately recorded. This status does not mean a release occurred. |
| `VERIFIED_RELEASE` | An authorized release actually occurred, exact artifact identity is established, independent readback matches expected outcome, and any unverified boundary is explicitly held. |

A validator's COMPLETE result establishes receipt consistency only. It does not authenticate reviewer independence, actual execution, permission or release. If a scope, object, revision, environment or approval changes, re-evaluate it. A new learning candidate never skips existing [merging and production](../../practices/merging-and-production.md) requirements, security checks, access controls, data rights, external commitments, spend approval or user consent. Low-risk reversible exploration may proceed when already authorized; release gates and actual outcome checks do not become optional because the experiment passed. Do not permit an agent to modify its own permissions or promote its own candidate.

## Promote and measure

- Record one learning candidate in the existing [decision record](../../templates/decision-record.md), optionally using the [review packet](../../templates/learning-candidate.md). Record the hypothesis, source/provenance, exact candidate, expected impact, observed result, negative results, reviewer decision and rollback. Keep task and result records private unless explicitly cleared for publication.
- Independent reviewers verify the frozen receipt, quality and actual application boundaries. The responsible owner decides product intent or any required authority question. Promote only the reviewed revision after required approvals; preserve prior version and verify the installed rule and subsequent real-work outcome.
- Feed observed review time, regression, quality and delivery results back into a bounded next candidate. Revert measured regression; never silently rewrite guidance based on anecdote or self-rating. Do not turn lessons into universal instructions without evidence of generalization.
- Carry the existing [evidence contract](../../practices/evidence-contract.md) and [cross-tool checkpoint contract](../../practices/agent-harness.md#cross-tool-checkpoint-contract) into the next task. No new tracker or authority is implied.

## Across disciplines

- [Research and content](https://github.com/tatesocha/content-research-playbook): sources and claims feed experiments; only approved public evidence feeds content packs. Distinguish prepared assets, actual distribution, independently measured results, and the next hypothesis. Draft preparation does not authorize publication.
- [Design](https://github.com/tatesocha/design-skills): retain interaction and visual review evidence, including accessibility and motion; measure actual behavior against the intended experience before changing reusable guidance.
- [Product decisions](https://github.com/tatesocha/product-management-playbook/blob/main/docs/decision-contract.md): retain the decision, accountable owner, outcome and next hypothesis without creating a duplicate queue.
- The [operational data workflow](../operational-data-workflow/SKILL.md) addresses data handoffs and lineage; [bug hunt](../bug-hunt/SKILL.md) covers authorized review. This skill addresses workflow improvement, not a new evaluator or deployment mechanism.

## Public references

Reference approaches, not dependencies or copied instructions:

- [brainmaxxing](https://github.com/poteto/brainmaxxing): iterative lessons from agent workflows.
- [EvoSkill](https://github.com/sentient-agi/EvoSkill): skill improvement driven by evaluation feedback.
- [coder_eval](https://github.com/UiPath/coder_eval): comparing coding-agent behavior with reproducible evaluation.
- [autoresearch](https://github.com/karpathy/autoresearch): bounded iterative experiments and retained results.
- Lauren Tan's [AI engineer interview](https://poteto.fyi/en/interviews/how-a-spacex-ai-engineer-builds-a-team-of-ai-agents/), [AI Engineer talk](https://ai.engineer/code/2026/talks/lauren-tan), [verification guide](https://github.com/cursor/plugins/blob/main/pstack/docs/guide/06-verify-and-ship.md), and [trust framework](https://poteto.fyi/en/prompts/the-inverse-pyramid-of-trusting-agents/): specialist coordination, protecting human judgment and repeatable, application-level proof. Evaluate applicability rather than importing an entire system.

No reference grants installation or execution permission.
