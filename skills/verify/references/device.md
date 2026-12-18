# The device and its tools

App-specific positions and flows belong in the `notes` file the settings name, not here.

## Finding where to tap

- `device-use find-text "Download" --language en-US --device <udid>` gives exact pixels. Always pass the language. Short words match inside longer ones ("OK" matches "eBook"), so search for longer text.
- Read positions off a full-size screenshot otherwise. Screenshots shown to you may be scaled down: convert back to the device's real pixel width.
- Menus put destructive items next to safe ones. Tap those by exact position.
- Layouts change between builds and devices, so confirm each position on a fresh screenshot.

Useful forms: `tap X Y`, `swipe X1 Y1 X2 Y2`, `type "text"`, `key return`, `button home`, `open-url <url>`. A deep link reaches a screen in one command instead of a tap per level. `device-use <command> --help` lists the rest.

`~/Library/Caches/ios-device-verify/bin/sheet <out.png> <screenshots…>` puts screenshots side by side, and `sheet <out.png> <video> <seconds…>` does it for video frames.

## Failures that look like success

- **"Tapped", but nothing happened.** Opening the screen capture drops device-use's connection and it doesn't notice. `device.py start` and `stop` reconnect for this reason. At any other time: `device-use daemon stop`, then retry.
- **The status bar is not real while recording.** It can show 9:41, a full battery and a Wi-Fi icon in airplane mode. Control Center is the proof of the network state, so keep the step that opens it in the video.
- **Airplane mode can leave Wi-Fi on**, if Wi-Fi was turned back on during an earlier flight. Check both buttons in Control Center before calling the device offline.
- **A pulsing status-bar pill** (recording, call, location) keeps `wait-for-stable-screen` from settling. Give it a `--region` that leaves the status bar out.
- **A proxy is not offline.** An app that watches the network path still sees a connection through Proxyman or Charles; they only simulate an unreachable server. Use airplane mode for offline scenarios.

## Logs

- `GetConsoleOutput` needs the workspace identifier and the `launchSessionReference` from the latest `RunProject`.
- System lines such as `nw_…`, `[connection]` and media-remote errors also appear in healthy runs. Judge the app by its own lines; the settings' `logs.include` says which those are.
- Opening Control Center sends the app to the background and back, which can trigger its refresh or sync. Offline, the resulting failures are expected.
- The video shows the lines the settings keep, shortened. The `.logs.txt` file has everything.
- `render.py` hides tokens, passwords, signed-URL parameters and email addresses, plus the settings' `logs.redact` patterns, in the video and the text file.

## The app won't launch after a branch switch

An older build often can't open data written by a newer one (a database or model version going backwards). Uninstalling fixes it but deletes the app's data on the device: `device-use uninstall <bundle id> --device <udid>`, then `RunProject`. Ask the developer first, and say in the report that it was done. Any other crash is a finding, not a reason to uninstall.

## Recording

- Recording needs Camera and Microphone access for the terminal app that runs Claude Code. macOS asks the first time; a refusal shows as `ERROR … access was refused`.
- One recording runs for 10 minutes at most. Raw recordings take about 120 MB a minute.
