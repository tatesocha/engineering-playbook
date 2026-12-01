# Security

## Reporting a vulnerability

Report it privately through GitHub's private vulnerability reporting: the **Security** tab of this repository, then **Report a vulnerability**. Do not open a public issue. If that button is not there, open an issue that says only that you have a security report and how to reach you, with no details.

Expect an acknowledgement within 3 working days and a fix or a decision within 30 days.

## Scope

In scope: the scripts in `skills/bug-hunt/scripts/` and `scripts/`, the plugin manifests, and the CI workflow. For example: a crafted repository that makes `map_surface.py` print a secret, follow a symlink out of the repo, or run a command; or a lockfile that makes `dep_audit.py` send anything beyond package names and versions.

Out of scope: findings in the made-up, deliberately vulnerable code under `skills/bug-hunt/examples/sample-app/`; the content of the policies.

## What the scripts promise

- `map_surface.py` is read-only, uses the standard library only, does not follow symlinks, refuses refs that look like options, and never prints a matched line.
- `dep_audit.py` reads lockfiles only and sends nothing but package names and versions to the npm and PyPI advisory services; `--offline` sends nothing.
- Neither runs code from the repository it reads.
