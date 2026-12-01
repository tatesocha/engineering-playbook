# Changelog

The plugin version in `.claude-plugin/plugin.json` and `marketplace.json` follows this file. Installed copies update when the version changes, so every change to `skills/` bumps it here.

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
