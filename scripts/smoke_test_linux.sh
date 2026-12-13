#!/usr/bin/env bash
# Start a packaged AALC archive under Xvfb and fail on startup errors.
set -euo pipefail

archive="${1:-}"
if [[ -z "$archive" ]]; then
    echo "usage: $0 <AALC_*.tar.gz|AALC_*.tar.zst>" >&2
    exit 2
fi
if [[ ! -f "$archive" ]]; then
    echo "archive not found: $archive" >&2
    exit 2
fi
if ! command -v xvfb-run >/dev/null 2>&1; then
    echo "xvfb-run not found; install xvfb and xauth to run this smoke test" >&2
    exit 2
fi

workdir="$(mktemp -d)"
trap 'rm -rf "$workdir"' EXIT

case "$archive" in
    *.tar.gz|*.tgz) tar -xzf "$archive" -C "$workdir" ;;
    *.tar.zst) tar --zstd -xf "$archive" -C "$workdir" ;;
    *) tar -xf "$archive" -C "$workdir" ;;
esac
app_dir="$workdir/AALC"
log="$workdir/aalc-smoke.log"

set +e
xvfb-run -a -s "-screen 0 1920x1080x24" bash -c '
    set -euo pipefail
    cd "$1"
    QT_QPA_PLATFORM=xcb ./AALC > "$2" 2>&1 &
    app_pid=$!
    sleep 15
    if ! kill -0 "$app_pid" 2>/dev/null; then
        cat "$2"
        exit 1
    fi
    kill "$app_pid" 2>/dev/null || true
    for _ in 1 2 3 4 5; do
        kill -0 "$app_pid" 2>/dev/null || break
        sleep 1
    done
    kill -9 "$app_pid" 2>/dev/null || true
    wait "$app_pid" 2>/dev/null || true
' _ "$app_dir" "$log"
status=$?
set -e

if [[ $status -ne 0 ]]; then
    echo "AALC exited during the startup smoke test (status $status)" >&2
    [[ -f "$log" ]] && cat "$log"
    exit "$status"
fi

if grep -qE "Traceback|Failed to execute script|No module named" "$log"; then
    echo "AALC logged a startup error" >&2
    cat "$log"
    exit 1
fi

echo "smoke test passed: $archive"
