#!/usr/bin/env python3
"""Turns one recorded run into evidence: a compressed video of the device with the current action, and optionally its logs.

  render.py <run> --ref <ticket id or short name> --name <scenario> [--mode video|video+logs]
            [--launch <launchSessionReference> | --console <file>] [--from-launch] [--focus <name>]

--mode defaults to evidence.mode in the project's settings (config.py path).
video        the device and the action labels. Needs no log.
video+logs   adds a panel with the app's log lines beside the device, and saves the full log as text.
             The log is the last unfiltered GetConsoleOutput result for --launch, read from this project's
             Claude Code session transcripts, or the same JSON passed with --console.
--focus shows one diagnostic log format from the profile (logs.focus.<name>) in detail: lines that repeat all the
time are pinned with a counter and only the others scroll. The .logs.txt file always has every line.
Writes <name>.compressed.mp4, .steps.txt and, with logs, .logs.txt to <evidence root>/<ref>/.
"""
import argparse, collections, datetime, json, os, pathlib, re, shutil, subprocess, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import config as settings

APPLE_EPOCH = 978307200
AUDIO_BITRATE, BEST_BITRATE, LOWEST_BITRATE = 100_000, 600_000, 150_000
LEAD, TAIL = 2, 4
BUSY_COUNT, BUSY_RATE, PINNED_ROWS = 20, 0.4, 6
HIDDEN = "[redacted]"
SECRETS = [
    (re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}"), rf"\1 {HIDDEN}"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]*)?"), HIDDEN),
    (re.compile(r"""(?ix)((?:[a-z_-]*token|password|passwd|secret|api[_-]?key|authorization|session_?id|cookie)["']?\s*[:=]\s*["']?)(?!nil\b|null\b|true\b|false\b|\[redacted|bearer\b|basic\b)[^\s"',;&)}\]]+"""), rf"\1{HIDDEN}"),
    (re.compile(r"(?i)\b(token(?: is)?\s+)(?!nil\b|null\b)(?=[A-Za-z0-9._-]*\d)[A-Za-z0-9._-]{16,}"), rf"\1{HIDDEN}"),
    (re.compile(r"(?i)([?&;](?:signature|sig|policy|key-pair-id|expires|hdnea|hdnts|x-(?:amz|goog)-[a-z-]+)=)[^&\s\"',;)\]}]+"), rf"\1{HIDDEN}"),
    (re.compile(r"[\w.+-]+(?:@|%40)[\w-]+\.[\w.-]+"), HIDDEN),
]


def clean(text, extra):
    for pattern, replacement in SECRETS:
        text = pattern.sub(replacement, text)
    for pattern in extra:
        text = pattern.sub(HIDDEN, text)
    return text


def compiled(patterns, where):
    try:
        return [re.compile(p) for p in patterns]
    except re.error as error:
        sys.exit(f"{where} in the profile has an invalid pattern: {error}")


def transcript_folders(root):
    """Claude Code keeps each project's session transcripts under a folder named after the session's directory."""
    home = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR", "~/.claude")).expanduser() / "projects"
    starts = [os.environ.get("CLAUDE_PROJECT_DIR"), root, os.getcwd()]
    names = dict.fromkeys(re.sub(r"[^A-Za-z0-9]", "-", str(s)) for s in starts if s)
    return [home / n for n in names if (home / n).is_dir()]


def find_console(launch, root):
    """Returns the last unfiltered GetConsoleOutput result for a launch, as Xcode returned it."""
    found = None
    for folder in transcript_folders(root):
        calls = set()
        for transcript in sorted(folder.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime)[-10:]:
            for row in transcript.open():
                if "GetConsoleOutput" not in row and not any(c in row for c in calls):
                    continue
                content = (json.loads(row).get("message") or {}).get("content")
                for part in content if isinstance(content, list) else []:
                    if part.get("type") == "tool_use" and part["name"].endswith("GetConsoleOutput"):
                        asked = part["input"]
                        if asked.get("launchSessionReference") == launch and not any(asked.get(k) for k in ("pattern", "oslogSeverity")) and asked.get("outputType", "all") == "all":
                            calls.add(part["id"])
                    elif part.get("type") == "tool_result" and part.get("tool_use_id") in calls:
                        saved = next(folder.rglob(f"tool-results/{part['tool_use_id']}.txt"), None)
                        body = part["content"]
                        text = saved.read_text() if saved else body if isinstance(body, str) else "".join(b.get("text", "") for b in body)
                        # Results over the size limit are replaced by a note that names the file they went to.
                        moved = re.search(r"saved to (\S+\.txt)", text[:2000]) if not text.lstrip().startswith("{") else None
                        if moved and pathlib.Path(moved[1]).is_relative_to(folder):
                            text = pathlib.Path(moved[1]).read_text()
                        if text.lstrip().startswith("{"):
                            found = text
    if not found:
        sys.exit(f"No unfiltered GetConsoleOutput result for launch {launch} in this project's transcripts: call it with tailLimit 5000 and no pattern, "
                 "or save its JSON to a file and pass --console <file>")
    return found


def read_console(text, redact):
    """Returns (epoch, severity, line) for every log line, oldest first, with private values removed."""
    data = json.loads(text)
    if data.get("truncated"):
        sys.exit("The log export is incomplete: call GetConsoleOutput again with a higher tailLimit")
    lines = []
    for unit in data["units"]:
        for line in unit["content"].rstrip("\n").split("\n"):
            line = re.sub(r"^\d{4}-\d\d-\d\d [\d:.]+[+-]\d{4} \[\d+:\d+\] ", "", line)
            lines.append((unit["timestamp"] + APPLE_EPOCH, unit.get("severity", "stdio"), clean(line, redact)))
    return sorted(lines, key=lambda l: l[0])


def panel_events(lines, start, logs):
    """Keeps the lines the profile asks for, shortened for the video. With no filters, every line is kept."""
    include, exclude, strip = (compiled(logs.get(k, []), f"logs.{k}") for k in ("include", "exclude", "strip"))
    kinds = {kind: compiled([p], f"logs.kinds.{kind}")[0] for kind, p in logs.get("kinds", {}).items()}
    events = []
    for when, severity, line in lines:
        if include and not any(p.search(line) for p in include):
            continue
        if any(p.search(line) for p in exclude):
            continue
        for pattern in strip:
            line = pattern.sub("", line)
        kind = "error" if severity in ("error", "fault") else next((k for k, p in kinds.items() if p.search(line)), "info")
        events.append(dict(t=when - start, clock=clock(when), kind=kind, text=line[:170]))
    return events


def focus_events(lines, start, begin, end, name, logs):
    """Splits one diagnostic log into scrolling events and pinned rows for sites that fire all the time."""
    focus = logs["focus"][name]
    tag = compiled([focus["pattern"]], f"logs.focus.{name}.pattern")[0]
    if not {"category", "site", "text"} <= set(tag.groupindex):
        sys.exit(f"logs.focus.{name}.pattern needs the named groups category, site and text")
    shorten = [(compiled([p], f"logs.focus.{name}.compact")[0], r) for p, r in focus.get("compact", [])]
    keep = compiled(focus.get("keep", []), f"logs.focus.{name}.keep")
    tagged, events = [], []
    for when, severity, line in lines:
        match = tag.search(line)
        if match:
            text = match["text"]
            for pattern, replacement in shorten:
                text = pattern.sub(replacement, text)
            tagged.append((when, match["category"], match["site"], text))
        elif severity in ("error", "fault") or any(p.search(line) for p in keep):
            events += panel_events([(when, severity, line)], start, logs)
    shown = [l for l in tagged if begin <= l[0] - start <= end]
    if not shown:
        sys.exit(f"No '{name}' diagnostic lines while the scenario ran. Is that logging turned on in the app?")
    counts = collections.Counter((l[1], l[2]) for l in shown)
    busy = [k for k, n in counts.most_common() if n >= BUSY_COUNT and n / (end - begin) >= BUSY_RATE][:PINNED_ROWS]
    pinned = [dict(name=f"{c}.{s}", kind=c, updates=[]) for c, s in busy]
    for when, category, site, text in tagged:
        if (category, site) in busy:
            pinned[busy.index((category, site))]["updates"].append(dict(t=when - start, text=text))
        else:
            stamp = f"{datetime.datetime.fromtimestamp(when):%H:%M:%S.%f}"[:12]
            events.append(dict(t=when - start, clock=stamp, kind=category, text=f"{category}.{site}  {text}"[:230]))
    return sorted(events, key=lambda e: e["t"]), pinned


def clock(when):
    return f"{datetime.datetime.fromtimestamp(when):%H:%M:%S}"


def free_name(folder, name):
    candidate, take = name, 2
    while any((folder / f"{candidate}{end}").exists() for end in (".compressed.mp4", ".logs.txt", ".steps.txt")):
        candidate, take = f"{name}-{take}", take + 1
    return candidate


def duration(path):
    out = subprocess.run(["mdls", "-raw", "-name", "kMDItemDurationSeconds", str(path)], capture_output=True, text=True).stdout
    try:
        return float(out)
    except ValueError:
        info = subprocess.run(["afinfo", str(path)], capture_output=True, text=True).stdout
        return float(re.search(r"estimated duration: ([\d.]+)", info)[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run", type=pathlib.Path)
    parser.add_argument("--mode", choices=["video", "video+logs"])
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--launch")
    source.add_argument("--console", type=pathlib.Path)
    parser.add_argument("--ref", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--from-launch", action="store_true")
    parser.add_argument("--focus")
    options = parser.parse_args()
    config = settings.load()
    evidence, logs = config["evidence"], config.get("logs", {})
    mode = options.mode or evidence["mode"]
    if mode == "off":
        sys.exit("Evidence is off (evidence.mode in the project's settings). Pass --mode video or --mode video+logs to render anyway")
    if not evidence.get("root"):
        sys.exit("evidence.root is not set in the project's settings. The developer chooses where evidence goes: run /ios-device-verify:setup")
    with_logs = mode == "video+logs"
    if with_logs and not (options.launch or options.console):
        sys.exit("video+logs needs the log: pass --launch <launchSessionReference> or --console <file>")
    if options.focus and (not with_logs or options.focus not in logs.get("focus", {})):
        sys.exit(f"--focus needs video+logs and one of the profile's logs.focus names: {', '.join(logs.get('focus', {})) or 'none defined'}")
    for value in (options.ref, options.name):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", value):
            sys.exit(f"'{value}' must use only letters, digits and dashes")
    limit = int(evidence["maxBytes"])
    target = int(limit * 0.9)
    run, recording = options.run, options.run / "recording.mov"
    start = json.loads((run / "recording.json").read_text())["start"]
    steps = json.loads((run / "steps.json").read_text())
    scenario = [s for s in steps if not s["setup"]]
    if not scenario:
        sys.exit("Every step is marked --setup, so there is no scenario to show")
    lines = []
    if with_logs:
        redact = compiled(logs.get("redact", []), "logs.redact")
        lines = read_console(options.console.read_text() if options.console else find_console(options.launch, config["root"]), redact)
        if not lines:
            sys.exit("The console export has no log lines")
    first = (lines[0][0] if lines else start) if options.from_launch else scenario[0]["time"]
    begin = max(0, first - start - LEAD)
    end = min(duration(recording) - 0.1, steps[-1]["time"] - start + TAIL + 3)
    shown = steps if options.from_launch else scenario
    labels = [dict(t=s["time"] - start, clock=clock(s["time"]), kind="step", text=s["label"]) for s in shown]
    if options.from_launch:
        labels.insert(0, dict(t=0, clock=clock(first), kind="step", text=f"Launch {config.get('appName', 'the app')}"))
    events, pinned, title = [], [], ""
    if options.focus:
        events, pinned = focus_events(lines, start, begin, end, options.focus, logs)
        title = f"{options.focus.upper()} LOGS (repeating lines pinned; every line is in the .logs.txt file)"
    elif with_logs:
        events = panel_events(lines, start, logs)
        title = "APP LOGS (filtered; full log saved separately)" if logs.get("include") or logs.get("exclude") else "APP LOGS"
    (run / "events.json").write_text(json.dumps(dict(from_=begin, to=end, events=events, steps=labels, pinned=pinned, title=title)))

    megabytes = limit / 1e6
    bitrate = min(BEST_BITRATE, int(target * 8 / (end - begin)) - AUDIO_BITRATE)
    draft = run / "evidence.mp4"
    while True:
        if bitrate < LOWEST_BITRATE:
            sys.exit(f"{end - begin:.0f} s does not fit in {megabytes:.0f} MB and stay readable: split the scenario")
        done = subprocess.run([str(settings.BIN / "sidebyside"), str(recording), str(run / "events.json"), str(draft), str(bitrate)], capture_output=True, text=True)
        if done.returncode or "OK" not in done.stdout:
            sys.exit(f"Render failed: {done.stdout}{done.stderr}")
        size = draft.stat().st_size
        if size <= limit:
            break
        bitrate = int(bitrate * target / size * 0.95)

    folder = pathlib.Path(evidence["root"]).expanduser() / options.ref
    folder.mkdir(parents=True, exist_ok=True)
    name = free_name(folder, options.name)
    video, text, actions = (folder / f"{name}{e}" for e in (".compressed.mp4", ".logs.txt", ".steps.txt"))
    shutil.copy(draft, video)
    actions.write_text("".join(f"{clock(s['time'])} {'(setup) ' if s['setup'] else ''}{s['label']}\n" for s in steps))
    written = [video, actions]
    if with_logs:
        text.write_text("".join(f"{datetime.datetime.fromtimestamp(t):%H:%M:%S.%f}"[:12] + f" {s:<7} {l}\n" for t, s, l in lines))
        written.insert(1, text)
    if not 0 < video.stat().st_size <= limit:
        sys.exit(f"{video} is missing or over {megabytes:.0f} MB")
    print(f"{recording.stat().st_size / 1e6:.1f} MB -> {size / 1e6:.1f} MB, {end - begin:.0f} s")
    print("\n".join(str(path) for path in written))


main()
