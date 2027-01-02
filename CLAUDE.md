# Instructions for this repository

A public playbook: Markdown policies, case studies, and portable engineering skills. No product code.

## Before handing back any change
- Run `python3 -I scripts/check_links.py` and `python3 -m unittest discover -s tests -t .`. Quote both results.
- Run `claude plugin validate .` after touching `.claude-plugin/` or `skills/`.

## Content rules
- Markdown only, so pages render on GitHub. Diagrams are Mermaid blocks, not HTML or images.
- Every document carries a `Date reflected:` line. Update it, or add a dated note, when a rule changes.
- Never publish findings, file paths, or secrets from a private repository here. Bug-hunt reports live in `~/.bug-hunt/`, never in this repo, because this repo is public.
- No private links (claude.ai artifacts, private PRs), customer data, or internal metrics. A measure is named with its source; a count is published only once verified.
- Rules carry their reason on the same line.

## Versions
- Any change under `skills/` bumps the version in both `.claude-plugin/` manifests and adds an entry at the top of `CHANGELOG.md`, because installed plugins only update when the version changes. `tests/test_skill_structure.py` checks the three agree.

## Evidence-gated learning skill
- Date reflected: 1 January 2027. For recurring friction, workflow/rule improvement and paired validation, use [skills/evidence-gated-learning/SKILL.md](skills/evidence-gated-learning/SKILL.md). Never let faster execution or a structural receipt waive independent review, required checks or authority.

## Operational data workflow skill
- For cross-system imports, reconciliation, durable event handoffs, independent readback or evidence-bound learning comparisons, read [skills/operational-data-workflow/SKILL.md](skills/operational-data-workflow/SKILL.md). The skill reuses existing evidence records, and neither references nor this routing grant dependency or execution permission.

## Bug-hunt skill
- Every bug class the map script emits (`RULES` in `skills/bug-hunt/scripts/map_surface.py`) has a checklist in `skills/bug-hunt/classes/<class>.md` and a row in the SKILL.md class table. `tests/test_skill_structure.py` enforces this.
- The scripts stay standard-library only and read-only. `map_surface.py` never prints a matched line, because its output goes into reports. `dep_audit.py` sends only package names and versions.
- `examples/sample-app/` is deliberately vulnerable and made up. When a script changes, `tests/test_sample_run.py` must still pass, and `examples/sample-report.md` is updated if a cited line moves.
- Content adapted from Claude-BugHunter keeps the credit line in SKILL.md. Nothing from it is copied verbatim.
