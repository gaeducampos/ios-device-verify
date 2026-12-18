---
title: Show the scenario list once and wait for approval before touching the device
impact: CRITICAL
tags: [approval, scenarios, real-data]
---

## Scenario approval

Before the first build or tap, show one list and wait for the developer's answer. In it:

- every scenario with its steps and expected result, and every acceptance criterion that is not covered, with the reason;
- a mark on each scenario that changes real data (purchase, deletion, sign-out, account changes) or a device setting outside the app (network, permissions, system settings). Those run only when the developer approves them by name;
- that the run replaces the app's build on the device, and the evidence mode;
- any state you cannot reach through the app's own screens, such as a different signed-in account: ask the developer to prepare it.

Approval covers the verify and record phases. A scenario added later needs its own approval.

**Incorrect:**

```text
Scenarios: open library, delete a download, check the empty state. Starting now.
```

**Correct:**

```text
1. open-library            opens My Library, expects 12 titles
2. delete-download  ⚠ changes real data: removes the downloaded file of "…"
3. empty-state             needs an account with no titles: please sign in to one, or skip
The run replaces the installed build. Evidence: video+logs.
Approve all, or name the ones to run.
```

**Why it matters:** the device holds the developer's real app data, often against a production backend. They decide what may change on it.
