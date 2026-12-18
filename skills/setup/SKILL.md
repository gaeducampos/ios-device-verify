---
name: setup
description: First-time setup of ios-device-verify for a project — records the app to run and the developer's device. Use when a script reports the project is not set up, when the developer changes device or app target, or asks to set up device verification.
---

# Set up device verification for this project

Settings live in one file outside the project, so nothing is added to the repository and no ignore file is touched. `python3 ${CLAUDE_PLUGIN_ROOT}/skills/device-verify/scripts/config.py path`, run from the project, prints where it goes. `${CLAUDE_PLUGIN_ROOT}/skills/device-verify/assets/templates/settings.json` is a filled example.

Setup records only what stays true between runs: the app and the device. Whether a run is recorded, and where, is asked at every verification and is not part of setup.

Find in the project what the project can tell you. Everything else is the developer's decision: ask, and write only what they answer. When the file already exists, show its values and ask which to change.

`P` is `python3 ${CLAUDE_PLUGIN_ROOT}/skills/device-verify/scripts/project.py`, run from the project.

## 1. The project

`$P check` must print no `FAIL`. A Tuist or XcodeGen project has to be generated and current before its schemes can be read. A `FAIL` names the generate command: relay it, and run it only when the developer agrees, because some projects generate through their own script.

| Key | Value |
|---|---|
| `workspace` | what `$P workspace` prints, written relative to the project root. When it finds no single one, or the check reports several generated projects, ask which `.xcworkspace` or `.xcodeproj` runs the app. Write this key first: the next commands read it |

Open it with `XcodeOpenWorkspace` and pass the identifier it returns to every other Xcode call.

## 2. The app

| Key | Value |
|---|---|
| `appName` | the name shown under the app icon |
| `scheme` | the scheme to run. `$P schemes` lists every scheme that runs an app, with its run configuration and product; when it lists none, use `XcodeListSchemes`. With several, ask which |
| `bundleId` | what `$P bundle-id "<scheme>"` prints: the bundle id in the configuration that scheme runs, which is often not Debug. It also works for a scheme `$P schemes` does not list |

Say once what applies to this project, so the developer knows what to expect:

- several app schemes: one app is remembered per repository, and running setup again switches it
- a generated project: the plugin checks it before every run and never generates it
- a bundle id set by a build script or a shell variable: `$P bundle-id` cannot see it, so ask for the real one

## 3. The device

1. `device-use devices` lists connected devices. With more than one, ask which. Record its `udid` and `deviceName` (a distinctive part of the name is enough; the recorder matches on it).
2. `destination`: the device's name as `XcodeListRunDestinations` shows it.

## 4. Optional: how the logs appear in evidence videos

Skip this unless the developer asks for it; without it every log line is shown. Propose values from how the app logs (its logger's prefix or subsystem), and show the developer three real lines the filter would keep.

| Key | Value |
|---|---|
| `logs.include` / `logs.exclude` | regular expressions choosing the lines shown in the video |
| `logs.strip` | expressions removed from each shown line, such as a constant prefix or the API host |
| `logs.redact` | expressions for app-specific private values to hide in the video and the text log |
| `logs.kinds` | `error`, `net`, `screen` expressions that colour matching lines |
| `logs.focus.<name>` | a diagnostic log format: `pattern` with the named groups `category`, `site` and `text`, plus optional `compact` replacements and `keep` expressions |
| `notes` | path to a markdown file where findings about this app on this device are kept between runs (screen positions, flows, traps). Suggest one beside the settings file |

## 5. Confirm

`bash ${CLAUDE_PLUGIN_ROOT}/skills/device-verify/scripts/setup.sh` from the project must exit 0. The first run compiles three small Swift tools into `~/Library/Caches/ios-device-verify/bin`. Relay each `FAIL` line with what the developer has to do.

## Sharing with a team

Only if the developer asks: the app keys (`workspace`, `appName`, `bundleId`, `scheme`, `logs`) can also live in a committed `.claude/ios-device-verify.json` in the project. The scripts read it first and the personal file wins. Committing it is the developer's step.
