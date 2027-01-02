# Changelog

The plugin version in `.claude-plugin/plugin.json` and `marketplace.json` follows this file. Installed copies update when the version changes, so every change to `skills/` bumps it here.

## 1.4.0 (2027-01-01)

- Add evidence-gated learning skill and private review-packet template. Reuse existing paired evaluation and verification contracts, with explicit review and actual release boundaries. Connect research/content, design and product decisions; references only, with no hooks, permission changes or dependency installs.

## 1.3.0 (2026-12-28)

- Documentation update, 2026-12-30: focus the README on accountable multi-agent engineering, preserve the prior complete reference, add a measured public 30-day baseline, and clarify before/after artifact identity and portable merge authorization. No plugin behavior change. A real owner-reported publication correction is recorded as a bounded product case; delivery, performance measurement and postmortem references extend existing practices.

- Add operational data workflow skill, native-versus-candidate adoption receipt and companion practice for data contracts, durable event handoff, lineage and frozen evaluation. References only; no additional packages or external effects.

## 1.2.0 (2026-12-22)

- Bug hunt: proof as an attack beside a control, with a verdict of proven, disproven, inconclusive, or not run; inconclusive never counts as safe (gate question 6, report template, sample report).
- Bug hunt: optional live check on a test copy the owner controls (phase 8): fake data, a fixed host list, a request limit, never production. The hunt itself stays read-only.
- Bug hunt: a blind second pass for LARGE repos and MEDIUM repos with data or money surfaces, a stopping rule of two passes with no new High or Critical, and a fresh review of dismissals that upholds, narrows, overturns, or leaves each one unresolved.
- Bug hunt: `llm` checklist item for shared memory between agents and runs.
- Practices: agent harness rule 7, shared memory has named writers.

## 1.1.0 (2026-12-01)

- Bug hunt: `infra` class and map rules for Dockerfiles, Fly, Modal, Cloudflare, Supabase, and EAS config.
- Bug hunt: `dep_audit.py`, advisory lookup for npm and PyPI lockfiles through the registries' own services; `--offline` mode.
- Bug hunt: a made-up sample repo, its finished report, and a test that holds the report to the code.
- Templates: PR, bug, starter `CLAUDE.md`, decision record, postmortem, Dependabot config.
- Practices (drafts): deploy and rollback, incidents, secrets, dependencies, testing.
- Repo: SECURITY.md, this changelog, Dependabot for the CI actions.

## 1.0.0 (2026-12-01)

- Bug hunt skill: procedure, seven-question gate, 12 class checklists, report template, `map_surface.py`.
- Playbook reorganized into `practices/` and `case-studies/`; link checker and tests in CI; MIT licence.
