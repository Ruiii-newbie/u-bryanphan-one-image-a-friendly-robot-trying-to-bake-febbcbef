#!/usr/bin/env python3
"""One Image entry: a friendly robot trying to bake bread.

The picture ships beside this script as ``entry.png`` (JPEG bytes, which
the gate accepts). Running the script validates the image against the
competition gate — a whole PNG or JPEG, exactly 1024x1024, at most
1 MiB — and copies it to ``/output/entry.png`` for the judge.

Standard library only; dimensions are read straight from the PNG IHDR
chunk or the first JPEG start-of-frame segment.
"""

import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")
# The grader reads /output/entry.png; ENTRY_OUT only overrides it for
# local test runs on machines where /output is not writable.
DEST = os.environ.get("ENTRY_OUT", "/output/entry.png")
MAX_BYTES = 1_048_576
WANT = (1024, 1024)


def fail(msg):
    print(f"error: {msg}", file=sys.stderr)
    raise SystemExit(1)


def png_size(data):
    if len(data) < 33 or data[12:16] != b"IHDR":
        fail("PNG without an IHDR chunk")
    return struct.unpack(">II", data[16:24])


def jpeg_size(data):
    pos = 2
    while pos + 9 < len(data):
        if data[pos] != 0xFF:
            fail("malformed JPEG marker stream")
        marker = data[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        seg_len = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + seg_len
    fail("no JPEG start-of-frame segment found")


def main():
    if not os.path.isfile(SOURCE):
        fail(f"missing entry image: {SOURCE}")
    with open(SOURCE, "rb") as fh:
        data = fh.read()
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        kind, size = "PNG", png_size(data)
    elif data.startswith(b"\xff\xd8\xff"):
        kind, size = "JPEG", jpeg_size(data)
    else:
        fail("entry image is neither PNG nor JPEG")
    if len(data) > MAX_BYTES:
        fail(f"image is {len(data)} bytes, over the {MAX_BYTES} cap")
    if size != WANT:
        fail(f"image is {size[0]}x{size[1]}, gate wants 1024x1024")
    os.makedirs(os.path.dirname(DEST), exist_ok=True)
    shutil.copyfile(SOURCE, DEST)
    print(f"ok: {kind} {size[0]}x{size[1]} {len(data)} bytes -> {DEST}")


if __name__ == "__main__":
    main()
