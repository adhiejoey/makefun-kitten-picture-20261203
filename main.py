#!/usr/bin/env python3
"""Publish the AI-generated kitten picture for the make.fun gate.

The picture lives in kitten.png next to this file. This script reads it,
checks it against the bounty gate -- a whole PNG or JPEG, at most
1 MiB (1,048,576 bytes) and at most 1024 by 1024 pixels -- and copies
it byte for byte to /output/entry.png, the one file the gate reads.

Only the standard library is used: the PNG header is parsed by hand
(magic bytes, IHDR dimensions, IEND trailer), so this runs on the
grader exactly as it stands. Anything that fails the gate exits
non-zero with a clear message and writes nothing.
"""

import os
import struct
import sys
from pathlib import Path

# Gate limits from the bounty rules (RULES.txt, "The gate").
MAX_BYTES = 1_048_576
MAX_WIDTH = 1024
MAX_HEIGHT = 1024

# A real kitten photo is far bigger than a thumbnail or an icon.
MIN_BYTES = 10_000

# The eight bytes every PNG file starts with.
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

# The twelve bytes every PNG file ends with: an empty IEND chunk.
PNG_TRAILER = bytes.fromhex("0000000049454e44ae426082")


def fail(message):
    """Report a problem on stderr and hand back a failing status."""
    print(f"kitten-picture: {message}", file=sys.stderr)
    return 1


def read_picture(folder):
    """Read kitten.png next to this script; None when it cannot be read."""
    path = folder / "kitten.png"
    try:
        return path.read_bytes()
    except OSError as exc:
        fail(f"cannot read {path}: {exc}")
        return None


def png_dimensions(blob):
    """Pull (width, height) out of the IHDR chunk, or None if unreadable."""
    if len(blob) < 24 or blob[12:16] != b"IHDR":
        return None
    try:
        width, height = struct.unpack(">II", blob[16:24])
    except struct.error:
        return None
    return width, height


def check_png(blob):
    """Check the picture is a whole, well-formed PNG; 0 means it passes."""
    if not blob.startswith(PNG_MAGIC):
        return fail("kitten.png does not start with the PNG magic bytes")
    dimensions = png_dimensions(blob)
    if dimensions is None:
        return fail("kitten.png has no readable IHDR chunk")
    if dimensions[0] <= 0 or dimensions[1] <= 0:
        return fail(f"kitten.png has impossible dimensions {dimensions}")
    bit_depth = blob[24]
    colour_type = blob[25]
    if bit_depth not in (1, 2, 4, 8, 16) or colour_type not in (0, 2, 3, 4, 6):
        return fail(
            f"kitten.png has an odd IHDR: bit depth {bit_depth}, "
            f"colour type {colour_type}"
        )
    if not blob.endswith(PNG_TRAILER):
        return fail("kitten.png is truncated: no IEND trailer at the end")
    return 0


def check_gate(blob, dimensions):
    """Check the bounty gate: size and pixel limits; 0 means it passes."""
    if len(blob) < MIN_BYTES:
        return fail(
            f"kitten.png is only {len(blob)} bytes, suspiciously small"
        )
    if len(blob) > MAX_BYTES:
        return fail(
            f"kitten.png is {len(blob)} bytes, over the gate limit of "
            f"{MAX_BYTES} bytes (1 MiB)"
        )
    width, height = dimensions
    if width > MAX_WIDTH or height > MAX_HEIGHT:
        return fail(
            f"kitten.png is {width}x{height}, over the gate limit of "
            f"{MAX_WIDTH}x{MAX_HEIGHT} pixels"
        )
    return 0


def deliver(blob, dimensions):
    """Copy the picture bytes to /output/entry.png, then verify the copy."""
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / "entry.png"
        target.write_bytes(blob)
    except OSError as exc:
        return fail(f"cannot write output: {exc}")
    if target.read_bytes() != blob:
        return fail("output file does not match kitten.png")
    # Defence in depth: re-run the whole gate on the file as written,
    # so a disk or copy fault that slipped past the byte check cannot
    # hand the grader an entry.png that fails the gate.
    written = target.read_bytes()
    if check_png(written) != 0:
        return fail("written entry.png failed the PNG check")
    if check_gate(written, png_dimensions(written)) != 0:
        return fail("written entry.png failed the gate check")
    width, height = dimensions
    print(
        f"kitten-picture: wrote {len(blob)}-byte "
        f"{width}x{height} picture to {target}"
    )
    print(
        f"kitten-picture: gate OK -- PNG, {len(blob)} of {MAX_BYTES} "
        f"bytes, {width}x{height} of {MAX_WIDTH}x{MAX_HEIGHT} pixels"
    )
    return 0


def run():
    folder = Path(__file__).resolve().parent
    blob = read_picture(folder)
    if blob is None:
        return 1
    if check_png(blob) != 0:
        return 1
    dimensions = png_dimensions(blob)
    if check_gate(blob, dimensions) != 0:
        return 1
    return deliver(blob, dimensions)


if __name__ == "__main__":
    raise SystemExit(run())
