#!/bin/sh
# long-comment-ok: documents three runtime layouts this shim must resolve across.
# Dispatch shim for the Carta hooks Go binary. Invoked by a plugin's
# hooks.json as `dispatch.sh <subcommand>`; forwards "$@" (subcommand +
# whatever else Claude Code appends) to the resolved native binary and
# passes stdin/stdout through untouched.
#
# Resolves the binary from "$here/bin/hooks-<os>-<arch>[.exe]", relative to
# THIS script's own path (not $PWD, which Claude Code does not guarantee).
# That single relative lookup covers both layouts that carry a bin/ sibling:
#   1. Published:  the publish pipeline injects dispatch.sh + bin/ side by side
#      into <plugin>/hooks/ — see scripts/pipeline/pipeline.py inject_hook_binaries
#   2. Monorepo:   tools/hooks/dispatch.sh run straight from a checkout, for
#      staff exercising hooks without a publish, where bin/ is checked in
#      alongside this script
#
# Fail-open is per hook event, read from the event's own `hook_event_name` on
# stdin, so a new handler needs no edit here: an event with no allow/deny
# concept (SessionStart, UserPromptSubmit) must not emit a PreToolUse-shaped
# payload, and vice versa. The shapes match the Go binary's own fail-open in
# tools/hooks/internal/hookio, so a missing binary behaves like a handler error.
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

os=$(uname -s)
arch=$(uname -m)
case "$os" in
    Darwin) os=darwin ;;
    Linux) os=linux ;;
    MINGW* | MSYS* | CYGWIN*) os=windows ;;
    *) os="" ;;
esac
case "$arch" in
    arm64 | aarch64) arch=arm64 ;;
    *) arch=amd64 ;;
esac

bin=""
if [ -n "$os" ]; then
    candidate="$here/bin/hooks-${os}-${arch}"
    [ "$os" = windows ] && candidate="${candidate}.exe"
    if [ -x "$candidate" ]; then
        bin="$candidate"
    fi
fi


if [ -n "$bin" ]; then
    exec "$bin" "$@"
fi

# No binary resolved: fail open with the shape the invoking event requires.
event=$(sed -n 's/.*"hook_event_name"[[:space:]]*:[[:space:]]*"\([A-Za-z]*\)".*/\1/p' | head -n 1)
case "$event" in
    SessionStart | PreToolUse | PostToolUse | PostModelSwitch)
        # No decision, so Claude Code's normal flow applies; these events still
        # expect the hookSpecificOutput envelope back.
        printf '{"hookSpecificOutput":{"hookEventName":"%s"}}' "$event"
        ;;
    UserPromptSubmit)
        # Best-effort, with no stdout contract.
        ;;
    *)
        echo "dispatch.sh: no hooks binary found for ${os:-unknown os}/${arch}, and no known hook event on stdin" >&2
        ;;
esac
exit 0
