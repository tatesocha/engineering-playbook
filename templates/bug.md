---
name: Bug
about: Something behaves differently from what it should
labels: "type: bug"
---

**Symptom:** <!-- what happens, in one line -->

**Expected:** <!-- what should happen -->

**Surface:** <!-- app, web, function, worker, job; screen or route -->

**Seen on:** <!-- commit SHA, build number or deploy, device and OS if it matters -->

**Repro:**
```
<!-- exact steps or commands; test data only, never customer data or secrets -->
```

**Root cause:** <!-- filled in at the fix: the assumption that was wrong, in one line; groups the bug into a family -->

**Owner:** <!-- one person or agent -->

<!-- Closes only when: the fix is merged, the identical repro failed on the original revision/build and passed on the fixed revision/build,
     both exact source and applicable artifact identities and the comparable conditions are recorded,
     a property test pins the failing input,
     and any step only a device can run is listed with an owner instead of counted as passed. -->
