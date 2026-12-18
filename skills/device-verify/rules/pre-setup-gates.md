---
title: Run the setup check and stop on any failed gate
impact: CRITICAL
tags: [preflight, tools, device]
---

## Setup gates

`bash $S/setup.sh`, run from the project, must exit 0 before anything else. It checks Xcode, the three compiled tools, `device-use`, the project's settings, the device (connected, unlocked) and free disk space.

- Relay each `FAIL` line to the developer as written: it says what to do.
- "This project is not set up yet" means run `/ios-device-verify:setup`, then the check again.
- Then read the evidence mode: `python3 $S/config.py get evidence.mode` gives `off`, `video` or `video+logs`. A mode the developer names in the request wins for this run.

**Incorrect:**

```text
FAIL  the device is locked or unreachable: unlock it
→ continue anyway; the first tap will probably wake it
```

Every later step then fails or, worse, lands on the lock screen and is read as an app problem.

**Correct:**

```text
FAIL  the device is locked or unreachable: unlock it
→ tell the developer, wait, run setup.sh again, continue only on exit 0
```

**Why it matters:** a result from a run that started on broken tooling says nothing about the app. One honest stop costs less than a report of failures nobody can reproduce.
