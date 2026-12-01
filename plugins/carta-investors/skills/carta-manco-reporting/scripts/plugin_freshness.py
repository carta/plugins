#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""carta-manco-reporting plugin freshness check. Twin of
plugins/capital-activity/scripts/plugin_freshness.py — same on-disk layout
(Claude Code's marketplace pointer and plugin cache), different plugin
(`carta-investors`, the one this skill ships inside) and message.

Claude Code reads a plugin once, at session startup. When `carta update` /
`carta sync-marketplace` fetches a newer carta-investors build to disk, an
already-running session keeps executing the older cached copy. Worse here:
`serve.py`'s dashboard server can stay up across invocations (Step 5a reuses
it rather than relaunching, until its own idle timeout) — so a fresh session
that reloads the plugin still gets served by an old-build dashboard, since
reloading a session's own skill instructions does nothing to an already-
running subprocess. `record_running_plugin_root()` lets a launch leave a
trail the *next* `--reopen` can check against, since reuse never re-launches
and so never re-resolves `$CLAUDE_PLUGIN_ROOT` for itself.

`stale_notice()` compares a plugin root's version against the version
available in the active marketplace build on disk, and returns a plain
notice when the on-disk build is newer: the build on disk is already
current by then, so the step that's missing is `/reload-plugins`, for the
next *launch* to pick it up — informational only, since nothing here can
refresh an already-running dashboard without relaunching it.
`serve.py` calls it once at launch for its own build, and again on every
`--reopen` for whichever build the reused dashboard actually recorded.

Invariants:
- Never raises. Any error, missing file, or unparseable version returns None.
- Returns None when the marketplace is pinned to a local dev build (the
  marketplace-pin workflow), so it does not nag during skill development.
- Returns None when the loaded version is already current.
"""

import json
import os
import sys
from pathlib import Path

# The released build that `carta update` / `carta sync-marketplace` refreshes.
CANONICAL_MARKETPLACE = os.path.expanduser("~/.carta/claude-marketplace")
PLUGIN_REL_PATH = "plugins/carta-investors/.claude-plugin/plugin.json"
# A plugin root resolving outside this tree means a pinned / dev build.
PLUGIN_CACHE_ROOT = os.path.expanduser("~/.claude/plugins/cache")


def _read_version(plugin_json_path):
    try:
        with open(plugin_json_path, encoding="utf-8") as fh:
            return json.load(fh).get("version")
    except Exception:
        return None


def _parse_semver(version):
    """('4.53.0' -> (4, 53, 0)). Returns None if it isn't numeric semver."""
    if not isinstance(version, str):
        return None
    out = []
    for part in version.strip().split("."):
        # Take the leading integer so pre-release suffixes like '0-rc1' collapse
        # to their release (intentional: this is stale detection, not ordering).
        digits = ""
        for ch in part:
            if ch.isdigit():
                digits += ch
            else:
                break
        if not digits:
            return None
        out.append(int(digits))
    return tuple(out) if out else None


def _active_marketplace_path():
    """Where the carta-development-tools marketplace currently points.

    Read from settings.json first (the pointer Claude Code reads at startup),
    falling back to known_marketplaces.json, then to the canonical build.
    """
    candidates = [
        (
            os.path.expanduser("~/.claude/settings.json"),
            lambda d: d.get("extraKnownMarketplaces", {})
            .get("carta-development-tools", {})
            .get("source", {})
            .get("path"),
        ),
        (
            os.path.expanduser("~/.claude/plugins/known_marketplaces.json"),
            lambda d: d.get("carta-development-tools", {})
            .get("source", {})
            .get("path"),
        ),
    ]
    for path, extract in candidates:
        try:
            with open(path, encoding="utf-8") as fh:
                value = extract(json.load(fh))
            if value:
                return os.path.expanduser(value)
        except Exception:
            continue
    return CANONICAL_MARKETPLACE


def _is_pinned(plugin_root, active_marketplace):
    """True when running a local/dev build rather than the released one."""
    # Marketplace source repointed away from the canonical build.
    if os.path.realpath(active_marketplace) != os.path.realpath(CANONICAL_MARKETPLACE):
        return True
    # Plugin root (after following symlinks) lives outside the install cache —
    # e.g. a marketplace-pin symlink into ~/projects.
    real_root = os.path.realpath(plugin_root)
    if not real_root.startswith(os.path.realpath(PLUGIN_CACHE_ROOT) + os.sep):
        return True
    return False


def _running_plugin_root(explicit=None):
    """The carta-investors plugin build this session actually loaded.

    Prefer an explicit path, then $CLAUDE_PLUGIN_ROOT, then this module's own
    location (skills/carta-manco-reporting/scripts/ -> plugin root) so it
    works when imported in-process.
    """
    if explicit:
        return explicit
    env = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if env:
        return env
    return str(Path(__file__).resolve().parents[3])


PLUGIN_ROOT_RECORD_NAME = ".plugin-root"


def record_running_plugin_root(data_dir, plugin_root=None):
    """Leave this launch's plugin root in data_dir, for a later --reopen to read back.

    Never raises — a write failure leaves the next --reopen with no record, and it
    then reports nothing.
    """
    try:
        (Path(data_dir) / PLUGIN_ROOT_RECORD_NAME).write_text(_running_plugin_root(plugin_root))
    except Exception:
        pass


def recorded_plugin_root(data_dir):
    """The plugin root record_running_plugin_root() last wrote for data_dir, or None.

    None (never a guess) when no launch ever recorded a root for data_dir — a
    dashboard started by a build whose main() never writes this record, say —
    since falling back to the *reopening* process's own plugin root would check
    the wrong build: the one asking to reuse, not the one actually serving.
    """
    try:
        return (Path(data_dir) / PLUGIN_ROOT_RECORD_NAME).read_text().strip() or None
    except Exception:
        return None


def stale_notice(plugin_root=None):
    """Return a plain-text notice if a newer carta-investors build is on disk, else None.

    Never raises.
    """
    try:
        plugin_root = _running_plugin_root(plugin_root)
        active = _active_marketplace_path()
        if _is_pinned(plugin_root, active):
            return None

        running = _read_version(
            os.path.join(plugin_root, ".claude-plugin", "plugin.json")
        )
        available = _read_version(os.path.join(active, PLUGIN_REL_PATH))

        running_v = _parse_semver(running)
        available_v = _parse_semver(available)
        if running_v is None or available_v is None:
            return None

        # Pad to equal length so "4.53" and "4.53.0" compare equal rather than
        # the shorter tuple sorting first (which would spuriously flag stale).
        width = max(len(running_v), len(available_v))
        running_v += (0,) * (width - len(running_v))
        available_v += (0,) * (width - len(available_v))
        if available_v <= running_v:
            return None

        return (
            "[serve] WARNING: this dashboard is running carta-investors v{running}, "
            "but v{available} is already on disk. It keeps serving v{running} until "
            "it is next launched; run /reload-plugins so that launch uses v{available}."
        ).format(running=running, available=available)
    except Exception:
        # A freshness check must never break the dashboard.
        return None


if __name__ == "__main__":
    notice = stale_notice()
    if notice:
        print(notice)
    sys.exit(0)
