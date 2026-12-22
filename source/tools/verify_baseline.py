#!/usr/bin/env python3
"""Сверяет дерево файлов с SHA-256-манифестом в формате sha256sum.

Использование:
    python verify_baseline.py docs/baseline-1.0006.sha256 original
"""

from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path


CHUNK_SIZE = 4 * 1024 * 1024


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            chunk = stream.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(path: Path) -> dict[str, str]:
    expected: dict[str, str] = {}
    with path.open("r", encoding="utf-8", newline="") as stream:
        for line_number, line in enumerate(stream, 1):
            line = line.rstrip("\r\n")
            if not line:
                continue
            digest, separator, relative_path = line.partition("  ")
            if not separator or len(digest) != 64 or not relative_path:
                raise ValueError(f"{path}:{line_number}: invalid manifest line")
            if relative_path in expected:
                raise ValueError(f"{path}:{line_number}: duplicate path {relative_path}")
            expected[relative_path] = digest.lower()
    return expected


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python verify_baseline.py <manifest> <folder>")
        return 2

    manifest_path = Path(argv[0])
    root = Path(argv[1])
    expected = load_manifest(manifest_path)

    actual: set[str] = set()
    errors = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort(key=str.casefold)
        for name in sorted(filenames, key=str.casefold):
            path = Path(dirpath) / name
            relative_path = path.relative_to(root).as_posix()
            actual.add(relative_path)
            wanted = expected.get(relative_path)
            if wanted is None:
                print(f"EXTRA    {relative_path}")
                errors += 1
                continue
            if sha256_file(path) != wanted:
                print(f"MISMATCH {relative_path}")
                errors += 1

    for relative_path in sorted(set(expected) - actual, key=str.casefold):
        print(f"MISSING  {relative_path}")
        errors += 1

    if errors:
        print(f"FAILED: {errors} problem(s); manifest files: {len(expected)}.")
        return 1

    print(f"OK: {len(expected)} files, all SHA-256 match.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
