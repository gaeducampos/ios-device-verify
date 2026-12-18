---
title: Record evidence only after every scenario passed, one take per scenario, in a fixed order
impact: HIGH
tags: [evidence, recording, video]
---

## Evidence

Record only when every scenario passed and the developer asked for evidence of this run (video, or video with logs) in the approval step. First run `python3 $S/device.py fingerprint` again: if it differs from the one saved in Verify, the code changed, so return to Verify.

For each scenario, in exactly this order:

1. `python3 $S/device.py start $RUN`. It waits for the recording to begin, then reconnects `device-use`.
2. `RunProject`, so this scenario has its own log. Keep the `launchSessionReference`.
3. Reach the starting state, adding `--setup` to those steps so they stay out of the video.
4. Run the same steps as in Verify, still checking every screenshot. Labels appear in the video, so write them as short actions: "Search for Christmas (offline)".
5. Video with logs only: `GetConsoleOutput` with this launch's `launchSessionReference`, `tailLimit: 5000` and no filters, after the last step.
6. `python3 $S/device.py stop $RUN`.
7. `python3 $S/render.py $RUN --ref <reference> --name <scenario> --mode <video|video+logs> --out <the folder the developer chose>`, plus `--launch <launchSessionReference>` with logs. Options are in `references/recording.md`.
8. Open one frame from the middle of the video and check that the device, the action and the logs belong to the same moment.

A take that goes wrong is redone once in a new run folder. If it goes wrong again, the scenario becomes Fail or Blocked.

`render.py` puts each video in the folder the developer chose, under 10 MB unless they asked for another limit (`--max-mb`), and prints the final paths. Leave the rendered files as they are: re-compressing them with another tool can drop the sound.

**Incorrect:** recording during Verify "to save time". A failed scenario then leaves a video of a bug presented as evidence, and setup taps end up in it.

**Correct:** verify all, then record each passing scenario fresh, with setup steps marked `--setup`.

**Why it matters:** an evidence video is attached to a ticket as proof the change works. It must show the verified code, only the scenario, and logs from the same moment as the picture.
