---
description: Verify a change on the connected iPhone or iPad, with optional evidence videos
argument-hint: "[ticket id or short name] [what to verify]"
---

# /ios-device-verify:verify

Verify on the physical device: **$ARGUMENTS**

1. Follow the `device-verify` skill from its Prepare phase. Read it first; it is the full contract.
2. Take the reference and the scope from the arguments. If they already say how to keep the run (no evidence, `video`, `video+logs`, a folder), don't ask that again. With no arguments, verify the current branch's changes and ask for a reference.
3. Show the scenario list, ask how this run should be kept, and wait for approval before building or touching the device.
4. End with the skill's report.
