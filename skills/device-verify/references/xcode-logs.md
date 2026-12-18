# App logs through the Xcode plugin

- `RunProject` returns a `launchSessionReference`. `GetConsoleOutput` takes that reference and the workspace identifier, and returns stdout, stderr and OSLog for that launch.
- Logs keep coming over the cable when the device is in airplane mode.
- While verifying, filter freely (`pattern`, `oslogSeverity`) to find the expected lines. For an evidence video, make one call with `tailLimit: 5000` and no filters after the last step: `render.py` uses the last unfiltered result for that launch.
- A result marked `truncated` is incomplete: call again with a higher `tailLimit`.
- System lines such as `nw_…`, `[connection]` and media-remote errors also appear in healthy runs. Judge the app by its own lines; the settings' `logs.include` says which those are.
- Opening Control Center sends the app to the background and back, which can trigger its refresh or sync. Offline, the resulting failures are expected.
- Compare log times with `$RUN/steps.json`: a line counts for a step when it falls between that step's time and the next one's.
