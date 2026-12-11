#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Writes the entry image to /output/entry.png. The image is bundled in
this repository as fridge-3am.jpg (a 1024x1024 JPEG, 296231 bytes) and
is copied byte-for-byte, so every run produces identical output.
Before writing, the program checks the bundled image against the
competition gate itself (whole JPEG, at most 1 MiB, at most 1024x1024),
and after writing it verifies the output is byte-identical to the
source. No network, no randomness, no clock use.
"""

import hashlib
import os
import struct
import sys

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fridge-3am.jpg")
MAX_BYTES = 1048576
MAX_DIM = 1024


def jpeg_dimensions(data: bytes) -> tuple:
    """Parse width/height from a JPEG's first SOF marker (stdlib only)."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG: missing SOI marker")
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            raise ValueError("corrupt JPEG marker stream")
        marker = data[i + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        size = struct.unpack(">H", data[i + 2:i + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[i + 5:i + 9])
            return width, height
        i += 2 + size
    raise ValueError("no SOF marker found in JPEG")


def main() -> int:
    with open(SOURCE, "rb") as f:
        data = f.read()
    if len(data) > MAX_BYTES:
        print("gate fail: image is %d bytes, over 1 MiB" % len(data),
              file=sys.stderr)
        return 1
    width, height = jpeg_dimensions(data)
    if width > MAX_DIM or height > MAX_DIM:
        print("gate fail: image is %dx%d, over 1024x1024" % (width, height),
              file=sys.stderr)
        return 1
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.umask(0o022)
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")
    with open(dest, "wb") as out:
        out.write(data)
    os.chmod(dest, 0o644)
    with open(dest, "rb") as f:
        written = f.read()
    if hashlib.sha256(written).digest() != hashlib.sha256(data).digest():
        print("output is not byte-identical to the bundled image",
              file=sys.stderr)
        return 1
    print("wrote %s (%dx%d, %d bytes, sha256 %s)"
          % (dest, width, height, len(data),
             hashlib.sha256(data).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
