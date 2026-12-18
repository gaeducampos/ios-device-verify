---
name: device-verify
description: Verify finished iOS changes on the developer's cable-connected physical iPhone or iPad — build and run from Xcode, drive each scenario on the device, check screens and logs, then optionally record evidence videos. Use ONLY when the developer asks to verify or test on the real device, or to record evidence of a change; finishing a code change never triggers it.
argument-hint: "[ticket id or short name] [what to verify]"
metadata:
  version: 1
  category: mobile
  tags: [ios, physical-device, verification, evidence, xcode]
---

# Verify on the device, then record the evidence

`Prepare → Approve → Verify → Record (optional) → Finish`

`S` is `${CLAUDE_PLUGIN_ROOT}/skills/device-verify/scripts`. Run every script from the project folder. Each take gets its own new run folder in the session's scratch folder: `RUN=<scratch>/verify/<scenario>-<verify|record>-<n>`.

| Tool | Job |
|---|---|
| Xcode plugin: `XcodeSwitchScheme`, `XcodeSwitchRunDestination`, `RunProject`, `GetConsoleOutput`, `StopProject` | build, install, launch, app logs |
| `device-use`, through `python3 $S/device.py step` | one touch, swipe, key or text entry, with a screenshot after it |
| `python3 $S/device.py start` / `stop` | screen recording with sound |
| `python3 $S/render.py` | removes private values from the logs, builds and compresses the video |
| `python3 $S/project.py workspace` | the workspace or project to open in Xcode; `check` is the generated-project gate that `setup.sh` runs |
| `python3 $S/config.py get <key>` | one value of the project's settings (`scheme`, `destination`, `notes`…) |

Scenarios are whatever the change needs. Anything a person could do on the device by hand is available through `device.py step`: the app, system screens, Control Center, Settings, other apps, deep links. This skill prescribes no fixed flows.

## Phases

### 0. Prepare

1. **Reference.** The ticket id of this work, or a short kebab-case name. Ask when two candidates conflict.
2. **Gates.** Apply `rules/pre-setup-gates.md`. A failed gate stops the run.
3. **Context.** Read `references/device-use.md` before the first tap, and the `notes` file when the settings name one: it holds what earlier runs learned about this app on this device.
4. **Scenarios.** Read the diff and the acceptance criteria. Every criterion is covered by a scenario or listed as not testable here, with the reason. Keep each under about two minutes. For each one write: name (kebab-case), starting state, steps, expected screen, expected log lines, and any device state it changes.

### 1. Approve

Show the scenario list once, ask how this run should be kept (no evidence, video, or video with logs, and in which folder), and wait, per `rules/pre-scenario-approval.md`. Approval covers the verify and record phases.

### 2. Verify

1. Save the output of `python3 $S/device.py fingerprint`.
2. `XcodeOpenWorkspace` with the path `python3 $S/project.py workspace` prints, and pass the identifier it returns to every Xcode call. Select the settings' `scheme` and `destination`, then `RunProject`. Keep its `launchSessionReference`. A build error ends the run: report it.
3. Run each scenario step by step, per `rules/run-check-every-screenshot.md` and `rules/run-device-state.md`:
   `python3 $S/device.py step $RUN "<what it does>" -- tap 400 2400`
4. Read the scenario's logs with `GetConsoleOutput` (`references/xcode-logs.md`) and compare them with the expected lines and the step times in `$RUN/steps.json`.
5. Give each scenario one result, per `rules/out-results.md`.

**Gate:** finish every scenario. If any is Fail or Blocked, or the developer wanted no evidence, go to Finish.

### 3. Record

Only when every scenario passed and the developer asked for evidence of this run. Follow `rules/out-evidence.md` exactly; its order matters.

### 4. Finish: always, also after a failure

1. `python3 $S/device.py stop $RUN` if a recording is still running, then `StopProject`.
2. Restore the device, per `rules/run-device-state.md`.
3. Report, per `rules/out-results.md`.
4. Offer to add new app-specific findings (positions, traps) to the `notes` file, when the settings name one.

## Rules

Apply every rule; `rules/index.md` lists them by section. Each file states the rule, a wrong and a right example, and why it matters.

| Rule | File | Impact |
|---|---|---|
| Setup gates, fail closed | `rules/pre-setup-gates.md` | CRITICAL |
| Scenario approval before touching the device | `rules/pre-scenario-approval.md` | CRITICAL |
| Check every screenshot | `rules/run-check-every-screenshot.md` | CRITICAL |
| Confirm and restore device state | `rules/run-device-state.md` | HIGH |
| Results and the report | `rules/out-results.md` | HIGH |
| Evidence recording | `rules/out-evidence.md` | HIGH |
| Boundaries | `rules/safe-boundaries.md` | CRITICAL |

## References (load on demand)

| Topic | File |
|---|---|
| Finding where to tap; failures that look like success | `references/device-use.md` |
| Console output, launch references, healthy noise | `references/xcode-logs.md` |
| Recorder, renderer, modes and their options | `references/recording.md` |
| Every settings key, with an example | `assets/templates/settings.json` |

## Examples

**Trigger.** "Verify DES-123 on my iPhone." Start at Prepare: run the gates, write scenarios from the diff and the ticket, show the list and wait.

**Trigger.** "Record evidence of the new download button." Same flow; the request already says evidence is wanted, so ask only which kind and where. Recording still happens only after every scenario passes.

**Not a trigger.** "I finished the download button." Finishing a change never starts a device run. Say that device verification is available.

**Not a trigger.** "Fix the crash you found on the phone." This skill reports; fixing is ordinary development work.

**Not a trigger.** "Test this on the simulator." Use the Xcode plugin's simulator tools.

## Troubleshooting

| Error | Cause | What to do |
|---|---|---|
| `BLOCKED: this project is not set up yet` | no settings file for this project | run `/ios-device-verify:setup` |
| `FAIL  … is not generated`, `… changed after the … project was generated`, `… is not in the generated … project` | a Tuist or XcodeGen project is missing or older than its manifest or its files | relay the line; run the generate command it names only when the developer agrees, then the check again |
| `FAIL  several generated projects are below …` | the repository holds more than one app | run `/ios-device-verify:setup` to record the `workspace` |
| `FAIL  the scheme '…' now installs …, but the settings say …` | the scheme's configuration or bundle id changed since setup | run `/ios-device-verify:setup` |
| `FAIL  device not ready` | cable, lock, trust, or `device-use` not seeing physical devices | relay the line; if the device is connected and unlocked, see `references/device-use.md`, "Device not listed as ready" |
| "Tapped", but the screenshot is unchanged | `device-use` lost its connection | `device-use daemon stop`, retry the step once, then Blocked |
| `No unfiltered GetConsoleOutput result for launch …` | the log call was filtered, or made in another session | call it again with `tailLimit: 5000` and no filters, or pass `--console <file>` |
| `… does not fit in N MB and stay readable` | the scenario is too long for the size limit | split it into two scenarios |
| `ERROR … access was refused` from the recorder | the terminal app has no Camera or Microphone access | the developer allows it in System Settings > Privacy & Security |
