#!/bin/bash
# Runs project.py against the Tuist and XcodeGen fixtures in every state a developer can leave them in.
# Needs Xcode, tuist and xcodegen. No device. Works on copies, so the repository stays clean.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PROJECT="$ROOT/skills/device-verify/scripts/project.py"
WORK=$(cd "$(mktemp -d)" && pwd -P); trap 'rm -rf "$WORK"' EXIT
export IOS_DEVICE_VERIFY_HOME="$WORK/home"
cp -R "$ROOT/fixtures/tuist-app" "$ROOT/fixtures/xcodegen-app" "$WORK/"
failed=0

# expect <label> <exit code> <text the output must contain> <folder> <project.py arguments…>
# A label with "bundle id" in it must match the whole output.
expect() {
  local label=$1 code=$2 text=$3 folder=$4 out got; shift 4
  out=$(cd "$folder" && python3 "$PROJECT" "$@" 2>&1); got=$?
  if [ "$got" = "$code" ] && { [[ "$label" == *"bundle id"* ]] && [ "$out" = "$text" ] || [[ "$label" != *"bundle id"* && "$out" == *"$text"* ]]; }; then echo "pass  $label"
  else echo "FAIL  $label: expected exit $code with '$text', got exit $got with: $out"; failed=1; fi
}

# tuist keeps a helper process alive that holds a pipe open, so its output goes to a file.
generate() {
  local command="xcodegen generate"; [ "$1" = tuist ] && command="tuist generate --no-open"
  (cd "$WORK/$1-app" && $command >"$WORK/generate.log" 2>&1 </dev/null) || { cat "$WORK/generate.log"; exit 1; }
}
later() { sleep 1.1; "$@"; }  # so a change is clearly newer than the generated project

for kind in tuist xcodegen; do
  app="$WORK/$kind-app"; export IOS_DEVICE_VERIFY_PROJECT="$app"
  [ $kind = tuist ] && { name=Tuist; manifest=Project.swift; container=Fixture.xcworkspace; } \
                    || { name=XcodeGen; manifest=project.yml; container=Fixture.xcodeproj; }

  expect "$kind: not generated" 1 "is not generated. Run: " "$app" check
  expect "$kind: no workspace before generating" 1 "no single Xcode workspace" "$app" workspace

  generate $kind
  expect "$kind: generated" 0 "ok    $name project $container is current" "$app" check
  expect "$kind: workspace" 0 "$app/$container" "$app" workspace
  expect "$kind: found from a subfolder" 0 "is current" "$app/App" check
  expect "$kind: Dev scheme runs the Dev configuration" 0 "Fixture Dev"$'\t'"Dev"$'\t'"Fixture.app" "$app" schemes
  expect "$kind: Release scheme" 0 "Fixture Release"$'\t'"Release"$'\t'"Fixture.app" "$app" schemes
  if (cd "$app" && python3 "$PROJECT" schemes) | grep -q "^FixtureKit"; then echo "FAIL  $kind: a scheme that runs no app is listed"; failed=1
  else echo "pass  $kind: schemes that run no app are left out"; fi
  expect "$kind: bundle id of the Dev configuration" 0 "com.example.fixture.$kind.dev" "$app" bundle-id "Fixture Dev"
  expect "$kind: bundle id of the Release configuration" 0 "com.example.fixture.$kind" "$app" bundle-id "Fixture Release"
  expect "$kind: unknown scheme" 1 "is not a scheme that runs one app" "$app" bundle-id FixtureKit

  later touch "$app/$manifest"
  expect "$kind: manifest changed" 1 "$manifest changed after the $name project was generated" "$app" check
  generate $kind
  expect "$kind: regenerated without a real change" 0 "is current" "$app" check

  later touch "$app/App/FixtureApp.swift"
  expect "$kind: edited file" 0 "is current" "$app" check
  echo "struct Added {}" > "$app/App/Added.swift"
  expect "$kind: new file" 1 "App/Added.swift is not in the generated $name project" "$app" check
  generate $kind
  expect "$kind: regenerated with the new file" 0 "is current" "$app" check
  # The app saved at setup is compared with what the scheme installs now.
  settings=$(cd "$app" && python3 "$ROOT/skills/device-verify/scripts/config.py" path); mkdir -p "$(dirname "$settings")"
  echo '{"scheme": "Fixture Dev", "bundleId": "com.example.fixture.'$kind'.dev"}' > "$settings"
  expect "$kind: saved app still right" 0 "scheme 'Fixture Dev' installs com.example.fixture.$kind.dev" "$app" check
  echo '{"scheme": "Fixture Dev", "bundleId": "com.example.fixture.'$kind'"}' > "$settings"
  expect "$kind: saved app out of date" 1 "now installs com.example.fixture.$kind.dev, but the settings say" "$app" check
  echo '{"scheme": "Renamed", "bundleId": "com.example.fixture.'$kind'"}' > "$settings"
  expect "$kind: saved scheme is gone" 0 "bundle id not confirmed" "$app" check
  rm "$settings"
done

# A scheme Xcode creates by itself has no scheme file: the bundle id still comes from the configuration it runs.
cp -R "$ROOT/fixtures/xcodegen-app" "$WORK/no-schemes"; app="$WORK/no-schemes"; export IOS_DEVICE_VERIFY_PROJECT="$app"
sed -i '' '/^schemes:/,$d' "$app/project.yml"
(cd "$app" && xcodegen generate >"$WORK/generate.log" 2>&1) || { cat "$WORK/generate.log"; exit 1; }
expect "no scheme files: bundle id" 0 "com.example.fixture.xcodegen.dev" "$app" bundle-id Fixture
expect "no scheme files: framework scheme" 1 "is not a scheme that runs one app" "$app" bundle-id FixtureKit
rm -rf "$app"

# XcodeGen only: FixtureKit is a synced folder, which Xcode reads from disk without regenerating.
app="$WORK/xcodegen-app"; export IOS_DEVICE_VERIFY_PROJECT="$app"
later sh -c "echo 'struct Synced {}' > '$app/Kit/Synced.swift'"
expect "xcodegen: new file in a synced folder" 0 "is current" "$app" check

# Two generated projects under one root: the settings have to name the workspace.
export IOS_DEVICE_VERIFY_PROJECT="$WORK"
expect "monorepo: ambiguous" 1 "several generated projects" "$WORK" check
settings=$(cd "$WORK" && python3 "$ROOT/skills/device-verify/scripts/config.py" path)
mkdir -p "$(dirname "$settings")" && echo '{"workspace": "tuist-app/Fixture.xcworkspace"}' > "$settings"
expect "monorepo: workspace named in the settings" 0 "Tuist project Fixture.xcworkspace is current" "$WORK" check
expect "monorepo: workspace" 0 "$WORK/tuist-app/Fixture.xcworkspace" "$WORK" workspace
echo '{"workspace": "tuist-app/Gone.xcworkspace"}' > "$settings"
expect "monorepo: named workspace is missing" 1 "is not generated" "$WORK" check
rm "$settings"

# An ordinary project, with no manifest, passes untouched.
rm "$WORK/xcodegen-app/project.yml"; export IOS_DEVICE_VERIFY_PROJECT="$WORK/xcodegen-app"
expect "ordinary project" 0 "ok    Xcode project Fixture.xcodeproj" "$WORK/xcodegen-app" check

# A committed project at the root wins over a manifest in an example folder below it.
mkdir -p "$WORK/Plain.xcodeproj" && touch "$WORK/Plain.xcodeproj/project.pbxproj"; export IOS_DEVICE_VERIFY_PROJECT="$WORK"
expect "ordinary project above a generated example" 0 "ok    Xcode project Plain.xcodeproj" "$WORK" check

[ $failed = 0 ] && echo "all passed" || echo "some checks failed"
exit $failed
