---
title: Open the screenshot after every step and confirm the expected change
impact: CRITICAL
tags: [steps, screenshots, false-pass]
---

## Check every screenshot

`device.py step` performs one action and saves a screenshot two seconds later. Open that screenshot before the next step and confirm the screen shows what the step was meant to cause. Read tap positions from a fresh full-size screenshot or from `device-use find-text`, never from memory of an earlier run.

When the screen did not change: `device-use daemon stop`, repeat the step once, and if it is still unchanged the scenario is Blocked.

**Incorrect:**

```text
step "Open the player"  → Tapped
step "Press play"       → Tapped
step "Skip 30 seconds"  → Tapped
→ all three steps passed
```

The first tap missed, so the other two landed on a different screen.

**Correct:**

```text
step "Open the player"  → open step-01.png → the player is showing
step "Press play"       → open step-02.png → the button now shows pause, time is advancing
```

**Why it matters:** `device-use` reports that a touch was sent, not that the app reacted. It can also lose its connection without an error. The screenshot is the only proof a step happened.
