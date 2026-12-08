#!/usr/bin/env python3
"""Captcha entry validator for the make.fun one-liner bounty (round 2).

Reads entry.txt shipped beside this script, validates it against the
competition rules (single line, 1-200 chars, non-blank, valid UTF-8),
writes it to the output directory, and verifies the round-trip.
"""

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENTRY_FILE = HERE / "entry.txt"
OUTPUT_DIR = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
OUTPUT_FILE = OUTPUT_DIR / "entry.txt"

MIN_CHARS = 1
MAX_CHARS = 200
MAX_BYTES = 200  # ranking ties break toward fewer bytes, so keep bytes tight too


def load_entry() -> str:
    raw = ENTRY_FILE.read_bytes()
    return raw.decode("utf-8")  # raises UnicodeDecodeError if invalid


def validate(text: str) -> None:
    if "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line")
    if not text.strip():
        raise ValueError("entry must not be only whitespace")
    if "http://" in text or "https://" in text:
        raise ValueError("entry must not contain a link")
    if not MIN_CHARS <= len(text) <= MAX_CHARS:
        raise ValueError(
            f"entry must be {MIN_CHARS}-{MAX_CHARS} chars, got {len(text)}"
        )
    byte_len = len(text.encode("utf-8"))
    if byte_len > MAX_BYTES:
        raise ValueError(f"entry must be at most {MAX_BYTES} bytes, got {byte_len}")


def main() -> int:
    text = load_entry()
    validate(text)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(text, encoding="utf-8")
    round_tripped = OUTPUT_FILE.read_text(encoding="utf-8")
    if round_tripped != text:
        raise ValueError("round-trip verification failed: output differs from entry")
    print(
        f"OK: {len(text)} chars, {len(text.encode('utf-8'))} bytes -> {OUTPUT_FILE}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
