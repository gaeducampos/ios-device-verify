---
title: Run the setup check and stop on any failed gate
impact: CRITICAL
tags: [preflight, tools, device]
---

## Setup gates

`bash $S/setup.sh`, run from the project, must exit 0 before anything else. It checks Xcode, the three compiled tools, `device-use`, that a Tuist or XcodeGen project is generated and current, the project's settings, the device (connected, unlocked) and free disk space.

- Relay each `FAIL` line to the developer as written: it says what to do.
- A `FAIL` about a generated project names the generate command. Run it only when the developer agrees: some projects generate through their own script, and regenerating reloads the project in Xcode. Then run the check again.
- Run the check again before `RunProject` whenever a file was added or a manifest changed since it last passed.
- "This project is not set up yet" means run `/ios-device-verify:setup`, then the check again.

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
