# Changelog

## 0.2.0

- Settings moved out of the project to `~/.config/ios-device-verify/projects/`. The plugin no longer writes files into a repository or asks to change an ignore file. A committed `.claude/ios-device-verify.json` remains an optional way to share the app part.
- Removed the built-in airplane-mode commands and the Control Center calibration. Scenarios use ordinary steps for any device state, confirmed on a screenshot.

## 0.1.1

- The evidence folder has no default any more: the setup skill asks for it, and the scripts stop with a clear message when it is missing.
- README: every marketplace and dependency install step, and an HTTPS fallback.

## 0.1.0

First release: the `verify` and `setup` skills, the device driver, the recorder and the evidence renderer with three modes (`off`, `video`, `video+logs`).
