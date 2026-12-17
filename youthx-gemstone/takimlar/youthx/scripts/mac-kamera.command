#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
scripts/gemstone-ekran.command --direct-url >/dev/null
app="$PWD/build/YouthX Kamera.app"
source_dir=scripts/mac-camera
bin="$app/Contents/MacOS/YouthXCamera"
if [[ ! -x "$bin" || "$source_dir/main.m" -nt "$bin" || "$source_dir/Info.plist" -nt "$bin" ]]; then
    mkdir -p "$app/Contents/MacOS"
    cp "$source_dir/Info.plist" "$app/Contents/"
    clang -O2 -fobjc-arc -fmodules -fmodules-cache-path="$PWD/runs/clang-cache" \
        -framework Cocoa -framework AVFoundation -framework CoreMedia -framework CoreVideo \
        "$source_dir/main.m" -o "$bin"
    codesign --force --sign - "$app"
fi
if [[ ${1:-} != --build ]]; then
    mkdir -p runs
    open --stderr "$PWD/runs/mac-sender.log" "$app"
fi
