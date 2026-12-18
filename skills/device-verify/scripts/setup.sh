#!/bin/bash
# Checks everything a run needs and builds the Swift tools when missing or outdated. Exit 0 means ready.
# Run it from the project. Every FAIL line says what to do about it.
HERE=$(cd "$(dirname "$0")" && pwd)
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
BIN=${IOS_DEVICE_VERIFY_BIN:-$HOME/Library/Caches/ios-device-verify/bin}
MIN_XCODE=27
MIN_DEVICE_USE=0.11.0
bad=0; fail() { echo "FAIL  $1"; bad=1; }; ok() { echo "ok    $1"; }
value() { python3 "$HERE/config.py" get "$1" 2>/dev/null; }
at_least() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -1)" = "$2" ]; }

xcode=$(xcodebuild -version 2>/dev/null | awk 'NR==1{print $2}')
if [ -n "$xcode" ] && at_least "$xcode" "$MIN_XCODE"; then ok "Xcode $xcode"; else fail "Xcode $MIN_XCODE or later must be selected (found: ${xcode:-none}). Use xcode-select or Xcode > Settings > Locations"; fi

mkdir -p "$BIN"
for t in iphone-record sidebyside sheet; do
  if [ ! -x "$BIN/$t" ] || [ "$HERE/$t.swift" -nt "$BIN/$t" ]; then
    if swiftc -O -suppress-warnings "$HERE/$t.swift" -o "$BIN/$t"; then ok "built $t"; else fail "$t does not compile"; fi
  else ok "$t"; fi
done

if command -v device-use >/dev/null; then
  version=$(device-use --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)
  if at_least "${version:-0}" "$MIN_DEVICE_USE"; then ok "device-use $version"; else fail "device-use $MIN_DEVICE_USE or later is needed (found: ${version:-unknown}). Run: brew upgrade device-use"; fi
else fail "device-use is not installed. Run: brew install mx-iris/tap/device-use (or build it from https://github.com/Mx-Iris/swift-device-use)"; fi

python3 "$HERE/project.py" check || bad=1

if ! python3 "$HERE/config.py" get bundleId >/dev/null 2>"$BIN/.config-error"; then
  fail "$(sed 's/^BLOCKED: //' "$BIN/.config-error")"
else
  udid=$(value udid); ok "project $(value root), app $(value bundleId)"
  if command -v device-use >/dev/null; then
    line=$(device-use devices 2>&1 | grep "$udid")
    case "$line" in ready*) ok "$(value deviceName) ready" ;; *) fail "device not ready: ${line:-$udid is not listed}. Connect the cable, unlock it and trust this Mac" ;; esac
  fi
  if xcrun devicectl device info lockState --device "$udid" --timeout 15 2>/dev/null | grep -q "passcodeRequired: false"; then ok "device unlocked"; else fail "the device is locked or unreachable: unlock it"; fi
fi
rm -f "$BIN/.config-error"

free=$(df -g "$HOME" | awk 'NR==2{print $4}'); if [ "$free" -ge 5 ]; then ok "${free} GB free"; else fail "only ${free} GB free, raw recordings need about 120 MB a minute"; fi
exit $bad
