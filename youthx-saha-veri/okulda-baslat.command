#!/bin/bash
set -euo pipefail

SITE="$(cd "$(dirname "$0")" && pwd)"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$SITE"
if ! command -v node >/dev/null 2>&1; then
    printf '%s\n' 'Yerel form Node.js 20 veya üstünü gerektirir.' >&2
    exit 1
fi
if [[ -z "${YOUTHX_LAN_IP:-}" ]]; then
    YOUTHX_LAN_IP="$(/usr/sbin/ipconfig getifaddr en0 2>/dev/null || true)"
    export YOUTHX_LAN_IP
fi
node scripts/build.mjs
if [[ ! -x local-data/youthx-qr || scripts/make-qr.swift -nt local-data/youthx-qr ]]; then
    mkdir -p -m 700 local-data
    /usr/bin/swiftc -module-cache-path "${TMPDIR:-/tmp}/youthx-swift-cache" scripts/make-qr.swift -o local-data/youthx-qr ||
        printf '%s\n' 'QR hazırlanamadı. Terminaldeki öğrenci bağlantısını kullanın.' >&2
fi
exec node scripts/local.mjs --lan --open-qr
