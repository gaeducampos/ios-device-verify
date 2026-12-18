---
name: setup
description: First-time setup of ios-device-verify for a project — records the app to run and the developer's device. Use when a script reports the project is not set up, when the developer changes device or app target, or asks to set up device verification.
---

# Set up device verification for this project

Settings live in one file outside the project, so nothing is added to the repository and no ignore file is touched. `python3 ${CLAUDE_PLUGIN_ROOT}/skills/device-verify/scripts/config.py path`, run from the project, prints where it goes. `${CLAUDE_PLUGIN_ROOT}/skills/device-verify/assets/templates/settings.json` is a filled example.

Setup records only what stays true between runs: the app and the device. Whether a run is recorded, and where, is asked at every verification and is not part of setup.

Find in the project what the project can tell you. Everything else is the developer's decision: ask, and write only what they answer. When the file already exists, show its values and ask which to change.

## 1. The app

| Key | Value |
|---|---|
| `appName` | the name shown under the app icon |
| `bundleId` | the bundle id of the build that runs on the device (`GetTargetBuildSettings`, `PRODUCT_BUNDLE_IDENTIFIER` for the Debug configuration) |
| `scheme` | the scheme to run (`XcodeListSchemes`). With several app schemes, ask which |

## 2. The device

1. `device-use devices` lists connected devices. With more than one, ask which. Record its `udid` and `deviceName` (a distinctive part of the name is enough; the recorder matches on it).
2. `destination`: the device's name as `XcodeListRunDestinations` shows it.

## 3. Optional: how the logs appear in evidence videos

Skip this unless the developer asks for it; without it every log line is shown. Propose values from how the app logs (its logger's prefix or subsystem), and show the developer three real lines the filter would keep.

| Key | Value |
|---|---|
| `logs.include` / `logs.exclude` | regular expressions choosing the lines shown in the video |
| `logs.strip` | expressions removed from each shown line, such as a constant prefix or the API host |
| `logs.redact` | expressions for app-specific private values to hide in the video and the text log |
| `logs.kinds` | `error`, `net`, `screen` expressions that colour matching lines |
| `logs.focus.<name>` | a diagnostic log format: `pattern` with the named groups `category`, `site` and `text`, plus optional `compact` replacements and `keep` expressions |
| `notes` | path to a markdown file where findings about this app on this device are kept between runs (screen positions, flows, traps). Suggest one beside the settings file |

## 4. Confirm

`bash ${CLAUDE_PLUGIN_ROOT}/skills/device-verify/scripts/setup.sh` from the project must exit 0. The first run compiles three small Swift tools into `~/Library/Caches/ios-device-verify/bin`. Relay each `FAIL` line with what the developer has to do.

## Sharing with a team

Only if the developer asks: the app keys (`appName`, `bundleId`, `scheme`, `logs`) can also live in a committed `.claude/ios-device-verify.json` in the project. The scripts read it first and the personal file wins. Committing it is the developer's step.
