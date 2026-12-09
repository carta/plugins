# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""List the files a user dropped for upload, opening every zip, with each file's size.

long-comment-ok: argument and output contract the skill reads
Usage:
    uv run open_files.py --out <folder> <path> [<path> ...]

Prints one JSON document: `files[]` ({path, name, source, size}; `source` is the
zip a file came from, or null) and `skipped[]` ({name, source, reason}). The skill
pre-approves this script instead of `ls` and `unzip`, so a zip of any size costs
the user one approval at most. It reads no file contents beyond the zips it opens.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional, Sequence

_LIB = next(p for p in Path(__file__).resolve().parents if (p / "lib" / "carta_archive.py").is_file()) / "lib"
sys.path.insert(0, str(_LIB))

import carta_archive  # noqa: E402


def open_files(paths: Sequence[str], out: Path) -> dict:
    collected = carta_archive.collect(paths, out)
    return {
        "files": [
            {"path": f["path"], "name": f["name"], "source": f["source"], "size": os.path.getsize(f["path"])}
            for f in collected["files"]
        ],
        "skipped": collected["skipped"],
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, help="folder to open zips into")
    parser.add_argument("paths", nargs="+", help="the files and zips the user gave")
    args = parser.parse_args(argv)
    print(json.dumps(open_files(args.paths, Path(args.out).expanduser()), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
