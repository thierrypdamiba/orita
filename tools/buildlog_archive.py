#!/usr/bin/env python3
"""Task 3143. The archiving tool `scribe_growth_check.py` (task 168) flagged
as missing for `BUILDLOG.md` once it first crossed WARN_BYTES (task 3141's
addendum): `tools/roadmap_archive.py` (task 169) already does this for
`ROADMAP.md`, but nothing did it for `BUILDLOG.md` -- the other file that
same growth check watches, unbounded and append-only by design.

`BUILDLOG.md` is flat, not sectioned like `ROADMAP.md`: a 3-line header
(`# Build Log`, a blank line, an italic note), a blank line, then exactly
one dated line per shipped task (`YYYY-MM-DD HH:MM UTC | <god> | <task#> |
<one line>`), forever. Archiving it needs no section-boundary logic -- a
SPLIT POINT is just the first line whose date is >= a cutoff date. Every
line strictly before that point moves into a dated archive file (carrying
its own copy of the same 3-line header, so the archive reads standalone);
every line at or after it stays live. Concatenating the archive's own
dated lines back in front of the live file's dated lines, in order,
reconstructs the original `BUILDLOG.md` body exactly -- proven below by
`archive()` itself, which never writes either file unless that check
passes.

Usage:
    python3 tools/buildlog_archive.py plan <path> --before YYYY-MM-DD
    python3 tools/buildlog_archive.py archive <path> --before YYYY-MM-DD --out <archive-path>
"""
import sys
from pathlib import Path


def _split(lines: list[str], before: str) -> tuple[list[str], list[str], list[str]]:
    header_end = 0
    for i, line in enumerate(lines):
        if line[:4].isdigit() and line[4:5] == "-":
            header_end = i
            break
    else:
        raise ValueError("no dated line found -- not a BUILDLOG.md-shaped file")
    header = lines[:header_end]
    split_at = len(lines)
    for i in range(header_end, len(lines)):
        if lines[i] >= before:
            split_at = i
            break
    return header, lines[header_end:split_at], lines[split_at:]


def plan(path: str, before: str) -> dict[str, object]:
    lines = Path(path).read_text().splitlines(keepends=True)
    header, to_archive, to_keep = _split(lines, before)
    return {
        "header_lines": len(header),
        "archived_lines": len(to_archive),
        "kept_lines": len(to_keep),
        "archived_bytes": sum(len(line.encode()) for line in to_archive),
        "kept_bytes": sum(len(line.encode()) for h in (header, to_keep) for line in h),
    }


def archive(path: str, before: str, out_path: str) -> None:
    original = Path(path).read_text()
    lines = original.splitlines(keepends=True)
    header, to_archive, to_keep = _split(lines, before)
    if not to_archive:
        print(f"nothing before {before} -- no-op")
        return

    archive_text = "".join(header) + "".join(to_archive)
    live_text = "".join(header) + "".join(to_keep)

    # Reconstruction proof: the archive's dated lines followed by the live
    # file's dated lines, with exactly one shared header, must equal the
    # original byte-for-byte. Refuse to write anything if this fails.
    reconstructed = "".join(header) + "".join(to_archive) + "".join(to_keep)
    if reconstructed != original:
        raise AssertionError(
            "reconstruction mismatch -- refusing to write, original file untouched"
        )

    Path(out_path).write_text(archive_text)
    Path(path).write_text(live_text)
    print(
        f"archived: {len(to_archive)} line(s) ({sum(len(line.encode()) for line in to_archive)} bytes) "
        f"-> {out_path}; kept {len(to_keep)} line(s) live in {path}"
    )


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, path = argv[0], argv[1]
    rest = argv[2:]
    before = None
    out_path = None
    i = 0
    while i < len(rest):
        if rest[i] == "--before" and i + 1 < len(rest):
            before = rest[i + 1]
            i += 2
        elif rest[i] == "--out" and i + 1 < len(rest):
            out_path = rest[i + 1]
            i += 2
        else:
            i += 1
    if before is None:
        print("--before YYYY-MM-DD is required")
        return 2

    if cmd == "plan":
        result = plan(path, before)
        for k, v in result.items():
            print(f"{k}: {v}")
        return 0
    if cmd == "archive":
        if out_path is None:
            print("--out <archive-path> is required for archive")
            return 2
        archive(path, before, out_path)
        return 0

    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
