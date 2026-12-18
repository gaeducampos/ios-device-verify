---
name: setup
description: First-time setup of ios-device-verify in a project — writes the app profile and the developer's device file, and calibrates Control Center for offline scenarios. Use when those files are missing, when the developer changes device, app target or evidence settings, or asks to set up or calibrate device verification.
---

# Set up device verification for this project

Writes two files in the project's `.claude/` folder. `${CLAUDE_PLUGIN_ROOT}/examples/` has a filled example of each. Keep values the developer already has; change only what they ask for.

## 1. The app profile: `.claude/ios-device-verify.json`

Shared with the team. Find the values in the project; ask only for what it doesn't show.

| Key | Value |
|---|---|
| `appName` | the name shown under the app icon |
| `bundleId` | the bundle id of the build that runs on the device (`GetTargetBuildSettings`, `PRODUCT_BUNDLE_IDENTIFIER` for the Debug configuration) |
| `scheme` | the scheme to run (`XcodeListSchemes`) |
| `notes` | optional path to a markdown file for this app's screen positions, flows and traps |
| `logs.include` / `logs.exclude` | optional regular expressions choosing the lines shown in the evidence video. Without them every line is shown |
| `logs.strip` | optional expressions removed from each shown line, such as a constant prefix or the API host |
| `logs.redact` | optional expressions for app-specific private values to hide everywhere |
| `logs.kinds` | optional `error`, `net`, `screen` expressions that colour matching lines |
| `logs.focus.<name>` | optional diagnostic log formats: `pattern` with the named groups `category`, `site` and `text`, plus optional `compact` replacements and `keep` expressions |

Propose `logs.include` from how the app logs (its logger's prefix or subsystem), and show the developer three real lines it would keep.

## 2. The device file: `.claude/ios-device-verify.local.json`

Personal. After writing it, check `git check-ignore` on it; if it is not ignored, ask whether to add it to `.gitignore` or to `.git/info/exclude`.

1. `device-use devices` lists connected devices. With more than one, ask which. Record its `udid` and `deviceName` (a distinctive part of the name is enough; the recorder matches on it).
2. `destination`: the device's name as `XcodeListRunDestinations` shows it.
3. `evidence`: the developer decides each value; ask, and write only what they answer. When the file already has these values, show them and ask whether to keep them.
   - `mode`: `off` (verify and report only), `video` (device and action labels) or `video+logs` (adds the log panel and a text log).
   - `root`: the folder evidence is saved in, required unless the mode is `off`. It has no default. Offer `~/Documents/evidence/<project folder>` as one option and let them name any other folder.
   - `maxBytes`: size limit of a video. Offer 10000000, which fits most ticket and pull-request attachments.

## 3. Control Center calibration: only for offline scenarios

Skip unless the developer wants offline scenarios. Positions differ by device model and iOS version, so measure them on this device, in pixels of a full-size screenshot. Tell the developer you are about to open Control Center and toggle airplane mode once.

1. Take a screenshot and note its size. `open` is a swipe down from the top-right corner: `[width - 90, 10, width - 90, 1100]`.
2. Swipe it open, take a screenshot, and read off:
   - `airplane`: the centre of the airplane button;
   - `airplaneArea` and `wifiArea`: `[x, y, 24, 24]` squares on the coloured background of each button, beside the glyph and not on it;
   - `close`: an empty spot near the bottom of the screen.
3. Check the measurements: toggle airplane mode on and off with `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/device.py offline <scratch folder>` then `online <scratch folder>`. Both must print `confirmed`. Leave the device online.

## 4. Confirm

`bash ${CLAUDE_PLUGIN_ROOT}/scripts/setup.sh` from the project must exit 0. The first run compiles three small Swift tools into `~/Library/Caches/ios-device-verify/bin`. Relay each `FAIL` line with what the developer has to do.
