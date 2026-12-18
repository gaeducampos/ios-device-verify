# Scripts

Run them from the project being verified. The `device-verify` skill says when to use each one.

| File | Purpose | Needs |
|---|---|---|
| `setup.sh` | checks Xcode, `device-use`, the generated project, the project's settings, the device and disk space; compiles the Swift tools when missing or outdated. Exit 0 means ready | Xcode 27+, `device-use` 0.11.0+ |
| `config.py` | finds the project and reads its settings. `config.py path` prints the settings file, `config.py get <key>` one value | Python 3 (ships with Xcode's command line tools) |
| `project.py` | `check` fails when a Tuist or XcodeGen project is missing or older than its manifest or files; `workspace` prints what to open in Xcode; `schemes` lists the schemes that run an app; `bundle-id <scheme>` prints the id that scheme installs | Xcode; neither generator is run |
| `device.py` | `step` sends one `device-use` action and saves a screenshot; `start` / `stop` control the recording; `fingerprint` hashes the working tree | `device-use`, the compiled recorder |
| `render.py` | turns a recorded run into a compressed evidence video, with or without the log panel | the compiled renderer |
| `iphone-record.swift` | records the device's screen and sound through AVFoundation | Camera and Microphone access for the terminal app |
| `sidebyside.swift` | draws the device, the action label and the log panel, and encodes the video | |
| `sheet.swift` | puts screenshots or video frames side by side in one image | |

The Swift files are compiled by `setup.sh` into `~/Library/Caches/ios-device-verify/bin` (`IOS_DEVICE_VERIFY_BIN` overrides it). Settings are read from `~/.config/ios-device-verify` (`IOS_DEVICE_VERIFY_HOME` overrides it). `IOS_DEVICE_VERIFY_PROJECT` names the project when the scripts are not run from inside it.
