# Changelog

## 0.4.0

- Evidence is no longer a saved setting. Every verification run asks whether to keep evidence (none, video, video with logs) and in which folder, offering the folder chosen last time. Setup stores only the app and the device.
- `render.py` takes `--mode` and `--out` on every call, and `--max-mb` for the size limit.

## 0.3.1

- The command is now `/ios-device-verify:verify`, so the command and the `device-verify` skill no longer look like two different things.
- `rules/index.md` replaces `rules/_sections.md` (kebab-case file names throughout), and the scripts folder has its own README.

## 0.3.0

- New structure: a `/ios-device-verify:verify-device` command, and a self-contained `device-verify` skill with one rule per file, on-demand references, its scripts and a settings template.
- The skill is renamed from `verify` to `device-verify`.
- A structural audit script and a CI workflow.

## 0.2.0

- Settings moved out of the project to `~/.config/ios-device-verify/projects/`. The plugin no longer writes files into a repository or asks to change an ignore file. A committed `.claude/ios-device-verify.json` remains an optional way to share the app part.
- Removed the built-in airplane-mode commands and the Control Center calibration. Scenarios use ordinary steps for any device state, confirmed on a screenshot.

## 0.1.1

- The evidence folder has no default any more: the setup skill asks for it, and the scripts stop with a clear message when it is missing.
- README: every marketplace and dependency install step, and an HTTPS fallback.

## 0.1.0

First release: the `verify` and `setup` skills, the device driver, the recorder and the evidence renderer with three modes (`off`, `video`, `video+logs`).
