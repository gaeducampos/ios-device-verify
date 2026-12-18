"""Finds the project and loads its two ios-device-verify files.

  .claude/ios-device-verify.json         the app: bundle id, scheme, log filters. Shared with the team.
  .claude/ios-device-verify.local.json   the developer's device and evidence settings. Not committed.

As a command: config.py get <key>   prints one value, for shell scripts.
"""
import json, os, pathlib, subprocess, sys

NAME = "ios-device-verify"
BIN = pathlib.Path(os.environ.get("IOS_DEVICE_VERIFY_BIN", "~/Library/Caches/ios-device-verify/bin")).expanduser()
DEFAULT_EVIDENCE = dict(mode="off", maxBytes=10_000_000)
MODES = ("off", "video", "video+logs")


def die(message):
    sys.exit(f"BLOCKED: {message}")


def project_root():
    """The folder that holds .claude/ios-device-verify.json: $IOS_DEVICE_VERIFY_PROJECT, else the nearest one above here."""
    named = os.environ.get("IOS_DEVICE_VERIFY_PROJECT")
    if named:
        return pathlib.Path(named).expanduser().resolve()
    here = pathlib.Path.cwd().resolve()
    for folder in (here, *here.parents):
        if (folder / ".claude" / f"{NAME}.json").exists():
            return folder
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return pathlib.Path(top.stdout.strip()) if top.returncode == 0 else here


def read(path, what):
    if not path.exists():
        die(f"{path} is missing ({what}). Run the plugin's setup skill: /{NAME}:setup")
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as error:
        die(f"{path} is not valid JSON: {error}")


def load():
    """Returns the profile and the personal file as one dictionary; personal values win."""
    root = project_root()
    config = read(root / ".claude" / f"{NAME}.json", "the app profile")
    config.update(read(root / ".claude" / f"{NAME}.local.json", "your device"))
    config["root"] = str(root)
    for key in ("bundleId", "udid", "deviceName"):
        if not config.get(key):
            die(f"'{key}' is not set. Run /{NAME}:setup")
    evidence = {**DEFAULT_EVIDENCE, **config.get("evidence", {})}
    if evidence["mode"] not in MODES:
        die(f"evidence.mode must be one of {', '.join(MODES)}")
    if evidence["mode"] != "off" and not evidence.get("root"):
        die(f"evidence.root is not set in .claude/{NAME}.local.json. The developer chooses where evidence goes: run /{NAME}:setup")
    config["evidence"] = evidence
    return config


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "get":
        sys.exit(__doc__)
    value = load()
    for part in sys.argv[2].split("."):
        value = value.get(part) if isinstance(value, dict) else None
    if value is None:
        sys.exit(1)
    print(value if isinstance(value, str) else json.dumps(value))
