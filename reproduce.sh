#!/bin/sh
# Sole package entry point; no installs, downloads or runtime discovery.
set -eu
unset PYTHONOPTIMIZE PYTHONPATH PYTHONHOME PYTHONUSERBASE PYTHONPYCACHEPREFIX PYTHONSTARTUP
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 LC_ALL=C TZ=UTC
umask 077
D=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
[ -x /usr/bin/sandbox-exec ] || { printf '%s\n' 'macOS sandbox-exec is required' >&2; exit 69; }
if [ "$#" = 1 ] && [ "$1" = --verify-only ]; then
    exec /usr/bin/sandbox-exec -p '(version 1) (allow default) (deny network*) (deny file-write*)' \
        "${VERIFY_PYTHON:-python3}" -B "$D/tools/verify.py" "$D"
fi
if [ "$#" != 1 ] || [ "${1#-}" != "$1" ]; then
    printf '%s\n' 'Usage: ./reproduce.sh --verify-only | NEW_OUTPUT_DIRECTORY' >&2; exit 64
fi
case "${RENDER_PYTHON:-}" in /*) [ -x "$RENDER_PYTHON" ] || exit 69 ;; *)
    printf '%s\n' 'Set RENDER_PYTHON (and optionally DECODE_PYTHON) to absolute executable paths' >&2; exit 69;; esac
case "${DECODE_PYTHON:-}" in '') ;; /*) [ -x "$DECODE_PYTHON" ] || exit 69 ;; *) exit 69;; esac
export RENDER_PYTHON DECODE_PYTHON="${DECODE_PYTHON:-}"
parent=$(CDPATH= cd -- "$(dirname -- "$1")" && pwd -P)
name=$(basename -- "$1")
case "$name" in ''|.|..) exit 64;; esac
case "$parent/" in "$D/"*) printf '%s\n' 'Output must be outside the package' >&2; exit 64;; esac
W="$parent/$name"
mkdir -m 700 -- "$W"
policy='(version 1) (allow default) (deny network*)
(deny file-write* (require-not (require-any (subpath (param "OUT")) (literal "/dev/null"))))'
if [ -n "${ESS_ISOLATION_ROOT:-}" ]; then
    # Optional test mode: also deny reads under ESS_ISOLATION_ROOT except this package, the output and the two runtimes.
    env_root() { CDPATH= cd -- "$(dirname -- "$1")/.." && pwd -P; }
    ER=$(env_root "$RENDER_PYTHON"); ED=$ER; [ -z "$DECODE_PYTHON" ] || ED=$(env_root "$DECODE_PYTHON")
    exec /usr/bin/sandbox-exec -D "OUT=$W" -D "PKG=$D" -D "ISO=$ESS_ISOLATION_ROOT" -D "ER=$ER" -D "ED=$ED" -p "$policy
(deny file-read-data (require-all (subpath (param \"ISO\")) (require-not (require-any (subpath (param \"PKG\")) (subpath (param \"OUT\")) (subpath (param \"ER\")) (subpath (param \"ED\"))))))" \
        "$RENDER_PYTHON" -B "$D/tools/replay.py" "$W"
fi
exec /usr/bin/sandbox-exec -D "OUT=$W" -p "$policy" "$RENDER_PYTHON" -B "$D/tools/replay.py" "$W"
