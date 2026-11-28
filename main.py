# news-image-20261127 — entrypoint.
# Copies entry.png from this repository to $MAKEFUN_OUTPUT_DIR/entry.png
# (default /output) after checking it is a whole PNG or JPEG of at most
# 1 MiB and 1024 by 1024 pixels. Python 3.13, standard library only.
# The file is copied byte for byte, so both grader runs write the same bytes.

import hashlib
import os
import shutil
import struct
import sys
import zlib

MAX_BYTES = 1024 * 1024
MAX_WIDTH = 1024
MAX_HEIGHT = 1024

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def png_dimensions(data):
    """Return (width, height) from a PNG's IHDR chunk, checking its CRC."""
    if len(data) < 33 or data[:8] != PNG_MAGIC:
        fail("not a valid PNG file")
    length = struct.unpack(">I", data[8:12])[0]
    if data[12:16] != b"IHDR" or length != 13:
        fail("PNG has no IHDR chunk first")
    chunk = data[12:29]
    crc_stored = struct.unpack(">I", data[29:33])[0]
    if zlib.crc32(chunk) & 0xFFFFFFFF != crc_stored:
        fail("PNG IHDR chunk CRC mismatch")
    width, height = struct.unpack(">II", data[16:24])
    if b"IEND" not in data[-12:]:
        fail("PNG is missing its IEND chunk")
    return width, height


def jpeg_dimensions(data):
    """Return (width, height) from a JPEG's first SOF segment."""
    if len(data) < 4 or data[:3] != JPEG_MAGIC:
        fail("not a valid JPEG file")
    if data[-2:] != b"\xff\xd9":
        fail("JPEG is missing its end-of-image marker")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            fail("corrupt JPEG segment marker")
        marker = data[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        seg_len = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if seg_len < 2 or pos + 2 + seg_len > len(data):
            fail("corrupt JPEG segment length")
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                      0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + seg_len
    fail("JPEG has no start-of-frame segment")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    if not os.path.isfile(source):
        fail(f"entry.png not found next to main.py (looked in {here})")
    with open(source, "rb") as f:
        data = f.read()
    if len(data) > MAX_BYTES:
        fail(f"entry.png is {len(data)} bytes, over the 1 MiB limit")
    if data[:8] == PNG_MAGIC:
        fmt = "PNG"
        width, height = png_dimensions(data)
    elif data[:3] == JPEG_MAGIC:
        fmt = "JPEG"
        width, height = jpeg_dimensions(data)
    else:
        fail("entry.png is neither PNG nor JPEG by its first bytes")
    if width > MAX_WIDTH or height > MAX_HEIGHT:
        fail(f"image is {width}x{height}, over the 1024x1024 limit")

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    with open(target, "wb") as f:
        f.write(data)

    # Verify the copy byte for byte before reporting success.
    with open(target, "rb") as f:
        copied = f.read()
    if len(copied) != len(data):
        fail(f"read-back is {len(copied)} bytes, expected {len(data)}")
    if copied != data:
        fail("read-back mismatch: output differs from entry.png")
    digest = hashlib.sha256(data).hexdigest()
    print(f"wrote {target} ({fmt} {width}x{height}, "
          f"{len(data)} bytes, sha256 {digest})")


if __name__ == "__main__":
    main()
