#!/usr/bin/env python3
"""Drives the device for one scenario and writes each action, with its time and screenshot, to a run folder.

  device.py start  <run>                              start recording, then reconnect device-use
  device.py step   <run> "<label>" [--setup] -- <device-use arguments>
  device.py offline|online <run> [--setup]            airplane mode, through Control Center, verified
  device.py stop   <run>                              stop the recording started by `start`
  device.py fingerprint                               commit + hash of local changes, to prove the code is unchanged
"""
import hashlib, json, os, pathlib, signal, struct, subprocess, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import config as settings
from config import die

CALL_TIMEOUT, MAX_RECORDING = 45, 600
CONFIG = {}


def device_use(*args, timeout=CALL_TIMEOUT):
    command = ["device-use", *args, "--device", CONFIG["udid"]]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        reconnect()
        die(f"device-use did not answer in {timeout} s ({' '.join(args[:3])}). Reconnected: retry once")
    if done.returncode:
        die((done.stderr or done.stdout).strip())
    return done.stdout.strip()


def reconnect():
    subprocess.run(["device-use", "daemon", "stop"], capture_output=True, timeout=30)


def steps_file(run):
    return run / "steps.json"


def step(run, label, args, setup):
    steps = json.loads(steps_file(run).read_text()) if steps_file(run).exists() else []
    shot = run / f"step-{len(steps) + 1:02}.png"
    began = time.time()
    device_use(*args, "--screenshot", str(shot), "--screenshot-delay", "2")
    steps.append(dict(time=began, label=label, setup=setup, screenshot=str(shot)))
    steps_file(run).write_text(json.dumps(steps, indent=1))
    print(f"{time.strftime('%H:%M:%S', time.localtime(began))} {label}\n  look at: {shot}")
    return shot


def color(shot, area):
    """Average (red, green, blue) of a small area of a screenshot."""
    x, y, w, h = area
    out = shot.with_suffix(".bmp")
    subprocess.run(["sips", "-c", str(h), str(w), "--cropOffset", str(y), str(x), "-s", "format", "bmp", str(shot), "--out", str(out)], capture_output=True, check=True)
    data = out.read_bytes()
    out.unlink()
    start, bits = struct.unpack_from("<I", data, 10)[0], struct.unpack_from("<H", data, 28)[0]
    size = bits // 8
    row = (w * size + 3) // 4 * 4
    pixels = [data[start + r * row + c * size:][:3] for r in range(h) for c in range(w)]
    return tuple(sum(p[i] for p in pixels) // len(pixels) for i in (2, 1, 0))


def control_center():
    """Returns the Control Center positions for this device, which differ by model and iOS version."""
    places = CONFIG.get("controlCenter") or {}
    sizes = dict(open=4, airplane=2, close=2, airplaneArea=4, wifiArea=4)
    wrong = [k for k, n in sizes.items() if not isinstance(places.get(k), list) or len(places[k]) != n]
    if wrong:
        die(f"controlCenter.{', controlCenter.'.join(wrong)} not set in .claude/{settings.NAME}.local.json. "
            f"Offline scenarios need them: run /{settings.NAME}:setup and ask for Control Center calibration")
    return places


def network_state(shot, places):
    """Returns (airplane mode on, Wi-Fi on), read from the orange and blue of the two Control Center buttons."""
    r, g, b = color(shot, places["airplaneArea"])
    airplane = r > 180 and r - b > 80
    r, g, b = color(shot, places["wifiArea"])
    return airplane, b > 180 and b - r > 80


def network(run, offline, setup):
    places = control_center()
    text = lambda values: [str(v) for v in values]
    wanted = (True, False) if offline else (False, True)
    name = "on" if offline else "off"
    shot = step(run, "Open Control Center", ["swipe", *text(places["open"]), "--duration", "0.4"], setup)
    if network_state(shot, places)[0] != offline:
        shot = step(run, f"Turn airplane mode {name}", ["tap", *text(places["airplane"])], setup)
    state = network_state(shot, places)
    for _ in range(4):
        if state == wanted:
            break
        time.sleep(2)
        shot = run / "network-check.png"
        device_use("screenshot", str(shot))
        state = network_state(shot, places)
    step(run, "Close Control Center", ["tap", *text(places["close"])], setup)
    if state != wanted:
        die(f"wanted airplane/Wi-Fi {wanted}, Control Center shows {state}. Look at {shot}")
    print("OFFLINE confirmed" if offline else "ONLINE confirmed")


def start(run):
    if (run / "recording.mov").exists():
        die(f"{run} already has a recording. Use a new run folder for each take")
    log = run / "recorder.log"
    recorder = subprocess.Popen([str(settings.BIN / "iphone-record"), CONFIG["deviceName"], str(run / "recording.mov"), str(MAX_RECORDING)],
                                stdout=log.open("w"), stderr=subprocess.STDOUT, start_new_session=True)
    (run / "recorder.pid").write_text(str(recorder.pid))
    for _ in range(80):
        lines = log.read_text().splitlines()
        begun = next((l for l in lines if l.startswith("RECORDING ")), None)
        if begun:
            (run / "recording.json").write_text(json.dumps(dict(start=float(begun.split()[1]))))
            # Opening the capture drops device-use's connection without an error, so it must reconnect now.
            reconnect()
            time.sleep(3)
            print(f"RECORDING, {MAX_RECORDING} s at most")
            return
        if recorder.poll() is not None or any(l.startswith("ERROR") for l in lines):
            die("recorder: " + " ".join(lines))
        time.sleep(0.5)
    recorder.terminate()
    die("the recorder did not start within 40 s")


def stop(run):
    pid = int((run / "recorder.pid").read_text())
    command = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout
    if str(run / "recording.mov") in command:
        os.kill(pid, signal.SIGTERM)
    log = run / "recorder.log"
    for _ in range(60):
        if "SAVED" in log.read_text() or "ERROR" in log.read_text():
            break
        time.sleep(0.5)
    reconnect()
    last = log.read_text().splitlines()[-1]
    print(last) if last.startswith("SAVED") else die(f"recorder: {last}")


def fingerprint():
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, check=True).stdout
    digest = hashlib.sha256(git("diff", "HEAD", "--binary"))
    for name in sorted(filter(None, git("ls-files", "--others", "--exclude-standard", "-z", "--full-name", ":/").split(b"\0"))):
        path = pathlib.Path(os.fsdecode(git("rev-parse", "--show-toplevel").strip())) / os.fsdecode(name)
        digest.update(name + path.read_bytes())
    print(git("rev-parse", "--short", "HEAD").decode().strip(), digest.hexdigest()[:12])


def main():
    args = sys.argv[1:]
    if args == ["fingerprint"]:
        return fingerprint()
    if len(args) < 2 or args[0] not in ("start", "step", "offline", "online", "stop"):
        sys.exit(__doc__)
    CONFIG.update(settings.load())
    run = pathlib.Path(args[1]).resolve()
    run.mkdir(parents=True, exist_ok=True)
    cut = args.index("--") if "--" in args else len(args)
    setup = "--setup" in args[:cut]
    if args[0] == "start":
        start(run)
    elif args[0] == "stop":
        stop(run)
    elif args[0] == "step":
        if cut == len(args) or len(args) < 5:
            sys.exit(__doc__)
        step(run, args[2], args[cut + 1:], setup)
    else:
        network(run, args[0] == "offline", setup)


main()
