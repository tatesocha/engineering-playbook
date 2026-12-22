# Agent harness

The parts around a model run that decide what it costs and what can go wrong: which model each step uses, who reviews the work, what a plan may spend, when a run may go unattended, where each step's instructions live, and what gets logged.

Status: design decisions, not yet proven in use. Date reflected: 21 December 2026; rule 7 added 22 December 2026. When rules 1 to 6 were written, spend caps with one model step at a time were in use, the fresh reviewer was built but switched off, and the other four rules were designs. Rule 7 is a design. Each rule names the outside evidence it rests on. Revisit each one once it has measured runs behind it.

## Rules

1. **Measure before choosing models.** Record each step's cost (tokens in, out, and read from cache, the bill, and wall-clock time) before deciding which model runs it, because a token mix that is assumed is not a measurement, and the step that reads the most (usually the one that plans and coordinates) sets most of the cost. Count the whole run, helpers included, and time as well as money, since handing work to helpers can make a run slower. Choose the cheapest setup that gets the answer right, checked over repeated runs, not one.
2. **A fresh session reviews the work, at most twice per plan.** The reviewer is a new session that did not write the change, reads the change and its standard, and reports findings to the author; it does not edit. Twice is the limit so review cannot loop and its cost stays bounded. A fresh session of the same model is enough for code: a 2026 study found it did as well as a second model family on code, while a second family helped more on documents. A model review is a check, never the owner's approval ([merging and production](merging-and-production.md#merging)).
3. **Hard spend limits.** Every plan has a cap set before it starts. The cap is checked before each model step, and the run stops at the cap instead of going past it. Model steps run one at a time per workspace, because steps already in flight each spend before any of them reports, so parallel steps can overrun a cap that each one checked.
4. **Overnight and other unattended runs need five things first:** a written spec, a sandbox with no production credentials, a cost cap, a wall-clock limit, and a validation harness that was tested before the run, because nobody is there to stop a loop and a night's output is too large to review line by line. A watchdog wakes a person only on completion, a cap or time limit reached, or a run that has stopped making progress.
5. **One skill file per step.** Each step's instructions live in its own skill file (the `SKILL.md` format), versioned in the repository and changed through a pull request like code. A new skill is drafted only from runs that worked and is checked by a person before use, because a skill written from a failed run teaches the failure.
6. **Tracing logs ids and numbers, never content.** Each span records the run, step, model, token counts, cost, duration, and outcome, tagged by workspace. No prompts, outputs, file contents, or user data, because traces are kept longer and read by more people than the data they describe.
7. **Shared memory has named writers.** Notes that agents share, or that one run leaves for the next, record who wrote each note and from what source, and the reader checks that record instead of trusting it. Only named agents and the owner write notes a later run follows as instructions; text that came from a user, a web page, or a tool result is stored as data. A note that would raise a priority, skip a check, or call a tool is flagged for a person. One planted note can steer every run that reads it after, so a check on the way in is cheaper than finding the damage later. Signing each note is one way to record its writer; it protects only if every write is required to carry a signature that is checked, not just able to.

## Sources

- [Anthropic: how we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system) (2025): how the coordinating agent drives token use.
- [OpenRouter: subagents](https://openrouter.ai/blog/tutorials/subagents/) (December 2026): measure cost per task across the whole run, test whether a small model alone is enough, count time as well as cost.
- [Two agents, one night, 158 million tokens](https://community.openai.com/t/two-agents-one-night-158-million-tokens-what-it-cost-and-what-we-are-fixing/1398068) (September 2026): where an overnight run's tokens went, and the watchdog and per-stage workers it led to.
- [When does a second model help? Cross-model review in LLM verification](https://arxiv.org/html/2610.01471v2) (October 2026): fresh-session review on code versus cross-model review on documents.
- [Pentest Swarm AI: hardening the swarm against memory injection](https://github.com/Armur-Ai/Pentest-Swarm-AI/blob/main/docs/security/swarm-hardening.md) (AGPL-3.0, read for ideas only): planted findings in shared agent memory, per-write signatures, and the follow-up to require them on every write.
- [Thoughtworks Technology Radar: unattended overnight agentic builds](https://www.thoughtworks.com/radar/techniques/unattended-overnight-agentic-builds) (Trial): the sandbox, spec, and tested validation harness it requires first.

## Related

- [Agent workflow](agent-workflow.md): the steps these rules sit around, the owner's queue, and scheduled runs.
- [Instruction files](instruction-files.md): what goes in a skill file versus the repository's instructions.
