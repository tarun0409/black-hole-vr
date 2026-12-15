"""JOURNEY-01/02 section 23: a complete, rebuildable copy of the source a production run used.

Hashes identify a source tree; they cannot bring it back. write() stores one ZIP holding every tracked file as it is on disk, the
untracked files of the source folders (SOURCE), the binary Git diff against the recorded commit, the installed dependency versions and
the run's configuration. rebuild() restores the tree from the ZIP alone and rebuild_from_git() from the commit plus the diff plus
the untracked files; both check every file against the recorded SHA-256. Ignored files are not included: the caches under
renders/cache are regenerated from parameters, and their names and hashes are listed so that a regenerated cache can be compared.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import platform
import subprocess
import zipfile
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ("cosmic_engine", "tools", "tests", "pyproject.toml")     # where an untracked file can change a render


def _git(*args, root=ROOT) -> bytes:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, check=True).stdout


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def collect(root=ROOT) -> dict:
    """{relative path: bytes} of the working tree's source, and what Git says about it."""
    names = lambda *a: [n for n in _git("ls-files", "-z", *a, root=root).decode("utf-8").split("\0") if n]
    tracked = [n for n in names() if (Path(root) / n).is_file()]
    untracked = names("--others", "--exclude-standard", "--", *SOURCE)
    files = {n: (Path(root) / n).read_bytes() for n in sorted({*tracked, *untracked})}
    return {"files": files, "untracked": sorted(untracked), "commit": _git("rev-parse", "HEAD", root=root).decode().strip(),
            "diff": _git("diff", "--binary", "--no-ext-diff", "HEAD", root=root)}


def tree_hash(hashes: dict) -> str:
    return _sha("\n".join(f"{n} {h}" for n, h in sorted(hashes.items())).encode("utf-8"))


def write(folder, config=None, root=ROOT) -> dict:
    """Write source-<tree hash>.zip in folder (kept if it already exists and verifies); returns its record for the provenance."""
    c = collect(root)
    hashes = {n: _sha(b) for n, b in c["files"].items()}
    tree = tree_hash(hashes)
    path = Path(folder) / f"source-{tree[:16]}.zip"
    cache = Path(root) / "renders" / "cache"
    manifest = {"tree_sha256": tree, "git_commit": c["commit"], "git_dirty": bool(c["diff"]) or bool(c["untracked"]), "untracked": c["untracked"], "files": hashes,
                "python": platform.python_version(), "dependencies": {d.metadata["Name"]: d.version for d in metadata.distributions()},
                "config": config, "regenerated_caches": {p.relative_to(root).as_posix(): _sha(p.read_bytes()) for p in sorted(cache.rglob("*")) if p.is_file() and p.stat().st_size < 2 ** 28}
                if cache.exists() else {}}
    if not (path.exists() and not check(path)):
        partial = path.with_name(path.name + ".partial")
        with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            z.writestr("SNAPSHOT.json", json.dumps(manifest, indent=1))
            z.writestr("worktree.diff", c["diff"])
            for n, b in c["files"].items():
                z.writestr("tree/" + n, b)
        partial.replace(path)
        problems = check(path)
        if problems:
            raise RuntimeError(f"source snapshot does not verify: {problems[:3]}")
    return {"file": path.name, "sha256": _sha(path.read_bytes()), "tree_sha256": tree, "git_commit": c["commit"], "git_dirty": manifest["git_dirty"], "files": len(hashes)}


def check(path) -> list:
    """Problems of a snapshot read on its own (empty: every file present and equal to its recorded hash)."""
    try:
        with zipfile.ZipFile(path) as z:
            m = json.loads(z.read("SNAPSHOT.json"))
            bad = [n for n, h in m["files"].items() if _sha(z.read("tree/" + n)) != h]
            return bad + ([] if tree_hash(m["files"]) == m["tree_sha256"] else ["tree hash"])
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
        return [repr(e)]


def _compare(folder, files) -> list:
    return [n for n, h in files.items() if not (Path(folder) / n).is_file() or _sha((Path(folder) / n).read_bytes()) != h]


def rebuild(path, folder) -> list:
    """Restore the source tree from the ZIP alone; returns the files that differ (empty: exact)."""
    folder = Path(folder)
    with zipfile.ZipFile(path) as z:
        files = json.loads(z.read("SNAPSHOT.json"))["files"]
        for n in files:
            target = (folder / n).resolve()
            if folder.resolve() not in target.parents:
                raise ValueError(f"unsafe path in snapshot: {n}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read("tree/" + n))
    return _compare(folder, files)


def rebuild_from_git(path, folder, root=ROOT) -> list:
    """Restore from the recorded commit, the stored diff and the stored untracked files; returns the files that differ."""
    folder = Path(folder)
    with zipfile.ZipFile(path) as z:
        m = json.loads(z.read("SNAPSHOT.json"))
        with zipfile.ZipFile(io.BytesIO(_git("archive", "--format=zip", m["git_commit"], root=root))) as commit:   # no clone, no Git settings
            commit.extractall(folder)
        diff = z.read("worktree.diff")
        if diff:                       # the ceiling keeps Git from treating the folder as part of a repository above it
            env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(folder.resolve().parent))
            subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", "-"], cwd=folder, env=env, input=diff, check=True, capture_output=True)
        for n in m["untracked"]:
            (folder / n).parent.mkdir(parents=True, exist_ok=True)
            (folder / n).write_bytes(z.read("tree/" + n))
    return _compare(folder, m["files"])
