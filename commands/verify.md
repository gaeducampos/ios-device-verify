---
description: Verify a change on the connected iPhone or iPad, with optional evidence videos
argument-hint: "[ticket id or short name] [what to verify] [off|video|video+logs]"
---

# /ios-device-verify:verify

Verify on the physical device: **$ARGUMENTS**

1. Follow the `device-verify` skill from its Prepare phase. Read it first; it is the full contract.
2. Take the reference and the scope from the arguments. An evidence mode named there (`off`, `video`, `video+logs`) wins over the project's settings for this run. With no arguments, verify the current branch's changes and ask for a reference.
3. Show the scenario list and wait for approval before building or touching the device.
4. End with the skill's report.
