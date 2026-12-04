"""Fetch the `.ttl` files of the pinned abi revision (see `abi.lock`).

The checkout is a shallow, blob-less, sparse clone that only materialises
`*.ttl` files, cached in `.cache/abi/<sha>/`. A complete cache is reused
as is, so local runs and repeated builds don't hit the network.

Usage: python generator/fetch_abi.py [--lock abi.lock] [--cache .cache/abi]
Prints the path of the checkout on stdout.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DONE_MARKER = ".fetch-complete"


def read_lock(path: Path) -> dict[str, str]:
    lock = json.loads(path.read_text(encoding="utf-8"))
    for key in ("repository", "sha"):
        if not lock.get(key):
            raise SystemExit(f"{path}: missing '{key}'")
    if len(lock["sha"]) != 40:
        raise SystemExit(f"{path}: 'sha' must be a full 40-character commit SHA")
    return lock


def git(*args: str, cwd: Path) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, stdout=sys.stderr)


def fetch(lock: dict[str, str], cache_dir: Path) -> Path:
    target = cache_dir / lock["sha"]
    if (target / DONE_MARKER).exists():
        return target
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    git("init", "--quiet", cwd=target)
    git("remote", "add", "origin", lock["repository"], cwd=target)
    git("sparse-checkout", "set", "--no-cone", "*.ttl", cwd=target)
    git(
        "fetch", "--quiet", "--depth", "1", "--filter=blob:none",
        "origin", lock["sha"], cwd=target,
    )
    git("-c", "advice.detachedHead=false", "checkout", "--quiet", "FETCH_HEAD", cwd=target)
    (target / DONE_MARKER).write_text(lock["sha"] + "\n", encoding="utf-8")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", type=Path, default=REPO_ROOT / "abi.lock")
    parser.add_argument("--cache", type=Path, default=REPO_ROOT / ".cache" / "abi")
    args = parser.parse_args()
    print(fetch(read_lock(args.lock), args.cache))


if __name__ == "__main__":
    main()
