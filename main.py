#!/usr/bin/env python3
"""Captcha one-liner gatekeeper.

Reads the one-line entry from entry.txt next to this script, runs it
through the competition gate (single line, 1-200 characters, at most
200 bytes, no links, no control characters, no surrounding whitespace)
and, when every check passes, copies it to the output directory named
by MAKEFUN_OUTPUT_DIR.

Usage:
    MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py [--verbose]

Exit status is 0 on success and 1 when any check fails; with
--verbose each individual check prints its own PASS/FAIL line so a
rejection is easy to diagnose.
"""

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "entry.txt"

MAX_CHARS = 200
MAX_BYTES = 200

# Anything that looks like a URL or a scheme is out: the line must be
# plain text, not a pointer somewhere else.
LINK_PATTERN = re.compile(r"(?i)\b(?:https?://|www\.|[a-z][a-z0-9+.-]*://)")

# Characters that must never appear in a printable one-liner: C0/C1
# controls plus the usual invisible troublemakers.
FORBIDDEN = set(range(0x00, 0x20)) | {0x7F} | set(range(0x80, 0xA0))

# Invisible Unicode that a reader cannot see but a scorer would count:
# zero-width space/joiner/non-joiner, word joiner, soft hyphen, BOM.
INVISIBLE = {0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0x00AD, 0x180E}


class GateResult:
    """One check's outcome: its name, whether it passed, and a detail."""

    def __init__(self, name, passed, detail):
        self.name = name
        self.passed = passed
        self.detail = detail

    def __str__(self):
        mark = "PASS" if self.passed else "FAIL"
        return f"[{mark}] {self.name}: {self.detail}"


def load_line():
    """Return the raw entry text, raising a clear error if unreadable."""
    try:
        return SOURCE.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise SystemExit(f"missing input file: {SOURCE}")
    except UnicodeDecodeError:
        raise SystemExit("entry.txt is not valid UTF-8")


def measure(text):
    """Return (character count, byte count) of the text as UTF-8."""
    return len(text), len(text.encode("utf-8"))


def run_checks(text):
    """Run every gate check and return the list of GateResults."""
    chars, nbytes = measure(text)
    results = []

    results.append(GateResult(
        "single-line",
        "\n" not in text and "\r" not in text,
        "no line breaks" if "\n" not in text and "\r" not in text
        else "contains a line break",
    ))
    results.append(GateResult(
        "not-blank",
        bool(text.strip()),
        "has non-whitespace content" if text.strip() else "blank or whitespace only",
    ))
    results.append(GateResult(
        "char-range",
        1 <= chars <= MAX_CHARS,
        f"{chars} chars (allowed 1-{MAX_CHARS})",
    ))
    results.append(GateResult(
        "byte-range",
        nbytes <= MAX_BYTES,
        f"{nbytes} bytes (allowed at most {MAX_BYTES})",
    ))
    results.append(GateResult(
        "no-leading-trailing-space",
        text == text.strip(),
        "no surrounding whitespace" if text == text.strip()
        else "leading or trailing whitespace found",
    ))
    bad = sorted({c for c in text if ord(c) in FORBIDDEN})
    results.append(GateResult(
        "no-control-chars",
        not bad,
        "no control characters" if not bad
        else "control characters present: " + ", ".join(f"U+{ord(c):04X}" for c in bad),
    ))
    results.append(GateResult(
        "no-links",
        LINK_PATTERN.search(text) is None,
        "no URL or scheme found" if LINK_PATTERN.search(text) is None
        else "looks like a link",
    ))
    hidden = sorted({c for c in text if ord(c) in INVISIBLE})
    results.append(GateResult(
        "no-invisible-unicode",
        not hidden,
        "no invisible characters" if not hidden
        else "invisible characters present: " + ", ".join(f"U+{ord(c):04X}" for c in hidden),
    ))
    return results


def main(argv):
    verbose = "--verbose" in argv
    text = load_line()
    results = run_checks(text)

    if verbose:
        for result in results:
            print(result)
        passed = sum(1 for r in results if r.passed)
        print(f"summary: {passed}/{len(results)} checks passed")

    failures = [r for r in results if not r.passed]
    if failures:
        for failure in failures:
            print(f"REJECTED: {failure}", file=sys.stderr)
        return 1

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", ""))
    if not out_dir:
        print("MAKEFUN_OUTPUT_DIR is not set", file=sys.stderr)
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.txt"
    target.write_text(text, encoding="utf-8")

    # Round-trip: what we wrote must be byte-identical to the source.
    if target.read_bytes() != SOURCE.read_bytes():
        print("round-trip mismatch: output differs from entry.txt", file=sys.stderr)
        return 1

    chars, nbytes = measure(text)
    print(f"OK: {chars} chars, {nbytes} bytes -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
