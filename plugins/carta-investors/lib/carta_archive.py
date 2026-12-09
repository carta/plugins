"""Open a drop of files, loose or inside zips, into one list, for scripts that
skills run pre-approved and that therefore must keep every member inside its folder.

long-comment-ok: output contract the callers read

`collect(paths, out)` expands each `.zip` into `out` and returns
`{"files": [{path, name, source, inner_path}], "skipped": [{name, source, reason}]}`.
A skipped `reason` is one of `missing`, `unreadable_file`, `unreadable_archive`,
`archive_too_large`, `nested_archive` or `unsafe_path`. Every file's `name` is unique
in the drop, case-insensitively: a later duplicate gets `-2`, `-3`… and is written
into `out` under that name.
"""

from __future__ import annotations

import os
import shutil
import zipfile
import zlib
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional, Sequence, Set

# A zip expanding past this is refused whole rather than filling the user's disk.
MAX_ZIP_UNCOMPRESSED_BYTES = 500 * 1024 * 1024


def _is_hidden(inner: PurePosixPath) -> bool:
    return any(
        (part.startswith(".") and part != "..") or part == "__MACOSX" for part in inner.parts
    )


def _unique_dir(out: Path, stem: str) -> Path:
    target = out / stem
    n = 2
    while target.exists():
        target = out / f"{stem}-{n}"
        n += 1
    return target


def _unique_name(name: str, taken: Set[str]) -> str:
    """`name`, or `Q3-2.pdf`, `Q3-3.pdf`… — the first not in `taken`, case-insensitively."""
    candidate, n = name, 2
    stem, suffix = PurePosixPath(name).stem, PurePosixPath(name).suffix
    while candidate.lower() in taken:
        candidate = f"{stem}-{n}{suffix}"
        n += 1
    taken.add(candidate.lower())
    return candidate


def _entry(path: Path, name: str, source: Optional[str], inner_path: Optional[str]) -> dict:
    return {"path": str(path), "name": name, "source": source, "inner_path": inner_path}


def expand_zip(
    zip_path: Path, out: Path, files: List[dict], skipped: List[dict], taken: Set[str]
) -> None:
    try:
        archive = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile:
        skipped.append({"name": zip_path.name, "source": None, "reason": "unreadable_archive"})
        return
    except OSError:
        skipped.append({"name": zip_path.name, "source": None, "reason": "unreadable_file"})
        return
    with archive:
        members = [m for m in archive.infolist() if not m.is_dir()]
        if sum(m.file_size for m in members) > MAX_ZIP_UNCOMPRESSED_BYTES:
            skipped.append({"name": zip_path.name, "source": None, "reason": "archive_too_large"})
            return
        dest = _unique_dir(out, zip_path.stem)
        for member in members:
            inner = PurePosixPath(member.filename)
            if _is_hidden(inner):
                continue
            suffix = inner.suffix.lower()
            if suffix == ".zip":
                skipped.append({"name": inner.name, "source": zip_path.name, "reason": "nested_archive"})
                continue
            # Uploads know a file by its name alone, so an extracted file never shares one
            # with any other file in the drop.
            target = (dest / inner.parent / inner.name).resolve()
            # A member named "../../x" would otherwise land outside the folder.
            if dest.resolve() not in target.parents:
                skipped.append({"name": inner.name, "source": zip_path.name, "reason": "unsafe_path"})
                continue
            name = _unique_name(inner.name, taken)
            target = (dest / inner.parent / name).resolve()
            try:
                data = archive.read(member)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            # An encrypted, damaged or oddly compressed member costs only itself.
            except (RuntimeError, NotImplementedError, zipfile.BadZipFile, zlib.error, OSError):
                skipped.append({"name": inner.name, "source": zip_path.name, "reason": "unreadable_file"})
                continue
            files.append(_entry(target, name, zip_path.name, member.filename))


def collect(paths: Sequence[str], out: Path) -> Dict[str, List[dict]]:
    files: List[dict] = []
    skipped: List[dict] = []
    # Loose files keep their names; extracted ones yield to them. A second loose file with
    # the same name gets a numbered one and is copied into `out` under it, as zip entries are.
    taken: Set[str] = set()
    loose_names = {
        i: _unique_name(Path(raw).expanduser().name, taken)
        for i, raw in enumerate(paths)
        if Path(raw).expanduser().is_file() and Path(raw).suffix.lower() != ".zip"
    }
    for i, raw in enumerate(paths):
        path = Path(raw).expanduser()
        if not path.is_file():
            skipped.append({"name": path.name, "source": None, "reason": "missing"})
        elif path.suffix.lower() == ".zip":
            expand_zip(path, out, files, skipped, taken)
        else:
            name = loose_names[i]
            try:
                with open(path, "rb"):
                    pass
            except OSError:
                skipped.append({"name": path.name, "source": None, "reason": "unreadable_file"})
                continue
            # The path the user dropped, not a symlink's target: the name and the match
            # come from what they chose.
            target = Path(os.path.abspath(path))
            if name != path.name:
                target = out / name
                try:
                    out.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, target)
                except OSError:
                    skipped.append({"name": path.name, "source": None, "reason": "unreadable_file"})
                    continue
            files.append(_entry(target, name, None, None))
    return {"files": files, "skipped": skipped}
