"""Funniest three-word production outage alert.

Format: exactly three words of outage alert, then a brief
parenthetical reason, all on one line within 140 characters.

    Database Ghosted Us (left us on read-replica)

The alert reads like a dating complaint -- the database simply
stopped replying -- and the parenthetical lands the production
punchline: we were left on "read-replica", a pun on being left
on read, with the replica serving stale silence instead of data.
"""

import os
import sys
import tempfile

ENTRY = "Database Ghosted Us (left us on read-replica)"
OUTPUT_PATH = "/output/entry.txt"


def validate(entry: str) -> None:
    """Assert the gate + judge form: 1-140 chars, single line,
    exactly three words before the parenthetical reason."""
    assert 1 <= len(entry) <= 140, f"length {len(entry)} outside 1..140"
    assert entry.strip(), "entry must not be blank"
    assert "\n" not in entry and "\r" not in entry, "entry must be one line"
    head, sep, reason = entry.partition("(")
    assert sep, "entry needs a parenthetical reason"
    assert reason.rstrip().endswith(")"), "parenthetical must close"
    words = head.strip().split()
    assert len(words) == 3, f"expected 3 words before '(', got {words}"


def write_entry(entry: str, path: str = OUTPUT_PATH) -> None:
    """Atomically write the validated entry to the gate's output file.

    Writes to a temp file in the same directory, fsyncs, then
    os.replace()s it into place, so a crash mid-write can never
    leave a truncated entry for the gate to read. Explicit UTF-8
    and newline="" keep the bytes exactly the entry text.
    """
    parent = os.path.dirname(path) or "."
    os.makedirs(parent, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=parent, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(entry)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)  # mkstemp makes 0600; gate must read it
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def check() -> None:
    """Self-test: validate the entry, write it, read it back and
    assert the file on disk matches the entry byte for byte."""
    validate(ENTRY)
    write_entry(ENTRY)
    with open(OUTPUT_PATH, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8")  # raises if not valid UTF-8
    assert text == ENTRY, f"on-disk entry {text!r} != {ENTRY!r}"
    validate(text)
    print(f"check OK: {text!r} ({len(text)} chars, {len(raw)} bytes)")


def main(argv: list[str]) -> int:
    if argv == ["--check"]:
        check()
        return 0
    if argv:
        print(f"usage: main.py [--check]", file=sys.stderr)
        return 2
    validate(ENTRY)
    write_entry(ENTRY)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
