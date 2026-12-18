"""Finds the Xcode project to run, and checks that a generated one is there and current.

A Tuist or XcodeGen project is generated from a manifest and usually not committed. Xcode builds whatever
was generated last: a missing project cannot run, and an outdated one builds without the change under test.

As a command, from the project:
  project.py check               "ok" and "FAIL" lines like setup.sh prints; exit 1 on any FAIL
  project.py workspace           the .xcworkspace or .xcodeproj to open in Xcode
  project.py schemes             every scheme that runs an app: name, run configuration, product (tab-separated)
  project.py bundle-id <scheme>  the bundle id that scheme installs on the device
"""
import json, os, pathlib, re, subprocess, sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import config

SKIPPED = {".git", ".build", "build", "Derived", "DerivedData", "Pods", "Carthage", "node_modules"}
BUNDLES = (".xcodeproj", ".xcworkspace", ".xcframework", ".framework", ".app", ".bundle", ".xcassets")
SOURCES = (".swift", ".m", ".mm", ".c", ".cpp")
TUIST = ("Tuist.swift", "Workspace.swift", "Project.swift")
XCODEGEN = ("project.yml", "project.yaml")
NAMES = {"tuist": "Tuist", "xcodegen": "XcodeGen"}


def find(top, depth=None):
    """Every file and bundle below top. Build output, dependencies and the inside of bundles are skipped."""
    for folder, folders, files in os.walk(top):
        here = pathlib.Path(folder)
        yield from (here / name for name in files)
        yield from (here / name for name in folders if name.endswith(BUNDLES))
        deep = depth is not None and len(here.relative_to(top).parts) >= depth
        folders[:] = [] if deep else [name for name in folders if name not in SKIPPED and not name.endswith(BUNDLES)]


def generator(folder):
    if any((folder / name).exists() for name in TUIST) or (folder / "Tuist").is_dir():
        return "tuist"
    return "xcodegen" if any((folder / name).exists() for name in XCODEGEN) else None


def detect(root, start):
    """(generator, the folder its manifest is in), looking up from start and then below the project root.
    The generator is None for an ordinary project and "several" when the settings have to say which one."""
    inside = [folder for folder in (start, *start.parents) if folder == root or root in folder.parents] or [root]
    found = [(generator(folder), folder) for folder in inside if generator(folder)]
    if found:
        kind = found[0][0]
        # A Tuist workspace has a manifest in every module folder: the outermost one is where it is generated.
        return kind, [folder for name, folder in found if name == kind][-1] if kind == "tuist" else found[0][1]
    if (root / "Package.swift").exists() or any(root.glob("*.xcworkspace")) or any(root.glob("*.xcodeproj")):
        return None, start  # the root is a project itself: a manifest below it belongs to an example or a tool
    below = {path.parent for path in find(root, 3) if path.name in TUIST + XCODEGEN}
    below = sorted(folder for folder in below if not any(other in folder.parents for other in below))
    if len(below) == 1:
        return generator(below[0]), below[0]
    return ("several", below) if below else (None, start)


def only(paths):
    paths = sorted(paths)
    return paths[0] if len(paths) == 1 else None


def container_in(folder, root):
    """The one workspace in the folder, else the one project; a workspace wins because the project alone
    may not build. An ordinary project is also looked for a few folders below the root."""
    for suffix in (".xcworkspace", ".xcodeproj"):
        here = sorted(folder.glob(f"*{suffix}"))
        if here:
            return only(here)
    for suffix in (".xcworkspace", ".xcodeproj"):
        below = [path for path in find(root, 3) if path.name.endswith(suffix)]
        if below:
            return only(below)
    return None


def project():
    """(root, generator, manifest folder, container). The settings' `workspace` wins over what is found."""
    root = config.project_root()
    saved = config.peek().get("workspace")
    container = (root / pathlib.Path(saved).expanduser()).resolve() if saved else None
    kind, base = detect(root, container.parent if container else pathlib.Path.cwd().resolve())
    if not container and kind != "several":
        container = container_in(base, root if kind is None else base)
    return root, kind, base, container


def manifests(kind, base):
    """The files the project is generated from."""
    if kind == "tuist":
        return [path for path in find(base) if path.is_file() and (path.name in TUIST or (
            "Tuist" in path.relative_to(base).parts and path.suffix in (".swift", ".resolved")))]
    seen, waiting = [], [next(base / name for name in XCODEGEN if (base / name).exists())]
    while waiting:  # a spec can include other specs
        spec = waiting.pop()
        seen.append(spec)
        for mentioned in re.findall(r"[\w./-]+\.ya?ml", spec.read_text(errors="replace")):
            other = (spec.parent / mentioned).resolve()
            if other.is_file() and other not in seen + waiting:
                waiting.append(other)
    return seen


def projects(container):
    """The .xcodeproj folders a container builds: itself, or the ones its workspace lists."""
    if container.suffix == ".xcodeproj":
        return [container]
    data = container / "contents.xcworkspacedata"
    listed = re.findall(r'location\s*=\s*"\w+:([^"]+\.xcodeproj)"', data.read_text()) if data.exists() else []
    return [path for path in ((container.parent / name).resolve() for name in listed) if path.is_dir()]


def unlisted(base, texts, generated):
    """Source files created since the project was generated that it does not build. An edited file is
    already named in the project; a new one is not, unless it is in a synced folder or a Swift package."""
    text = "\n".join(texts)
    synced = [path.strip('"').strip("/") for path in
              re.findall(r"isa = PBXFileSystemSynchronizedRootGroup;.*?\bpath = (\"[^\"]+\"|[^;]+);", text, re.S)]
    files = [path for path in find(base) if path.is_file()]
    packages = {path.parent for path in files if path.name == "Package.swift"}
    missing = []
    for path in files:
        relative = path.relative_to(base)
        if (path.suffix in SOURCES and path.name not in TUIST and "Tuist" not in relative.parts
                and path.stat().st_mtime > generated and path.name not in text
                and not any(package in path.parents for package in packages)
                and not any(f"/{folder}/" in f"/{relative.as_posix()}" for folder in synced)):
            missing.append(relative)
    return sorted(missing)


def check():
    root, kind, base, container = project()
    if kind == "several":
        return [f"FAIL  several generated projects are below {root} ({', '.join(str(b.relative_to(root)) for b in base)}). "
                f"Run /{config.NAME}:setup so the settings name this app's workspace"]
    if kind is None:
        if config.peek().get("workspace") and not container.exists():
            return [f"FAIL  {container} is missing. Run /{config.NAME}:setup to name the workspace again"]
        return [f"ok    Xcode project {container.name if container else 'is the one open in Xcode'}", *saved_app(container)]
    where = "" if base == pathlib.Path.cwd().resolve() else f"cd {base} && "
    install = "tuist install && " if (base / "Tuist" / "Package.swift").exists() else ""
    how = f"Run: {where}{install + 'tuist generate --no-open' if kind == 'tuist' else 'xcodegen generate'} " \
          f"(or this project's own generate command)"
    built = [path / "project.pbxproj" for path in projects(container)] if container and container.exists() else []
    built = [path for path in built if path.exists()]
    if not built:
        return [f"FAIL  the {NAMES[kind]} project in {base} is not generated. {how}"]
    # Tuist leaves an unchanged project.pbxproj alone but always rewrites the shared schemes and settings.
    rewritten = [file for holder in (container, *projects(container)) for file in holder.glob("xcshareddata/**/*") if file.is_file()]
    generated = max(path.stat().st_mtime for path in built + rewritten)
    changed = sorted(path for path in manifests(kind, base) if path.stat().st_mtime > generated)
    if changed:
        more = f" and {len(changed) - 1} more" if len(changed) > 1 else ""
        return [f"FAIL  {changed[0].relative_to(base)}{more} changed after the {NAMES[kind]} project was generated. {how}"]
    missing = unlisted(base, [path.read_text(errors="replace") for path in built], generated)
    if missing:
        more = f" and {len(missing) - 1} more" if len(missing) > 1 else ""
        return [f"FAIL  {missing[0]}{more} is not in the generated {NAMES[kind]} project, so Xcode would build without it. {how}"]
    return [f"ok    {NAMES[kind]} project {container.name} is current", *saved_app(container)]


def schemes(container):
    """(name, run configuration, product, scheme file) of every scheme that runs an app, shared or personal."""
    found = {}
    for holder in (container, *projects(container)):
        for file in sorted([*holder.glob("xcshareddata/xcschemes/*.xcscheme"),
                            *holder.glob("xcuserdata/*.xcuserdatad/xcschemes/*.xcscheme")]):
            try:
                launch = ET.parse(file).getroot().find("LaunchAction")
            except ET.ParseError:
                continue
            runs = launch.find("BuildableProductRunnable/BuildableReference") if launch is not None else None
            if runs is not None and runs.get("BuildableName", "").endswith(".app"):
                found.setdefault(file.stem, (file.stem, launch.get("buildConfiguration", ""), runs.get("BuildableName")))
    return sorted(found.values())


def bundle_id(container, scheme):
    """Asks xcodebuild for the bundle id of the app the scheme runs, in the configuration it runs it in.
    A scheme Xcode created by itself has no file to read: xcodebuild then picks its configuration."""
    known = [entry for entry in schemes(container) if entry[0] == scheme]
    command = ["xcodebuild", "-workspace" if container.suffix == ".xcworkspace" else "-project", str(container),
               "-scheme", scheme, "-showBuildSettings", "-json"]
    if known and known[0][1]:
        command += ["-configuration", known[0][1]]
    result = subprocess.run(command, capture_output=True, text=True, timeout=600)
    if result.returncode != 0 or "[" not in result.stdout:
        sys.exit(f"xcodebuild could not read the build settings of '{scheme}': {(result.stderr.strip().splitlines() or ['no output'])[-1]}")
    apps = [target["buildSettings"] for target in json.loads(result.stdout[result.stdout.index("["):])
            if target["buildSettings"].get("WRAPPER_EXTENSION") == "app"]
    if known:
        apps = [settings for settings in apps if settings.get("FULL_PRODUCT_NAME") == known[0][2]]
    if len(apps) != 1:
        sys.exit(f"'{scheme}' is not a scheme that runs one app. `project.py schemes` lists the ones that do")
    return apps[0]["PRODUCT_BUNDLE_IDENTIFIER"]


def saved_app(container):
    """Compares the bundle id in the settings with the one the saved scheme installs now."""
    saved = config.peek()
    if not (container and container.exists() and saved.get("scheme") and saved.get("bundleId")):
        return []
    try:
        now = bundle_id(container, saved["scheme"])
    except SystemExit as stop:
        return [f"ok    bundle id not confirmed: {stop}"]
    if now != saved["bundleId"]:
        return [f"FAIL  the scheme '{saved['scheme']}' now installs {now}, but the settings say {saved['bundleId']}. "
                f"Run /{config.NAME}:setup to choose the app again"]
    return [f"ok    scheme '{saved['scheme']}' installs {now}"]


if __name__ == "__main__":
    arguments = sys.argv[1:]
    if arguments == ["check"]:
        lines = check()
        print("\n".join(lines))
        sys.exit(any(line.startswith("FAIL") for line in lines))
    container = project()[3]
    if arguments[:1] not in (["workspace"], ["schemes"], ["bundle-id"]) or len(arguments) != (2 if arguments[0] == "bundle-id" else 1):
        sys.exit(__doc__)
    if not container or not container.exists():
        sys.exit("no single Xcode workspace or project was found here. Run `project.py check`")
    if arguments == ["workspace"]:
        print(container)
    elif arguments == ["schemes"]:
        print("\n".join("\t".join(entry) for entry in schemes(container)))
    else:
        print(bundle_id(container, arguments[1]))
