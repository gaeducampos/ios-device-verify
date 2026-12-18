"""Finds the project and loads its ios-device-verify settings.

Settings live outside the project, so the plugin adds no files to a repository:

  ~/.config/ios-device-verify/projects/<project>.json   everything: the app, the device, evidence

A team that wants to share the app part can commit .claude/ios-device-verify.json in the project.
It is optional and read first; values in the personal file win.

As a command:
  config.py path        prints the personal file for this project
  config.py get <key>   prints one value, for shell scripts
"""
import json, os, pathlib, re, subprocess, sys

NAME = "ios-device-verify"
HOME = pathlib.Path(os.environ.get("IOS_DEVICE_VERIFY_HOME", "~/.config/ios-device-verify")).expanduser()
BIN = pathlib.Path(os.environ.get("IOS_DEVICE_VERIFY_BIN", "~/Library/Caches/ios-device-verify/bin")).expanduser()
MODES = ("off", "video", "video+logs")


def die(message):
    sys.exit(f"BLOCKED: {message}")


def project_root():
    """$IOS_DEVICE_VERIFY_PROJECT, else the nearest folder with a shared profile, else the git root, else here."""
    named = os.environ.get("IOS_DEVICE_VERIFY_PROJECT")
    if named:
        return pathlib.Path(named).expanduser().resolve()
    here = pathlib.Path.cwd().resolve()
    for folder in (here, *here.parents):
        if (folder / ".claude" / f"{NAME}.json").exists():
            return folder
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return pathlib.Path(top.stdout.strip()).resolve() if top.returncode == 0 else here


def personal_file(root):
    return HOME / "projects" / (re.sub(r"[^A-Za-z0-9]+", "-", str(root)).strip("-") + ".json")


def read(path):
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as error:
        die(f"{path} is not valid JSON: {error}")


def load():
    """Returns the optional shared profile and the personal file as one dictionary; personal values win."""
    root = project_root()
    shared, personal = root / ".claude" / f"{NAME}.json", personal_file(root)
    if not personal.exists():
        die(f"this project is not set up yet ({personal} is missing). Run /{NAME}:setup")
    config = read(shared) if shared.exists() else {}
    config.update(read(personal))
    config["root"] = str(root)
    for key in ("bundleId", "udid", "deviceName"):
        if not config.get(key):
            die(f"'{key}' is not set in {personal}. Run /{NAME}:setup")
    evidence = {"mode": "off", "maxBytes": 10_000_000, **config.get("evidence", {})}
    if evidence["mode"] not in MODES:
        die(f"evidence.mode must be one of {', '.join(MODES)}")
    if evidence["mode"] != "off" and not evidence.get("root"):
        die(f"evidence.root is not set in {personal}. The developer chooses where evidence goes: run /{NAME}:setup")
    config["evidence"] = evidence
    return config


if __name__ == "__main__":
    if sys.argv[1:] == ["path"]:
        print(personal_file(project_root()))
    elif len(sys.argv) == 3 and sys.argv[1] == "get":
        value = load()
        for part in sys.argv[2].split("."):
            value = value.get(part) if isinstance(value, dict) else None
        if value is None:
            sys.exit(1)
        print(value if isinstance(value, str) else json.dumps(value))
    else:
        sys.exit(__doc__)
