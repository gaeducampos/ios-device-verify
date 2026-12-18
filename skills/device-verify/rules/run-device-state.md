---
title: Confirm every device-state change on a screenshot, and put it back at the end
impact: HIGH
tags: [device-state, network, restore]
---

## Device state

A scenario may change anything a person could change by hand: airplane mode, Wi-Fi, permissions, appearance, language, app settings. For each change:

1. Make it with ordinary steps.
2. Count it as done only when a screenshot shows the new state in the place that owns it, such as Control Center for the network.
3. Write down what it was before.

In Finish, put every changed setting back and confirm that on a screenshot too, unless the developer asked for it to stay. Say in the report what was changed and what was restored.

**Incorrect:**

```text
step "Turn on airplane mode" → Tapped. The status bar shows no Wi-Fi icon, so the device is offline.
```

The status bar is unreliable while recording, and Wi-Fi can stay on in airplane mode.

**Correct:**

```text
step "Open Control Center"      → airplane off, Wi-Fi on
step "Turn on airplane mode"    → airplane button orange, Wi-Fi button grey
… scenario …
step "Turn off airplane mode"   → airplane off, Wi-Fi blue again
```

**Why it matters:** an offline test that was really online passes for the wrong reason, and a phone left in airplane mode is a problem the developer finds hours later.
