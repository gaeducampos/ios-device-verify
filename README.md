# ios-device-verify

A Claude Code plugin that verifies finished iOS changes on a real, cable-connected iPhone or iPad.

Ask Claude to "verify this on my iPhone" and it will:

1. turn the change and its acceptance criteria into short scenarios, and wait for your approval;
2. build and run the app from Xcode onto the device;
3. drive each scenario with real touches, checking a screenshot after every step and the app's logs after every scenario;
4. report each scenario as Pass, Fail or Blocked, with the step, screenshot and log lines behind it;
5. optionally record an evidence video per scenario, under 10 MB, ready to attach to a ticket or pull request.

Scenarios are not limited to the app: Claude can use anything on the device a person could reach by hand, such as Control Center for a real offline test, Settings, or a deep link.

## Evidence modes

| Mode | What you get |
|---|---|
| `off` | verification and the report only |
| `video` | the device screen with the current action as a label |
| `video+logs` | the same, with the app's live log lines beside the screen, plus the full log as a text file |

Tokens, passwords, signed-URL parameters and email addresses are removed from logs before they reach the video or the text file.

## Requirements

- An Apple silicon Mac with **Xcode 27** or later, selected and launched once.
- An iPhone or iPad connected by cable, paired, unlocked, with Developer Mode on.
- Apple's **Xcode plugin** for Claude Code (`xcode@claude-plugins-official`).
- The **device-use** command line and its plugin, from [Mx-Iris/swift-device-use](https://github.com/Mx-Iris/swift-device-use) (MIT), version 0.11.0 or later.

Both plugins are declared as dependencies, so this plugin does not load without them.

## Install

```sh
brew install mx-iris/tap/device-use
```

Then, in a Claude Code session, add the three marketplaces and install the two plugins this one needs:

```text
/plugin marketplace add anthropics/claude-plugins-official
/plugin marketplace add Mx-Iris/swift-device-use
/plugin marketplace add gaeducampos/ios-device-verify
/plugin install xcode@claude-plugins-official
/plugin install device-use@swift-device-use
/plugin install ios-device-verify@ios-device-verify
```

Skip a line for anything you already have. Apple's Xcode plugin installs by running `xcrun agent plugin path` on your Mac; Claude Code shows that command and asks you to accept it once.

Install the two dependencies before this plugin. Claude Code installs a dependency only from a marketplace you have already added, and never accepts the Xcode plugin's install command for you. If `/plugin` shows `ios-device-verify` as "failed to load", the message names the dependency that is missing; install it and run `/reload-plugins`.

If adding a marketplace fails with "Could not read from remote repository", your Mac has no SSH key set up for GitHub. Use the full address instead: `/plugin marketplace add https://github.com/Mx-Iris/swift-device-use.git` and `/plugin marketplace add https://github.com/gaeducampos/ios-device-verify.git`.

## Set up a project

Run `/ios-device-verify:setup` in the project. It finds the app's bundle id and scheme, then asks you which device to use, whether you want evidence, and where to save it. Nothing has a default you did not choose.

**The plugin adds nothing to your repository.** Settings are saved in `~/.config/ios-device-verify/projects/`, one file per project, so there is no file to commit and no ignore rule to add. [`examples/project.json`](examples/project.json) shows every key.

A team that wants to share the app part (bundle id, scheme, log filters) can commit an optional `.claude/ios-device-verify.json`; personal settings still win.

## Use

```text
/ios-device-verify:verify PROJ-123 the new download button
```

or just ask Claude to verify the change on the device. It never starts on its own after a code change.

## What it does and does not do

- It replaces the app's build on the device with the one it runs.
- It shows the scenario list first and runs scenarios that change real data only when you approve them by name.
- It does not sign in, switch accounts or type passwords. Prepare the account yourself.
- It does not fix code, upload videos or post to tickets.
- Physical devices only; for simulators, use the Xcode plugin directly.

## How it works

Xcode builds, installs and launches the app and returns its console output. `device-use` sends touches and takes screenshots over the same channel Xcode's Device Hub uses; nothing is installed on the device. The recorder captures the device's screen and sound through AVFoundation, and the renderer draws the log panel and compresses the result with AVFoundation as well, so there is no ffmpeg dependency. Three small Swift tools compile on first use into `~/Library/Caches/ios-device-verify/bin`.

The `video+logs` mode reads the console output from the current Claude Code session's transcript, because the Xcode plugin returns it to the conversation and not to a file. If a Claude Code update changes that layout, save the output as JSON and pass it with `render.py --console`.

## Licence

MIT. This plugin calls Apple's Xcode plugin and `device-use` and redistributes neither.
