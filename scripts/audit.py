#!/usr/bin/env python3
"""Structural check of the plugin, run by CI. Exits 1 and lists every problem found.

Checks: manifests parse and agree on name and version; every skill, rule and command has its
frontmatter; every `rules/…`, `references/…`, `assets/…` and `scripts/…` path a skill mentions exists;
the rule index lists exactly the rule files; no project-specific or personal values slipped in.
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
problems = []


def frontmatter(path):
    text = path.read_text()
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        problems.append(f"{path.relative_to(ROOT)}: no frontmatter")
        return {}
    return dict(line.split(":", 1) for line in match[1].splitlines() if re.match(r"^[A-Za-z-]+:", line))


def need(path, keys):
    found = frontmatter(path)
    for key in keys:
        if not found.get(key, "").strip():
            problems.append(f"{path.relative_to(ROOT)}: frontmatter needs '{key}'")


plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
entry = market["plugins"][0]
if entry["name"] != plugin["name"]:
    problems.append("marketplace.json and plugin.json disagree on the plugin name")
if entry.get("version", plugin["version"]) != plugin["version"]:
    problems.append("marketplace.json and plugin.json disagree on the version")
if f"## {plugin['version']}" not in (ROOT / "CHANGELOG.md").read_text():
    problems.append(f"CHANGELOG.md has no entry for {plugin['version']}")

for skill in sorted((ROOT / "skills").glob("*/SKILL.md")):
    need(skill, ["name", "description"])
    folder, text = skill.parent, skill.read_text()
    for mentioned in sorted(set(re.findall(r"`((?:rules|references|assets|scripts)/[\w./-]+\.\w+)`", text))):
        if not (folder / mentioned).exists():
            problems.append(f"{skill.relative_to(ROOT)}: mentions {mentioned}, which does not exist")
    rules = sorted(p.name for p in (folder / "rules").glob("*.md") if p.name != "_sections.md") if (folder / "rules").is_dir() else []
    if rules:
        index = (folder / "rules/_sections.md").read_text()
        listed = sorted(re.findall(r"^- `([\w-]+\.md)`", index, re.M))
        if listed != rules:
            problems.append(f"{folder.relative_to(ROOT)}/rules/_sections.md lists {listed}, the folder has {rules}")
        for name in rules:
            need(folder / "rules" / name, ["title", "impact"])
            if f"rules/{name}" not in text:
                problems.append(f"{skill.relative_to(ROOT)}: rule {name} is not in the rules table")

for command in sorted((ROOT / "commands").glob("*.md")):
    need(command, ["description"])

template = ROOT / "skills/device-verify/assets/templates/settings.json"
json.loads(template.read_text())

banned = re.compile(r"\b0000[0-9A-F]{4}-[0-9A-F]{16}\b|/Users/\w+")
for path in ROOT.rglob("*"):
    if path.is_file() and ".git" not in path.parts and path.suffix in (".md", ".py", ".sh", ".swift", ".json"):
        for number, line in enumerate(path.read_text().splitlines(), 1):
            if banned.search(line) and "00000000-0000000000000000" not in line and "/Users/<" not in line:
                problems.append(f"{path.relative_to(ROOT)}:{number}: personal value")

print("\n".join(problems) if problems else "audit ok")
sys.exit(1 if problems else 0)
