#!/usr/bin/env python3
"""One Image: A Friendly Robot Trying to Bake Bread.

Entry for the make.fun bounty
https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef

The picture: a tiny, earnest kitchen robot, dusted head-to-toe in flour
and wearing a chef hat far too big for it, proudly heaves up a
hilariously lopsided sourdough loaf bigger than itself -- one side
ballooned round, the other slumped flat -- with oversized red oven
mitts, one foot slipping in the spilled flour on a sunlit counter.

The artwork ships in this repository as assets/robot-bake.jpg
(1024x1024). This program validates it with the standard library only
(no third-party imports, so it runs in the pinned grader image) and
writes it to the output location the harness expects:
$MAKEFUN_OUTPUT_DIR/entry.png when that variable is set, otherwise
/output/entry.png. The gate accepts a whole PNG or JPEG of at most
1 MiB at exactly 1024x1024, so the validated JPEG bytes are written
as-is -- re-encoding could only lose quality.
"""

import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1_048_576  # 1 MiB gate limit

HERE = os.path.dirname(os.path.abspath(__file__))
ARTWORK = os.path.join(HERE, "assets", "robot-bake.jpg")


# JPEG markers that carry a start-of-frame segment with the dimensions.
_SOF_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
# Markers with no length field / payload.
_STANDALONE = {0xD8, 0xD9, 0x01} | set(range(0xD0, 0xD8))


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) parsed from a JPEG's start-of-frame.

    Walks the marker segments instead of trusting a filename, so a
    truncated or swapped asset fails loudly here rather than at the
    sealed gate.
    """
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("artwork is not a JPEG (missing SOI marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError(f"corrupt JPEG: expected marker at {pos}")
        marker = data[pos + 1]
        if marker in _STANDALONE:
            pos += 2
            continue
        (segment_len,) = struct.unpack_from(">H", data, pos + 2)
        if segment_len < 2 or pos + 2 + segment_len > len(data):
            raise ValueError("corrupt JPEG: segment overruns file")
        if marker in _SOF_MARKERS:
            # payload: precision(1) height(2) width(2) components(1)
            height, width = struct.unpack_from(">HH", data, pos + 5)
            return width, height
        if marker == 0xDA:  # start of scan: no SOF seen, give up
            break
        pos += 2 + segment_len
    raise ValueError("corrupt JPEG: no start-of-frame segment found")


def load_validated_artwork(path: str = ARTWORK) -> bytes:
    """Read the shipped artwork and check it against the gate rules."""
    with open(path, "rb") as fh:
        data = fh.read()
    if not data:
        raise ValueError("artwork file is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(
            f"artwork is {len(data)} bytes, over the {MAX_BYTES}-byte gate"
        )
    if data[-2:] != b"\xff\xd9":
        raise ValueError("artwork JPEG is truncated (missing EOI marker)")
    width, height = jpeg_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            f"artwork is {width}x{height}, expected "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    return data


def output_path() -> str:
    """Where the harness wants the entry image.

    MAKEFUN_OUTPUT_DIR wins when set (local runs and some harnesses);
    otherwise the program/v1 default /output/entry.png. Never a path
    inside the repository -- the grader mounts it read-only.
    """
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return os.path.join(out_dir, "entry.png")


def main() -> int:
    data = load_validated_artwork()
    dest = output_path()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    # Write via a temp file in the same directory, then rename, so a
    # crashed run never leaves a half-written entry.png behind.
    tmp = dest + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, dest)

    # Re-read what landed on disk and validate it once more: the bytes
    # the gate sees are the bytes we checked, not just the ones we read.
    written = load_validated_artwork(dest)
    if written != data:
        raise ValueError("written entry.png does not match the artwork")
    print(
        f"wrote {dest}: {len(data)} bytes, "
        f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT} JPEG"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
