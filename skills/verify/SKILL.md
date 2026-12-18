---
name: verify
description: Verify finished iOS changes on the developer's cable-connected physical iPhone or iPad — build and run from Xcode, drive each scenario on the device, check screens and logs, then optionally record evidence videos. Use ONLY when the developer asks to verify or test on the real device, or to record evidence of a change; finishing a code change never triggers it.
argument-hint: "[ticket id or short name] [what to verify]"
---

# Verify on the device, then record the evidence

Two stages: verify every scenario first; record only when all of them pass and evidence is on.

| Tool | Job |
|---|---|
| Xcode plugin: `XcodeSwitchScheme`, `XcodeSwitchRunDestination`, `RunProject`, `GetConsoleOutput`, `StopProject` | build, install, launch, app logs. Logs keep coming in airplane mode, over the cable |
| `device-use`, through `device.py` | taps, swipes, typing, screenshots. Its own skill, `device-use:device-use-cli`, explains every command and error |
| `iphone-record`, through `device.py` | records the screen with sound |
| `render.py` | removes private values from the logs, then builds and compresses the video |

`S` is `${CLAUDE_PLUGIN_ROOT}/scripts`. Run every script from the project folder. Each take gets its own new run folder in the session's scratch folder: `RUN=<scratch>/verify/<scenario>-<verify|record>-<n>`.

The app, the device and the evidence choices come from the project's settings, written by `/ios-device-verify:setup` and kept outside the repository. `python3 $S/config.py get <key>` reads one value (`scheme`, `destination`, `evidence.mode`, `notes`…).

Read `references/device.md` before the first tap, and the `notes` file when the settings name one: it holds what earlier runs learned about this app on this device.

Scenarios are whatever the change needs. Anything a person could do on the device with their hands is available through `device.py step`: system screens, Control Center, Settings, other apps, deep links. The scenario decides; this skill prescribes no fixed flows.

## 0. Prepare

1. **Reference.** The ticket id of this work, or a short kebab-case name. Ask when two candidates conflict.
2. **Tools.** `bash $S/setup.sh` must exit 0. Relay each `FAIL` line the developer has to act on, such as unlocking the device. If it says the project is not set up, run `/ios-device-verify:setup` first.
3. **Evidence mode.** `python3 $S/config.py get evidence.mode` gives `off`, `video` or `video+logs`. A mode the developer names in the request wins for this run.
4. **Scenarios.** Read the diff and the acceptance criteria. Every criterion is covered by a scenario or listed as not testable here, with the reason. Keep each under about two minutes. For each one write: name (kebab-case), starting state, steps, expected screen, expected log lines, and any device state it changes (network, permissions, system settings).
5. **Gate: show the list once and wait for approval.** In it:
   - mark every scenario that changes real data (purchase, deletion, sign-out, account changes) or a device setting outside the app; those run only when approved by name;
   - say that the run replaces the app's build on the device, and name the evidence mode;
   - if a scenario needs a different signed-in account or other state you cannot reach through the app's own screens, ask the developer to prepare it. Signing in is the developer's step: never type a password.

   Approval covers both stages.

## 1. Verify

1. Save the output of `python3 $S/device.py fingerprint`.
2. Select the settings' `scheme` and `destination` in Xcode, then `RunProject`. Keep its `launchSessionReference`. A build error ends the run: report it.
3. Run each scenario:
   - `python3 $S/device.py step $RUN "<what it does>" -- tap 400 2400` performs one `device-use` action and saves a screenshot. **Open that screenshot before the next step** and confirm the expected change; "Tapped" alone proves nothing.
   - A step that changes device state, such as airplane mode, counts as done only when a screenshot shows the new state.
4. Read the scenario's logs with `GetConsoleOutput`, and compare them with the expected lines and the step times in `$RUN/steps.json`.

Give each scenario one result:

| Result | Meaning |
|---|---|
| **Pass** | the screen **and** the logs match what was expected, no new error from the app, and it is still running |
| **Fail** | the app did something else. Keep the step, screenshot, log lines and likely cause with `file:line` |
| **Blocked** | the tools failed (`BLOCKED:` output, or a tap that changed nothing). Run `device-use daemon stop` and retry once before settling on this |

**Gate:** finish every scenario. If any is Fail or Blocked, or the evidence mode is `off`, go to stage 3.

## 2. Record: only when every scenario passed and evidence is on

Run `fingerprint` again. If it differs from stage 1, the code changed: return to stage 1.

For each scenario, in exactly this order:

1. `python3 $S/device.py start $RUN`. It waits for the recording to begin, then reconnects device-use.
2. `RunProject`, so this scenario has its own log.
3. Reach the starting state, adding `--setup` to those steps so they stay out of the video.
4. Run the same steps as in stage 1, still checking every screenshot. Labels appear in the video, so write them as short actions: "Search for Christmas (offline)".
5. Mode `video+logs` only: `GetConsoleOutput` with this launch's `launchSessionReference`, `tailLimit: 5000` and **no filters**, after the last step. `render.py` finds that result in this session's transcript by itself.
6. `python3 $S/device.py stop $RUN`.
7. `python3 $S/render.py $RUN --ref <reference> --name <scenario>`, plus `--launch <launchSessionReference>` in `video+logs` mode. Add `--from-launch` when the launch itself is being shown, and `--focus <name>` when one of the settings' `logs.focus` formats is turned on in the app: it keeps heavy logs readable.
8. Open one frame from the middle of the video (`~/Library/Caches/ios-device-verify/bin/sheet <out.png> <video> <second>`) and check that the device, the action and the logs belong to the same moment.

A take that goes wrong is redone once in a new run folder. If it goes wrong again, the scenario becomes Fail or Blocked.

`render.py` guarantees each video is under the size limit and in the evidence folder, and prints the final paths. Raw recordings stay in the scratch folder. Leave the rendered files as they are: re-compressing them with another tool can drop the sound.

## 3. Finish: always, also after a failure

1. `python3 $S/device.py stop $RUN` if a recording is still running, then `StopProject`. Return every device and app setting you changed to how it was (network back on, for one), confirmed on a screenshot, unless the developer asked for it to stay.
2. Report:
   - a table of scenarios with Pass, Fail or Blocked, and the evidence for each
   - full absolute paths and sizes of the files
   - for a failure: the step, what was expected, what happened, the log lines and the likely cause
   - criteria that weren't tested, and anything unexpected seen on the way
   - what changed on the device (installed build, app data, downloads) and what Xcode is set to
3. Offer to add new app-specific findings (positions, traps) to the `notes` file, when the settings name one.

Fixing code, uploading videos and posting to a ticket or pull request are the developer's call.
