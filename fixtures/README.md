# Fixtures

Two small apps for testing the plugin against generated projects. The generated `.xcodeproj` and `.xcworkspace` are ignored, as in most real projects.

| Folder | Generator | Generate with |
|---|---|---|
| `tuist-app` | Tuist | `tuist generate --no-open` |
| `xcodegen-app` | XcodeGen | `xcodegen generate` |

Both are awkward on purpose: no configuration is called Debug, the `Dev` build has its own bundle id (`….dev`), two schemes run the app, and one scheme runs nothing.

## Without a device

`bash tests/generated-projects.sh` copies both fixtures and runs `project.py` in every state: not generated, generated, manifest changed, file edited, file added, regenerated. CI runs it on macOS.

## On a device, before a release

CI has no device, so this part is done by hand, once per fixture. Signing needs a team: `TUIST_DEVELOPMENT_TEAM=<team id> tuist generate --no-open`, or `DEVELOPMENT_TEAM=<team id> xcodegen generate`.

1. From the fixture folder, before generating: `/ios-device-verify:setup` stops and names the generate command.
2. Generate, then finish setup with the `Fixture Dev` scheme. The saved `bundleId` ends in `.dev`.
3. `/ios-device-verify:verify` with one scenario: the app opens and shows "Hello from the fixture", and the log has `[Fixture] launched`.
4. Change the text in `Kit/Greeting.swift` and verify again: the device shows the new text.
5. Add a Swift file under `App/` and verify again: the run stops and names the generate command. Generate, and it passes.
