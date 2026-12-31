# Incidents

What counts as an incident, who acts, and how it is written up.

Status: approved by the owner on 24 December 2026. Date reflected: 1 December 2026. Severity levels and timings follow a runbook already in use on one of the products.

## Severity

| Level | Means | Examples |
|---|---|---|
| SEV1 | Data loss, a privacy or security leak, or nobody can sign in or pay | Personal data exposed, a leaked live key, a migration that lost rows |
| SEV2 | A core flow is broken for many users | Uploads fail for everyone, a deploy serves errors |
| SEV3 | One user, a workaround exists, or cosmetic | A layout bug, one account stuck |

When unsure, pick the higher level and lower it later.

## Steps

1. **Detect.** From an alert, a user, an agent, or a failed probe. Note the time.
2. **Triage within 10 minutes.** Set the severity and one owner. The owner leads until it is closed.
3. **Tell the owner at once for SEV1 and SEV2,** with what users see, since when, and what is being done. A personal-data leak is reported to the owner the same day it is suspected, not when it is confirmed.
4. **Contain before fixing.** Roll back ([deploy and rollback](deploy-and-rollback.md)), turn the flag off, revoke the key ([secrets](secrets.md)), or take the surface down. Containment is reversible; fixes can wait for a test.
5. **Fix through the normal path.** A tracked item, a failing repro, a pull request under the risk tiers. An incident does not skip review for anything beyond containment.
6. **Verify** on the live service, and say what could not be verified.
7. **Write the postmortem** within 3 working days for SEV1 and SEV2, from [the template](../templates/postmortem.md). Blameless: name the gap, not the person.

## What agents may do alone

- Detect, triage, gather facts, open the tracked item, and draft the postmortem.
- Contain only with a step the owner pre-approved for that surface (a named rollback command, a flag flip). Anything else that changes production waits for the owner.

## Drills

Run a written drill for each product before launch and once a quarter after: pick one scenario (leaked key, bad migration, deploy that serves errors, third-party outage), walk the steps, and fix what the walk shows is missing.

## Close the corrective action with outcome evidence

Date reflected: 30 December 2026. Record the initiating observed condition separately from contributing factors and the reproduced root cause. Keep the original affected population/impact definition and evidence, scoped fix owner and exact released artifact. A corrective action does not prove recurrence was eliminated merely because the action item closed: choose a comparable post-release exposure window and relevant denominator in advance, independently check the original symptom and the invariant, and report recurrent events, missing observations and any remaining hold. Preserve the historical receipt and distinguish a local reproof, verified release observation and sustained customer outcome.

The [Google SRE Workbook discussion of postmortem trend analysis](https://sre.google/workbook/postmortem-analysis/) is a useful reference for looking across comparable incidents without equating symptoms with causes. This playbook uses its own incident records and evidence fields; no third-party template or diagram is copied.
