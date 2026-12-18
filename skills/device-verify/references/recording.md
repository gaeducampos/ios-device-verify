# Recording and rendering

## Recorder

- `device.py start $RUN` records the device's screen and sound to `$RUN/recording.mov`, for 10 minutes at most. Raw recordings take about 120 MB a minute and stay in the run folder.
- It needs Camera and Microphone access for the terminal app that runs Claude Code. macOS asks the first time.
- One recording per run folder. A second take needs a new folder.

## Renderer

`python3 $S/render.py $RUN --ref <reference> --name <scenario> --mode <mode> --out <folder> [options]`

| Option | Use |
|---|---|
| `--mode video` / `--mode video+logs` | what the developer chose for this run |
| `--out <folder>` | the folder the developer chose for this run; remembered as `lastEvidenceFolder` so the next run can offer it |
| `--max-mb <n>` | size limit of the video, 10 unless the developer asks for another |
| `--launch <launchSessionReference>` | `video+logs`: takes the log from this session's last unfiltered `GetConsoleOutput` result for that launch |
| `--console <file>` | `video+logs`: takes the log from a file holding that JSON result |
| `--from-launch` | starts the video at the launch and labels it, for scenarios about the launch itself |
| `--focus <name>` | shows one of the settings' `logs.focus` formats in detail: lines that repeat all the time are pinned with a counter and only the others scroll |

Output, in `<folder>/<reference>/`:

- `<scenario>.compressed.mp4`: under the size limit. In `video` mode it shows the device and the current action; in `video+logs` the log lines the settings keep run beside it.
- `<scenario>.steps.txt`: every step with its time.
- `<scenario>.logs.txt` (`video+logs` only): the full log.

Tokens, passwords, signed-URL parameters and email addresses are removed from the video and the text log, plus the settings' `logs.redact` patterns.

When a scenario is too long for the size limit the renderer stops and says so: split the scenario.
