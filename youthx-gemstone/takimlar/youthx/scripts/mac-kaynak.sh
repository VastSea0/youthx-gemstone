#!/bin/bash
# SSH stdin carries only native NV12. FD 3 returns one-byte frame requests.
set -eu
if [[ -t 0 || -z "${SSH_CONNECTION:-}" ]]; then
    echo "Kamerayı MacBook'ta scripts/mac-kamera.command ile başlatın." >&2
    exit 1
fi
cd "$(dirname "$0")/.."
export DISPLAY=:1 OPENBLAS_NUM_THREADS=1
unset PYTHONPATH
mkdir -p runs
exec 9>runs/mac-camera.lock
flock -n 9 || exit 1
log=$(mktemp runs/mac-camera.XXXXXX)
echo "$log" >runs/mac-camera-latest
echo $$ >runs/mac-camera-pid
exec 3>&1
if [[ -f runs/dual/pair-int8.onnx && -f runs/dual/pair.json ]]; then
    exec ./scripts/denetim.sh --mac-camera --pair >"$log" 2>&1
fi
exec ./scripts/denetim.sh --mac-camera --auto-start >"$log" 2>&1
