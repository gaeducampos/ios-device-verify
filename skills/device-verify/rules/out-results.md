---
title: Give each scenario one result with its proof, and report the whole run
impact: HIGH
tags: [results, report]
---

## Results

| Result | Meaning |
|---|---|
| **Pass** | the screen **and** the logs match what was expected, no new error from the app, and it is still running |
| **Fail** | the app did something else. Keep the step, screenshot, log lines and likely cause with `file:line` |
| **Blocked** | the tools failed (`BLOCKED:` output, or a step that changed nothing after one retry) |

Finish every scenario before deciding what comes next. A Blocked scenario is never reported as Pass or Fail.

## The report

- a table of scenarios with the result and the proof for each (screenshots, log lines, video)
- full absolute paths and sizes of the evidence files
- for a failure: the step, what was expected, what happened, the log lines and the likely cause
- criteria that were not tested, and anything unexpected seen on the way
- what changed on the device (installed build, app data, settings) and what was restored
- what Xcode is left set to (scheme and destination)

**Incorrect:**

```text
All good on device, 3 scenarios verified.
```

**Correct:**

```text
| Scenario        | Result  | Proof                                             |
| open-library    | Pass    | step-03.png; "Screen event: Library" at 14:02:11  |
| offline-search  | Fail    | step-07.png shows a spinner; expected the cached list. `<-- ERROR` at 14:03:40. Likely SearchService.swift:88 |
| delete-download | Blocked | tap on "Remove" changed nothing twice             |
```

**Why it matters:** the developer acts on the report without having watched the run. A result without its proof has to be verified again by hand.
