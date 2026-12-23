#!/usr/bin/env python3
"""Caught Paw-Handed: the cat clearly did not knock over that mug.

Writes the entry picture to /output/entry.png. The picture itself
(scene.jpg, 1024x1024 JPEG) was generated with an image model during
the build session and ships beside this file; this program validates
it against the gate (whole JPEG, 1024x1024, at most 1 MiB) and copies
it to the output path the gate reads. Standard library only.

Entrypoint: ``python3 -P -s main.py`` re-validates scene.jpg on
every run (JPEG markers, 1024x1024, at most 1 MiB) before copying
it byte-for-byte to ``/output/entry.png``.
"""

import os
import shutil
import sys

MAX_BYTES = 1048576  # gate limit: at most 1 MiB
EXPECTED_SIZE = (1024, 1024)
OUTPUT_PATH = "/output/entry.png"


def jpeg_size(data: bytes) -> tuple[int, int]:
    """Read (width, height) from the JPEG start-of-frame marker."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("scene.jpg is not a JPEG (missing SOI marker)")
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            raise ValueError(f"corrupt JPEG: expected marker at byte {i}")
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0 / SOF1 / SOF2
            height = int.from_bytes(data[i + 5 : i + 7], "big")
            width = int.from_bytes(data[i + 7 : i + 9], "big")
            return width, height
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2  # standalone markers carry no length field
            continue
        segment_length = int.from_bytes(data[i + 2 : i + 4], "big")
        if segment_length < 2:
            raise ValueError(f"corrupt JPEG: bad segment length at byte {i}")
        i += 2 + segment_length
    raise ValueError("corrupt JPEG: no start-of-frame marker found")


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    scene_path = os.path.join(here, "scene.jpg")
    with open(scene_path, "rb") as fh:
        data = fh.read()

    if len(data) > MAX_BYTES:
        raise ValueError(f"scene.jpg is {len(data)} bytes, over the 1 MiB gate")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("scene.jpg is truncated (missing EOI marker)")
    size = jpeg_size(data)
    if size != EXPECTED_SIZE:
        raise ValueError(f"scene.jpg is {size[0]}x{size[1]}, gate wants 1024x1024")

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    shutil.copyfile(scene_path, OUTPUT_PATH)
    print(f"wrote {OUTPUT_PATH}: {size[0]}x{size[1]} JPEG, {len(data)} bytes")
    print("the cat was nowhere near the mug. the paw prints are circumstantial.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
